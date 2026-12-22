package com.habittracker.data.stock

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.util.Log
import androidx.core.content.ContextCompat
import com.habittracker.HabitTrackerApplication
import com.habittracker.MainActivity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import java.io.IOException
import java.time.DayOfWeek
import java.time.Duration
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.concurrent.ConcurrentHashMap

class StockAutomationService : Service() {
    companion object {
        const val actionStart = "com.habittracker.stock.START"
        const val foregroundChannelId = "stock-monitoring"
        const val alertChannelId = "stock-alerts"
        const val foregroundNotificationId = 4200
        const val requestCodeOpenApp = 4201
        const val servicePrefsName = "stock-monitoring-service-prefs"
        const val finalSyncDateKey = "final-sync-date"
        const val idlePollMillis = 60_000L
        const val realtimeReconnectDelayMillis = 5_000L
        const val maxRealtimeReconnectDelayMillis = 60_000L
        const val realtimeErrorAlertCooldownMillis = 15 * 60_000L
        const val realtimeEvaluationCooldownMillis = 100L
        const val approvalKeyRefreshHours = 23L
        const val logTag = "StockAutomation"
        private val currentStatus = MutableStateFlow<String?>(null)
        internal val monitoringStatus = currentStatus.asStateFlow()

        fun start(context: Context) {
            ContextCompat.startForegroundService(
                context,
                Intent(context, StockAutomationService::class.java).setAction(actionStart),
            )
        }

        fun stop(context: Context) {
            context.stopService(Intent(context, StockAutomationService::class.java))
        }
    }

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var monitoringJob: Job? = null
    private var foregroundNotificationMessage: String? = null
    private var finalSyncAttemptKey: String? = null
    private val realtimeClient = KisRealtimeStockClient()
    private val namuhRealtimeClient = KisRealtimeStockClient(StockBroker.NAMUH)
    @Volatile private var cachedApprovalKey: CachedApprovalKey? = null
    private var lastRealtimeErrorAlertAtMillis: Long = 0L
    private var lastFinalSyncErrorAlertAtMillis: Long = 0L
    private var realtimeReconnectAttempt: Int = 0
    private val koreaZone: ZoneId = ZoneId.of("Asia/Seoul")
    private val marketPrepareTime: LocalTime = LocalTime.of(8, 55)
    private val marketOpenTime: LocalTime = LocalTime.of(9, 0)
    private val marketCloseTime: LocalTime = LocalTime.of(15, 30)
    private val nxtAfterMarketOpenTime: LocalTime = LocalTime.of(15, 40)
    private val nxtAfterMarketCloseTime: LocalTime = LocalTime.of(20, 0)
    private val statusTimeFormatter: DateTimeFormatter = DateTimeFormatter.ofPattern("MM-dd HH:mm")
    private val repository by lazy {
        (application as HabitTrackerApplication).appContainer.habitRepository
    }

    override fun onCreate() {
        super.onCreate()
        createNotificationChannels()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (monitoringJob?.isActive != true) {
            startInForeground("실시간 시세 연결을 준비하고 있습니다.")
            monitoringJob = serviceScope.launch { monitorStocks() }
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        serviceScope.cancel()
        realtimeClient.close()
        namuhRealtimeClient.close()
        currentStatus.value = null
        super.onDestroy()
    }

    private suspend fun monitorStocks() {
        try {
            (application as HabitTrackerApplication).appContainer.awaitRepository()
        } catch (error: Exception) {
            if (error is kotlinx.coroutines.CancellationException) throw error
            android.util.Log.e("StockAutomation", "Database initialization failed before monitoring", error)
            stopSelf()
            return
        }
        while (serviceScope.isActive) {
            val safety = runCatching { repository.getStockSafetyConfig() }.getOrElse {
                if (it is CancellationException) throw it
                showErrorAlert(
                    eventType = "MONITORING_CONFIG_FAILED",
                    title = "주식 모니터링 오류",
                    message = it.message ?: "안전 설정을 읽지 못했습니다.",
                )
                stopSelf()
                return
            }
            if (!safety.monitoringEnabled) {
                stopSelf()
                return
            }
            val intervalMinutes = safety.monitorIntervalMinutes
            if (intervalMinutes == null || intervalMinutes <= 0) {
                showErrorAlert(
                    eventType = "MONITORING_CONFIG_FAILED",
                    title = "주식 모니터링 중지",
                    message = "모니터링 주기가 설정되지 않았습니다.",
                )
                stopSelf()
                return
            }
            try {
                val now = ZonedDateTime.now(koreaZone)
                val marketWindow = resolveMarketWindow(now)
                if (!marketWindow.isOpen) {
                    val finalSyncSucceeded = marketWindow.finalSyncKey
                        ?.let { runFinalOrderSyncOnce(it) }
                        ?: true
                    updateForegroundNotification(marketWindow.statusMessage)
                    val waitMillis = waitMillis(now, marketWindow.nextCheckAt)
                    delay(
                        if (finalSyncSucceeded) {
                            waitMillis
                        } else {
                            minOf(idlePollMillis, waitMillis)
                        },
                    )
                    continue
                }
                runRealtimeMarketSession(
                    marketWindow = marketWindow,
                    refreshIntervalMillis = intervalMinutes * 60_000L,
                )
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                reportRealtimeFailure(error)
                delay(nextRealtimeReconnectDelay())
            }
        }
    }

    private suspend fun runRealtimeMarketSession(
        marketWindow: MarketWindow,
        refreshIntervalMillis: Long,
    ) {
        val market = marketWindow.market ?: throw IllegalStateException("실시간 감시 시장을 확인하지 못했습니다.")
        val requestedAt = System.currentTimeMillis()
        var snapshot = repository.prepareStockRealtimeMonitoring(market)
        snapshot.notices.forEach { notice -> showAlert(notice.title, notice.message) }
        if (snapshot.globalOrderBlocked) {
            updateForegroundNotification("전체 주문 차단 중 · ${snapshot.blockReason.orEmpty()}")
            delay(refreshIntervalMillis.coerceAtMost(idlePollMillis))
            return
        }
        if (snapshot.positions.isEmpty()) {
            updateForegroundNotification("실시간 감시 대기 중 · 감시할 활성 규칙 종목이 없습니다.")
            delay(refreshIntervalMillis.coerceAtMost(idlePollMillis))
            return
        }

        val productCodes = snapshot.positions.map(StockRealtimePosition::productCode).toSet()
        val ignoredRuleIds = mutableSetOf<Long>()
        val referenceHighPrices = mutableMapOf<Long, Long>()
        var positionsByCode = snapshot.positions.associateBy(StockRealtimePosition::productCode)
        var nextRefreshAt = System.currentTimeMillis() + refreshIntervalMillis
        val closeAt = ZonedDateTime.now(koreaZone).toLocalDate()
            .atTime(marketWindow.closeTime ?: marketCloseTime)
            .atZone(koreaZone)

        suspend fun evaluatePrice(price: KisRealtimePrice, fallback: Boolean) {
            val position = positionsByCode[price.productCode] ?: return
            if (!serviceScope.isActive || !ZonedDateTime.now(koreaZone).isBefore(closeAt) ||
                System.currentTimeMillis() - price.receivedAtMillis !in 0L..idlePollMillis) return
            val result = repository.runStockAutomationRealtimeTick(
                position = position,
                currentPrice = price.currentPrice,
                changeRatePercent = price.changeRatePercent,
                market = market,
                ignoredRuleIds = ignoredRuleIds,
                referenceHighPrices = referenceHighPrices,
                fallbackPrice = fallback,
            )
            ignoredRuleIds += result.triggeredRuleIds
            result.referenceHighPrices.forEach { (ruleId, high) ->
                referenceHighPrices[ruleId] = maxOf(referenceHighPrices[ruleId] ?: 0L, high)
            }
            result.notices.forEach { notice -> showAlert(notice.title, notice.message) }
        }

        val signal = Channel<Unit>(Channel.CONFLATED)
        val recovered = Channel<RealtimeFeed>(capacity = 1, onUndeliveredElement = { it.close() })
        var recoveryJob: Job? = null
        var feed: RealtimeFeed? = null
        fun switchTo(next: RealtimeFeed) {
            feed?.close()
            feed = next
            realtimeReconnectAttempt = 0
            Log.i(logTag, "실시간 시세 전환 broker=${next.broker} market=$market count=${productCodes.size}")
            updateForegroundNotification("${marketWindow.statusMessage} · ${next.broker.label} 실시간 연결")
            signal.trySend(Unit)
        }

        var nextProbeAt = 0L
        var nextPublicCheckAt = 0L
        var tryNamuhFirst = false
        try {
            while (serviceScope.isActive) {
                val now = ZonedDateTime.now(koreaZone)
                if (!now.isBefore(closeAt)) return
                val time = System.currentTimeMillis()
                if (time >= nextRefreshAt) {
                    repository.persistStockRealtimeHighPrices(referenceHighPrices)
                    snapshot = repository.prepareStockRealtimeMonitoring(market)
                    snapshot.notices.forEach { notice -> showAlert(notice.title, notice.message) }
                    if (snapshot.globalOrderBlocked) {
                        updateForegroundNotification("전체 주문 차단 중 · ${snapshot.blockReason.orEmpty()}")
                        return
                    }
                    if (snapshot.positions.map { it.productCode }.toSet() != productCodes) return
                    positionsByCode = snapshot.positions.associateBy(StockRealtimePosition::productCode)
                    ignoredRuleIds.clear()
                    nextRefreshAt = System.currentTimeMillis() + refreshIntervalMillis
                    continue
                }

                val readyFeed = recovered.tryReceive().getOrNull()
                if (readyFeed != null) {
                    if (readyFeed.failure == null) switchTo(readyFeed) else readyFeed.close()
                    nextProbeAt = time + refreshIntervalMillis
                }
                val active = feed
                if (active != null && active.failure != null) {
                    Log.w(logTag, "${active.broker.label} 실시간 연결 중단 cause=${active.failure?.javaClass?.simpleName}")
                    active.close()
                    feed = null
                    tryNamuhFirst = active.broker == StockBroker.KIS
                    updateForegroundNotification(if (tryNamuhFirst) "한국투자 연결 종료 · 나무증권 연결 확인 중" else "나무 연결 종료 · 네이버 시세 확인 중")
                    if (tryNamuhFirst) cachedApprovalKey = null
                    nextProbeAt = if (tryNamuhFirst) 0L else time + refreshIntervalMillis
                    nextPublicCheckAt = 0L
                    continue
                }
                if (time >= nextProbeAt && active?.broker != StockBroker.KIS && (active != null || nextPublicCheckAt > 0L)) {
                    // 복구 확인 중에도 현재 연결의 체결가와 네이버 조회를 계속 처리한다.
                    if (recoveryJob?.isActive != true) {
                        recoveryJob = serviceScope.launch {
                            val next = openFeed(StockBroker.KIS, market, productCodes, signal)
                                ?: if (active == null) openFeed(StockBroker.NAMUH, market, productCodes, signal) else null
                            if (next != null) {
                                if (recovered.trySend(next).isFailure) next.close() else signal.trySend(Unit)
                            }
                        }
                    }
                    nextProbeAt = time + refreshIntervalMillis
                }
                if (active == null && nextProbeAt == 0L) {
                    val firstConnection = !tryNamuhFirst
                    val primary = if (tryNamuhFirst) null else openFeed(StockBroker.KIS, market, productCodes, signal)
                    tryNamuhFirst = false
                    if (primary == null) updateForegroundNotification("나무증권 실시간 시세 연결 확인 중")
                    val replacement = primary ?: openFeed(StockBroker.NAMUH, market, productCodes, signal)
                    if (replacement != null) {
                        switchTo(replacement)
                        if (firstConnection && replacement.broker == StockBroker.KIS) {
                            for (position in snapshot.positions) {
                                val price = position.initialPrice ?: continue
                                if (replacement.failure != null || replacement.prices.containsKey(position.productCode)) continue
                                evaluatePrice(KisRealtimePrice(position.productCode, price, null, requestedAt), fallback = false)
                            }
                        }
                    }
                    nextProbeAt = System.currentTimeMillis() + refreshIntervalMillis
                    continue
                }

                if (active == null && time >= nextPublicCheckAt) {
                    if (nextPublicCheckAt == 0L) {
                        Log.i(logTag, "네이버 시세 전환 market=$market count=${productCodes.size}")
                        updateForegroundNotification("네이버 시세 확인 중")
                    }
                    val prices = naverMonitoringPrices(productCodes, market)
                    if (prices.isEmpty()) throw IOException("두 증권사와 네이버에서 유효한 현재가를 확인하지 못했습니다.")
                    realtimeReconnectAttempt = 0
                    val session = if (market == KisStockMarket.NXT) "NXT 애프터마켓" else "정규장"
                    updateForegroundNotification("$session · 네이버 1분 조회 ${prices.size}/${productCodes.size}종목")
                    for (price in prices) evaluatePrice(price, fallback = true)
                    nextPublicCheckAt = System.currentTimeMillis() + idlePollMillis
                    continue
                }
                val wakeAt = minOf(nextRefreshAt, closeAt.toInstant().toEpochMilli(),
                    if (active?.broker == StockBroker.KIS) Long.MAX_VALUE else nextProbeAt)
                if (active == null) {
                    withTimeoutOrNull((minOf(wakeAt, nextPublicCheckAt) - time).coerceAtLeast(1L)) { signal.receive() }
                    continue
                }
                val available = withTimeoutOrNull((wakeAt - time).coerceAtLeast(1L)) { signal.receive() }
                if (available == null || active.failure != null) continue
                for ((code, price) in active.prices.entries) {
                    if (active.failure != null) break
                    if (active.prices.remove(code, price)) evaluatePrice(price, active.broker != StockBroker.KIS)
                }
                delay(realtimeEvaluationCooldownMillis)
            }
        } finally {
            feed?.close()
            recovered.cancel()
            signal.close()
            recoveryJob?.cancelAndJoin()
            repository.persistStockRealtimeHighPrices(referenceHighPrices)
        }
    }

    private suspend fun openFeed(
        broker: StockBroker,
        market: KisStockMarket,
        codes: Set<String>,
        signal: Channel<Unit>,
    ): RealtimeFeed? {
        val feed = RealtimeFeed(broker, signal)
        var accepted = false
        try {
            val kis = broker == StockBroker.KIS
            if (kis && !repository.hasKisApiConfig(KisEnvironment.REAL)) return null
            if (!kis && !repository.namuhTrading.isConfigured()) return null
            val client = if (kis) realtimeClient else namuhRealtimeClient
            val key = if (kis) getRealtimeApprovalKey() else repository.namuhTrading.realtimeToken()
            feed.connection = client.connect(key, market, codes, feed::onEvent)
            if (withTimeoutOrNull(idlePollMillis) { feed.ready.await() } != true || feed.failure != null) {
                throw IOException("실시간 구독 확인 실패", feed.failure)
            }
            accepted = true
            return feed
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            if (broker == StockBroker.KIS) cachedApprovalKey = null
            Log.w(logTag, "시세 연결 실패 broker=$broker market=$market cause=${error.cause?.javaClass?.simpleName ?: error.javaClass.simpleName}")
            return null
        } finally {
            if (!accepted) feed.close()
        }
    }

    private suspend fun getRealtimeApprovalKey(): String {
        val now = ZonedDateTime.now(koreaZone)
        val cached = cachedApprovalKey
        if (cached != null && Duration.between(cached.issuedAt, now).toHours() < approvalKeyRefreshHours) {
            return cached.value
        }
        return repository.issueKisRealtimeApprovalKey().also { value ->
            cachedApprovalKey = CachedApprovalKey(value, now)
        }
    }

    private suspend fun reportRealtimeFailure(error: Exception) {
        val message = error.message ?: "실시간 시세 연결 중 오류가 발생했습니다."
        Log.w(logTag, "시세·안전 확인 실패 cause=${error.javaClass.simpleName} detail=${error.cause?.javaClass?.simpleName}")
        updateForegroundNotification("자동 주문 보류 · $message · 재확인 중")
        val now = System.currentTimeMillis()
        if (now - lastRealtimeErrorAlertAtMillis >= realtimeErrorAlertCooldownMillis) {
            showErrorAlert(
                eventType = "REALTIME_MONITORING_FAILED",
                title = "주식 실시간 모니터링 오류",
                message = message,
            )
            lastRealtimeErrorAlertAtMillis = now
        }
        if (
            message.contains("접속키") ||
            message.contains("approval", ignoreCase = true) ||
            message.contains("auth", ignoreCase = true)
        ) {
            cachedApprovalKey = null
        }
    }

    private fun nextRealtimeReconnectDelay(): Long {
        val multiplier = 1L shl realtimeReconnectAttempt.coerceAtMost(4)
        realtimeReconnectAttempt = (realtimeReconnectAttempt + 1).coerceAtMost(4)
        return (realtimeReconnectDelayMillis * multiplier).coerceAtMost(maxRealtimeReconnectDelayMillis)
    }

    private suspend fun resolveMarketWindow(now: ZonedDateTime): MarketWindow {
        val date = now.toLocalDate()
        val time = now.toLocalTime()
        if (date.dayOfWeek in setOf(DayOfWeek.SATURDAY, DayOfWeek.SUNDAY)) {
            val next = nextWeekdayPrepare(date).atZone(koreaZone)
            return MarketWindow(false, "주말 대기 중 · 다음 장 확인 ${next.format(statusTimeFormatter)}", next)
        }
        if (time < marketPrepareTime) {
            val next = date.atTime(marketPrepareTime).atZone(koreaZone)
            return MarketWindow(false, "장 시작 확인 대기 중 · ${next.format(statusTimeFormatter)}", next)
        }
        if (time < marketOpenTime) {
            val next = date.atTime(marketOpenTime).atZone(koreaZone)
            return MarketWindow(false, "개장 대기 중 · ${next.format(statusTimeFormatter)}", next)
        }
        if (time < nxtAfterMarketCloseTime && !repository.isStockMarketOpenDay(date)) {
            val next = nextWeekdayPrepare(date).atZone(koreaZone)
            return MarketWindow(false, "휴장일 대기 중 · 다음 장 확인 ${next.format(statusTimeFormatter)}", next)
        }
        if (time < marketCloseTime) {
            return MarketWindow(
                isOpen = true,
                statusMessage = "KRX·NXT 통합장 감시 중",
                nextCheckAt = now,
                closeTime = marketCloseTime,
                market = KisStockMarket.UNIFIED,
            )
        }
        if (time < nxtAfterMarketOpenTime) {
            val next = date.atTime(nxtAfterMarketOpenTime).atZone(koreaZone)
            return MarketWindow(
                isOpen = false,
                statusMessage = "정규장 종료 · NXT 애프터마켓 대기 ${next.format(statusTimeFormatter)}",
                nextCheckAt = next,
                finalSyncKey = "$date-KRX",
            )
        }
        if (time < nxtAfterMarketCloseTime) {
            return MarketWindow(
                isOpen = true,
                statusMessage = "NXT 애프터마켓 감시 중",
                nextCheckAt = now,
                closeTime = nxtAfterMarketCloseTime,
                market = KisStockMarket.NXT,
            )
        }
        val next = nextWeekdayPrepare(date).atZone(koreaZone)
        return MarketWindow(
            isOpen = false,
            statusMessage = "NXT 애프터마켓 종료 · 다음 장 확인 ${next.format(statusTimeFormatter)}",
            nextCheckAt = next,
            finalSyncKey = "$date-NXT",
        )
    }

    private suspend fun runFinalOrderSyncOnce(syncKey: String): Boolean {
        if (!repository.hasKisApiConfig(KisEnvironment.REAL)) return true
        val prefs = getSharedPreferences(servicePrefsName, MODE_PRIVATE)
        if (prefs.getString(finalSyncDateKey, null) == syncKey || finalSyncAttemptKey == syncKey) return true
        finalSyncAttemptKey = syncKey
        return try {
            repository.syncStockOrderExecutions()
            prefs.edit().putString(finalSyncDateKey, syncKey).apply()
            true
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            finalSyncAttemptKey = null
            val now = System.currentTimeMillis()
            if (now - lastFinalSyncErrorAlertAtMillis >= realtimeErrorAlertCooldownMillis) {
                showErrorAlert(
                    eventType = "ORDER_SYNC_FAILED",
                    title = "장 종료 체결 확인 실패",
                    message = error.message ?: "체결 내역을 확인하지 못했습니다.",
                )
                lastFinalSyncErrorAlertAtMillis = now
            }
            false
        }
    }

    private fun nextWeekdayPrepare(date: LocalDate): java.time.LocalDateTime {
        var nextDate = date.plusDays(1)
        while (nextDate.dayOfWeek in setOf(DayOfWeek.SATURDAY, DayOfWeek.SUNDAY)) {
            nextDate = nextDate.plusDays(1)
        }
        return nextDate.atTime(marketPrepareTime)
    }

    private fun waitMillis(now: ZonedDateTime, nextCheckAt: ZonedDateTime): Long =
        Duration.between(now, nextCheckAt).toMillis().coerceAtLeast(1_000L)

    private data class MarketWindow(
        val isOpen: Boolean,
        val statusMessage: String,
        val nextCheckAt: ZonedDateTime,
        val closeTime: LocalTime? = null,
        val finalSyncKey: String? = null,
        val market: KisStockMarket? = null,
    )

    private class RealtimeFeed(val broker: StockBroker, private val signal: Channel<Unit>) {
        val ready = CompletableDeferred<Boolean>()
        val prices = ConcurrentHashMap<String, KisRealtimePrice>()
        var connection: KisRealtimeStockClient.Connection? = null
        @Volatile var failure: Throwable? = null

        fun onEvent(event: KisRealtimeEvent) {
            when (event) {
                KisRealtimeEvent.Connected -> ready.complete(true)
                is KisRealtimeEvent.Price -> {
                    val price = event.value
                    prices.compute(price.productCode) { _, previous ->
                        if (previous == null || previous.receivedAtMillis <= price.receivedAtMillis) price else previous
                    }
                }
                is KisRealtimeEvent.Failure -> failure = event.cause
                is KisRealtimeEvent.Closed -> failure = IOException(event.reason)
            }
            if (failure != null) ready.complete(false)
            signal.trySend(Unit)
        }

        fun close() {
            connection?.close()
        }
    }

    private data class CachedApprovalKey(
        val value: String,
        val issuedAt: ZonedDateTime,
    )

    private fun startInForeground(message: String) {
        currentStatus.value = message
        foregroundNotificationMessage = message
        val notification = buildNotification(
            channelId = foregroundChannelId,
            title = "주식 자동화 모니터링",
            message = message,
            ongoing = true,
        )
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(
                foregroundNotificationId,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE,
            )
        } else {
            startForeground(foregroundNotificationId, notification)
        }
    }

    private fun updateForegroundNotification(message: String) {
        if (!serviceScope.isActive || foregroundNotificationMessage == message) return
        currentStatus.value = message
        foregroundNotificationMessage = message
        notificationManager().notify(
            foregroundNotificationId,
            buildNotification(foregroundChannelId, "주식 자동화 모니터링", message, ongoing = true),
        )
    }

    private fun showAlert(title: String, message: String) {
        notificationManager().notify(
            (System.currentTimeMillis() % Int.MAX_VALUE).toInt(),
            buildNotification(alertChannelId, title, message, ongoing = false),
        )
    }

    private suspend fun showErrorAlert(
        eventType: String,
        title: String,
        message: String,
    ) {
        runCatching {
            repository.saveStockErrorEvent(
                eventType = eventType,
                title = title,
                message = message,
            )
        }.onFailure { error ->
            Log.e(logTag, "Failed to persist stock error event. (eventType=$eventType)", error)
        }
        showAlert(title, message)
    }

    private fun notificationManager(): NotificationManager =
        getSystemService(NotificationManager::class.java)
}

internal fun Service.buildNotification(
    channelId: String,
    title: String,
    message: String,
    ongoing: Boolean,
    onlyAlertOnce: Boolean = ongoing,
): Notification {
    val openAppIntent = PendingIntent.getActivity(
        this,
        StockAutomationService.requestCodeOpenApp,
        Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
    )
    return Notification.Builder(this, channelId)
        .setSmallIcon(android.R.drawable.ic_dialog_info)
        .setContentTitle(title)
        .setContentText(message)
        .setStyle(Notification.BigTextStyle().bigText(message))
        .setContentIntent(openAppIntent)
        .setOngoing(ongoing)
        .setCategory(if (ongoing) Notification.CATEGORY_SERVICE else Notification.CATEGORY_ALARM)
        .setOnlyAlertOnce(onlyAlertOnce)
        .setVisibility(Notification.VISIBILITY_PRIVATE)
        .build()
}

internal fun Service.createNotificationChannels() {
    val manager = getSystemService(NotificationManager::class.java)
    fun channel(id: String, name: String, importance: Int) {
        manager.createNotificationChannel(NotificationChannel(id, name, importance).apply {
            lockscreenVisibility = Notification.VISIBILITY_PRIVATE
        })
    }
    channel(StockAutomationService.foregroundChannelId, "주식 자동화 상태", NotificationManager.IMPORTANCE_LOW)
    channel(StockAutomationService.alertChannelId, "주식 매매 알림", NotificationManager.IMPORTANCE_HIGH)
}

