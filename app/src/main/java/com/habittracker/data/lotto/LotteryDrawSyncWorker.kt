package com.habittracker.data.lotto

import android.content.Context
import android.util.Log
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import com.habittracker.HabitTrackerApplication
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.first
import java.time.LocalDate

class LotteryDrawSyncWorker(
    appContext: Context,
    workerParameters: WorkerParameters,
) : CoroutineWorker(appContext, workerParameters) {
    override suspend fun doWork(): Result {
        val product = inputData.getString(productKey)
            ?.let { value -> runCatching { LotteryProduct.valueOf(value) }.getOrNull() }
            ?: return Result.failure(workDataOf(errorKey to "복권 종류를 확인할 수 없습니다."))
        val expectedDrawDate = inputData.getString(expectedDrawDateKey)
            ?.let { value -> runCatching { LocalDate.parse(value) }.getOrNull() }
            ?: LotteryDrawSyncScheduler.expectedDrawDate(product)
        val repository = try {
            (applicationContext as HabitTrackerApplication).appContainer.awaitRepository()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.e(logTag, "복권 동기화 DB 초기화 실패", error)
            return Result.failure(workDataOf(errorKey to "저장소를 준비하지 못했습니다."))
        }

        // 추첨 하루 전 점검은 직전 결과가 누락된 경우에만 기존 공식 동기화 경로로 내려간다.
        val laboratoryRound = inputData.getInt(laboratoryRoundKey, 0)
        if (product == LotteryProduct.PENSION_720 && laboratoryRound > 1) {
            try {
                if (!lotteryEvaluationNow().isBefore(lotteryEvaluationDeadline(product, laboratoryRound))) return Result.success()
                val latest = repository.observePensionLotteryDraws(1).first().firstOrNull()?.roundNo ?: 0
                if (latest >= laboratoryRound) return Result.success()
                if (latest == laboratoryRound - 1) {
                    val issue = repository.pensionLaboratory.prepare() ?: return Result.success()
                    Log.w(logTag, "round=$laboratoryRound phase=lab-check attempt=$runAttemptCount $issue")
                    return if (runAttemptCount < maxRetryCount) Result.retry() else Result.failure(workDataOf(errorKey to issue))
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e(logTag, "round=$laboratoryRound phase=lab-check", error)
                return if (runAttemptCount < maxRetryCount) Result.retry() else Result.failure()
            }
        }

        return try {
            repository.markLotterySyncRunning(product)
            val result = repository.syncOfficialLotteryDraws(product, expectedDrawDate)
            repository.markLotterySyncSuccess(result)
            if (product == LotteryProduct.LOTTO_645) {
                try {
                    repository.getPurchasedLottoTicketResult(result.latestOfficialRound)?.let { ticketResult ->
                        LottoTicketResultNotifier.showIfNeeded(applicationContext, ticketResult)
                    }
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    Log.w(logTag, "로또 구매번호 결과 알림 생성 실패: round=${result.latestOfficialRound}", error)
                }
            } else {
                try {
                    repository.getPurchasedPensionLotteryResult(result.latestOfficialRound)?.let { purchaseResult ->
                        PensionLotteryTicketResultNotifier.showIfNeeded(applicationContext, purchaseResult)
                    }
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    Log.w(logTag, "연금복권 구매번호 결과 알림 생성 실패: round=${result.latestOfficialRound}", error)
                }
            }
            LotteryDrawSyncScheduler.scheduleNext(applicationContext, product)
            Result.success()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            val message = error.toLotterySyncUserMessage()
            if (runAttemptCount < maxRetryCount) {
                repository.markLotterySyncRetrying(
                    product = product,
                    message = message,
                    nextDelayMinutes = (runAttemptCount + 1) * 30,
                )
                Result.retry()
            } else {
                repository.markLotterySyncFailure(product, expectedDrawDate, message)
                LotteryDrawSyncNotifier.showFinalFailure(applicationContext, product, message)
                LotteryDrawSyncScheduler.scheduleNext(applicationContext, product)
                Result.failure(workDataOf(errorKey to message))
            }
        }
    }

    companion object {
        const val productKey = "lottery-product"
        const val expectedDrawDateKey = "expected-draw-date"
        const val laboratoryRoundKey = "pension-laboratory-round"
        const val errorKey = "error-message"
        private const val maxRetryCount = 2
        private const val logTag = "LotteryDrawSync"
    }
}
