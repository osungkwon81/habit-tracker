package com.habittracker.data.stock

import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.IBinder
import android.util.Log
import androidx.core.content.ContextCompat
import com.habittracker.HabitTrackerApplication
import com.habittracker.data.local.entity.StockExitRuleEntity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

class StockReviewAlertService : Service() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var job: kotlinx.coroutines.Job? = null

    companion object {
        fun start(context: Context) {
            ContextCompat.startForegroundService(context, Intent(context, StockReviewAlertService::class.java))
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        job?.cancel()
        createNotificationChannels()
        startForeground(4202, buildNotification(StockAutomationService.foregroundChannelId,
            "매매 검토 알림", "정규장에 등록한 가격과 지수 조건을 확인합니다.", true))
        job = scope.launch {
            while (isActive) {
                try {
                    val store = (application as HabitTrackerApplication).appContainer.awaitRepository().stockReviewAlerts
                    val pending = store.pending()
                    if (pending.isEmpty()) {
                        stopSelfResult(startId)
                        return@launch
                    }
                    if (reviewNow().inReviewSession()) store.refresh(pending, ::post)
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    Log.e("StockReviewAlerts", "매매 검토 알림 확인 실패", error)
                }
                delay(StockAutomationService.idlePollMillis)
            }
        }
        return START_STICKY
    }

    private fun post(rule: StockExitRuleEntity, quote: ReviewQuote): Boolean {
        val manager = getSystemService(NotificationManager::class.java)
        val channel = StockAutomationService.alertChannelId
        if (!manager.areNotificationsEnabled() || manager.getNotificationChannel(channel).importance == NotificationManager.IMPORTANCE_NONE) return false
        val basis = requireNotNull(rule.reviewBasis)
        val title = "${rule.productName} · " + (rule.reviewTradeLabel?.let { "$it 검토" } ?: "목표 가격 도달")
        val body = listOfNotNull("${rule.reviewBroker?.label} · ${rule.reviewAccount}", "${basis.label} ${basis.format(rule.reviewTarget())} ${ReviewDirection.valueOf(rule.ruleType).label}",
            "현재 ${basis.format(quote.value)}", rule.reviewMemo).joinToString("\n")
        manager.notify("stock-review-${rule.id}", 0, buildNotification(channel, title, body, false, onlyAlertOnce = true))
        return true
    }

    override fun onBind(intent: Intent?): IBinder? = null
    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }
}
