package com.habittracker.data.stock

import android.util.Log
import androidx.room.withTransaction
import com.habittracker.data.local.HabitTrackerDatabase
import com.habittracker.data.local.entity.StockExitRuleEntity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.math.BigDecimal
import java.time.DayOfWeek
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.ZoneId

enum class StockReviewBasis(val label: String, val indexCode: String? = null) {
    PRODUCT("종목 가격"), KOSPI("코스피", "0001"), KOSPI200("코스피200", "2001"), KOSDAQ("코스닥", "1001");

    fun format(value: BigDecimal) = value.stripTrailingZeros().toPlainString() + if (this == PRODUCT) "원" else "p"
}

enum class ReviewDirection(val label: String) { ABOVE("이상"), BELOW("이하") }
enum class StockBroker(val label: String) { KIS("한국투자증권"), NAMUH("나무증권") }

internal val reviewZone: ZoneId = ZoneId.of("Asia/Seoul")
internal val reviewClose: LocalTime = LocalTime.of(15, 30)
internal fun reviewNow(): LocalDateTime = LocalDateTime.now(reviewZone)
internal fun LocalDateTime.inReviewSession() =
    dayOfWeek != DayOfWeek.SATURDAY && dayOfWeek != DayOfWeek.SUNDAY &&
        toLocalTime() >= LocalTime.of(9, 0) && toLocalTime() < reviewClose

internal data class ReviewQuoteKey(val basis: StockReviewBasis, val code: String)
internal data class ReviewQuote(
    val value: BigDecimal,
    val asOf: LocalDateTime,
    val source: String,
    val live: Boolean = true,
    val changeRatePercent: Double? = null,
    val isClosingIndex: Boolean = false,
) {
    fun isFresh(now: LocalDateTime) = live && now.inReviewSession() && asOf.inReviewSession() &&
        asOf <= now && asOf >= now.minusMinutes(1)

    fun isConfirmedIndex(now: LocalDateTime) = isFresh(now) ||
        (isClosingIndex && asOf.toLocalDate() == now.toLocalDate() && asOf.toLocalTime() >= reviewClose && asOf <= now)
}

internal fun publicReviewQuote(key: ReviewQuoteKey): ReviewQuote {
    val code = when (key.basis) {
        StockReviewBasis.PRODUCT -> key.code
        StockReviewBasis.KOSPI -> "KOSPI"
        StockReviewBasis.KOSPI200 -> "KPI200"
        StockReviewBasis.KOSDAQ -> "KOSDAQ"
    }
    val type = if (key.basis == StockReviewBasis.PRODUCT) "stock" else "index"
    val row = naverRows(type, setOf(code)).single { it.getString("itemCode") == code }
    return naverQuote(row, key.basis == StockReviewBasis.PRODUCT)
}

private fun naverRows(type: String, codes: Set<String>): List<JSONObject> {
    require(codes.isNotEmpty() && codes.all { it.matches(Regex("[A-Z0-9]+")) })
    val url = java.net.URL("https://polling.finance.naver.com/api/realtime/domestic/$type/${codes.joinToString(",")}")
    val connection = url.openConnection() as java.net.HttpURLConnection
    try {
        connection.connectTimeout = 10_000
        connection.readTimeout = 10_000
        connection.useCaches = false
        check(connection.responseCode == 200) { "네이버 증권 시세 조회 실패 (HTTP ${connection.responseCode})" }
        val rows = connection.inputStream.bufferedReader().use { JSONObject(it.readText()).getJSONArray("datas") }
        return (0 until rows.length()).map { rows.getJSONObject(it) }
    } finally {
        connection.disconnect()
    }
}

private fun naverQuote(row: JSONObject, stock: Boolean, afterMarket: Boolean = false): ReviewQuote {
    val trade = if (afterMarket) row.getJSONObject("overMarketPriceInfo") else row
    val value = trade.getString(if (afterMarket) "overPrice" else "closePrice").replace(",", "").toBigDecimal()
    check(value.signum() > 0) { "네이버 증권 시세값을 확인할 수 없습니다." }
    val asOf = java.time.OffsetDateTime.parse(trade.getString("localTradedAt")).atZoneSameInstant(reviewZone).toLocalDateTime()
    val status = trade.getString(if (afterMarket) "overMarketStatus" else "marketStatus")
    val realTime = row.getJSONObject("stockExchangeType").getInt("delayTime") == 0
    val live = status == "OPEN" && realTime &&
        (!afterMarket || trade.getString("tradingSessionType") == "AFTER_MARKET") &&
        (!stock || trade.optJSONObject("tradeStopType")?.optString("name") == "TRADING")
    val rate = trade.optString("fluctuationsRatio").toDoubleOrNull()?.takeIf { it.isFinite() }
    return ReviewQuote(value, asOf, "네이버 증권", live, rate,
        isClosingIndex = !stock && status == "CLOSE" && realTime)
}

internal fun naverMonitoringPrices(codes: Set<String>, market: KisStockMarket): List<KisRealtimePrice> {
    val rows = naverRows("stock", codes).groupBy { it.optString("itemCode") }
    val afterMarket = market == KisStockMarket.NXT
    val now = reviewNow()
    return codes.mapNotNull { code ->
        try {
            val quote = naverQuote(requireNotNull(rows[code]?.singleOrNull()), true, afterMarket)
            val fresh = if (afterMarket) {
                quote.live && quote.asOf.toLocalTime() >= LocalTime.of(15, 40) && now.toLocalTime() < LocalTime.of(20, 0) &&
                    quote.asOf <= now && quote.asOf >= now.minusMinutes(1)
            } else quote.isFresh(now)
            check(fresh) { "현재 장의 최신 체결가가 없습니다." }
            KisRealtimePrice(code, quote.value.longValueExact(), quote.changeRatePercent,
                quote.asOf.atZone(reviewZone).toInstant().toEpochMilli())
        } catch (error: Exception) {
            Log.w("StockAutomation", "네이버 시세 제외 code=$code cause=${error.javaClass.simpleName}")
            null
        }
    }
}

internal data class ReviewReading(val quote: ReviewQuote? = null, val error: String? = null)

internal fun StockExitRuleEntity.quoteKey() = requireNotNull(reviewBasis).let { ReviewQuoteKey(it, it.indexCode ?: productCode) }
internal fun StockExitRuleEntity.reviewTarget(): BigDecimal = triggerPrice?.toBigDecimal() ?: BigDecimal.valueOf(triggerValue)
internal fun StockExitRuleEntity.remaining(value: BigDecimal): BigDecimal {
    val target = reviewTarget()
    return (if (ReviewDirection.valueOf(ruleType) == ReviewDirection.ABOVE) target - value else value - target).max(BigDecimal.ZERO)
}

internal fun StockExitRuleEntity.reviewStatus(now: LocalDateTime): String = when {
    lastTriggeredAt != null -> "조건 충족"
    !enabled -> "비활성"
    reviewExpiresAt != null && now >= reviewExpiresAt -> "만료"
    else -> "대기"
}

internal data class StockReviewDraft(
    val broker: StockBroker,
    val account: String = "",
    val code: String = "",
    val name: String = "",
    val side: KisOrderSide? = null,
    val quantity: String = "",
    val basis: StockReviewBasis = StockReviewBasis.PRODUCT,
    val target: String = "",
    val direction: ReviewDirection? = null,
    val todayOnly: Boolean = true,
    val memo: String = "",
    val priceOnly: Boolean = false,
) : java.io.Serializable {
    val validCode get() = code.matches(Regex("[A-Z0-9]{6,7}"))
    val validQuantity get() = (quantity.toLongOrNull() ?: 0L) > 0L
    val validTarget get() = if (basis == StockReviewBasis.PRODUCT) (target.toLongOrNull() ?: 0L) > 0L else {
        val number = target.toDoubleOrNull()
        number != null && number.isFinite() && number > 0 && target.matches(Regex("[0-9]+(\\.[0-9]+)?")) &&
            BigDecimal.valueOf(number).compareTo(target.toBigDecimal()) == 0
    }
    val valid get() = account.isNotBlank() && validCode && name.isNotBlank() && validTarget && direction != null &&
        (if (priceOnly) basis == StockReviewBasis.PRODUCT && side == null && quantity.isEmpty() else side != null && validQuantity)
}

internal val StockExitRuleEntity.reviewTradeLabel: String?
    get() = if (reviewSide != null && plannedQuantity != null) "${reviewSide.label} ${plannedQuantity}주" else null

internal fun StockExitRuleEntity.reviewDraft() = StockReviewDraft(
    broker = requireNotNull(reviewBroker), account = reviewAccount.orEmpty(), code = productCode, name = productName, side = reviewSide,
    quantity = plannedQuantity?.toString().orEmpty(), basis = requireNotNull(reviewBasis),
    target = reviewTarget().stripTrailingZeros().toPlainString(), direction = ReviewDirection.valueOf(ruleType),
    todayOnly = reviewExpiresAt != null, memo = reviewMemo.orEmpty(),
    priceOnly = reviewBasis == StockReviewBasis.PRODUCT && reviewSide == null && plannedQuantity == null,
)

internal fun StockReviewDraft.toReviewRule(now: LocalDateTime, old: StockExitRuleEntity? = null): StockExitRuleEntity {
    require(valid) { "계좌·종목과 필수 조건을 확인해 주세요." }
    val expiry = if (todayOnly) now.toLocalDate().atTime(reviewClose) else null
    require(expiry == null || now < expiry) { "오늘 장이 마감되었습니다. 유효기간을 확인해 주세요." }
    return StockExitRuleEntity(
        id = old?.id ?: 0, productCode = code, productName = name.trim(),
        ruleType = requireNotNull(direction).name,
        triggerValue = if (basis == StockReviewBasis.PRODUCT) 0.0 else target.toDouble(),
        triggerPrice = if (basis == StockReviewBasis.PRODUCT) target.toLong() else null,
        actionMode = StockRuleAction.NOTIFY_ONLY.name, orderDivisionCode = "", sellQuantityPercent = 0.0,
        reviewBroker = broker, reviewAccount = account.trim(), reviewSide = side, reviewBasis = basis,
        plannedQuantity = if (priceOnly) null else quantity.toLong(), reviewExpiresAt = expiry, reviewMemo = memo.trim().ifEmpty { null },
        createdAt = old?.createdAt ?: now, updatedAt = now,
    )
}

internal class StockReviewAlerts(
    private val db: HabitTrackerDatabase,
    private val backup: () -> Unit,
    private val fetch: suspend (ReviewQuoteKey) -> ReviewQuote,
) {
    private val dao = db.habitDao()
    val rules = dao.observeStockReviewAlerts()
    private val readingState = MutableStateFlow<Map<ReviewQuoteKey, ReviewReading>>(emptyMap())
    val readings = readingState.asStateFlow()
    private val refreshLock = Mutex()

    suspend fun pending() = dao.pendingStockReviewAlerts(reviewNow())

    suspend fun save(id: Long?, draft: StockReviewDraft, expectedUpdatedAt: LocalDateTime?) = withContext(Dispatchers.IO) {
        db.withTransaction {
            val old = id?.let { checkNotNull(dao.getStockReviewAlert(it)) { "알림을 찾을 수 없습니다." } }
            check(old?.updatedAt == expectedUpdatedAt && (old == null || old.reviewBroker == draft.broker)) { "알림 상태가 변경되었습니다. 목록에서 다시 열어 주세요." }
            dao.upsertStockExitRule(draft.toReviewRule(reviewNow(), old))
        }
        backup()
    }

    suspend fun disable(id: Long) = withContext(Dispatchers.IO) {
        db.withTransaction {
            val rule = checkNotNull(dao.getStockReviewAlert(id)) { "알림을 찾을 수 없습니다." }
            if (rule.reviewStatus(reviewNow()) == "대기") dao.updateStockExitRule(rule.copy(enabled = false, updatedAt = reviewNow()))
        }
        backup()
    }

    suspend fun refresh(rules: List<StockExitRuleEntity>, notify: ((StockExitRuleEntity, ReviewQuote) -> Boolean)? = null) =
        withContext(Dispatchers.IO) {
            refreshLock.withLock {
                for ((key, group) in rules.groupBy { it.quoteKey() }) {
                    val reading = try {
                        ReviewReading(fetch(key))
                    } catch (cancelled: CancellationException) {
                        throw cancelled
                    } catch (error: Exception) {
                        Log.w("StockReviewAlerts", "시세 수집 실패 basis=${key.basis} code=${key.code}", error)
                        ReviewReading(readingState.value[key]?.quote, "시세 수집 실패")
                    }
                    readingState.update { it + (key to reading) }
                    val quote = reading.quote ?: continue
                    if (notify == null || reading.error != null || !quote.isFresh(reviewNow())) continue
                    for (rule in group) {
                        if (rule.remaining(quote.value).signum() != 0) continue
                        // 편집·비활성화와 겹칠 때는 같은 버전의 대기 규칙만 한 번 발송한다.
                        withContext(kotlinx.coroutines.NonCancellable) {
                            val sent = db.withTransaction {
                                val current = dao.getStockReviewAlert(rule.id)
                                val now = reviewNow()
                                if (current != rule || rule.reviewStatus(now) != "대기" || !quote.isFresh(now) || !notify(rule, quote)) {
                                    return@withTransaction false
                                }
                                dao.updateStockExitRule(rule.copy(enabled = false, lastTriggeredAt = now, updatedAt = now))
                                true
                            }
                            if (sent) backup()
                        }
                    }
                }
            }
        }
}
