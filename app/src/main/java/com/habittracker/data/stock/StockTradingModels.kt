package com.habittracker.data.stock

import com.habittracker.data.local.entity.StockOrderEntity
import com.habittracker.data.local.entity.StockExitRuleEntity
import com.habittracker.data.local.entity.StockSafetyConfigEntity
import java.time.LocalDate
import java.time.LocalDateTime

internal const val STOCK_CRASH_GUARD_BLOCK_PREFIX = "급락 안전장치:"

internal fun StockSafetyConfigEntity.isCrashGuardOrderBlock(): Boolean =
    globalOrderBlocked && blockReason?.let { reason ->
        reason.startsWith(STOCK_CRASH_GUARD_BLOCK_PREFIX) || reason.contains("급락 기준")
    } == true

enum class StockOrderStatus {
    SUBMITTED,
    PARTIALLY_FILLED,
    FILLED,
    CANCELED,
    UNKNOWN,
    REJECTED,
}

enum class StockOrderSource(val label: String) {
    MANUAL("이 앱 직접 주문"),
    MANUAL_ENTRY("수동 입력"),
    EXTERNAL("KIS 외부 주문"),
    STOP_LOSS("이 앱 자동 매도 · 손절"),
    TAKE_PROFIT("이 앱 자동 매도 · 익절"),
    TRAILING_STOP("이 앱 자동 매도 · 고점 추적"),
    TIME_EXIT("이 앱 자동 매도 · 기간 청산"),
    INTRADAY_BUY("이 앱 자동 매수 · 당일 상승"),
    INTRADAY_SELL("이 앱 자동 매도 · 당일 상승"),
    PRICE_BUY("이 앱 자동 매수 · 목표가"),
    PRICE_SELL("이 앱 자동 매도 · 목표가"),
    REBALANCE("이 앱 리밸런싱"),
}

enum class StockExitRuleType(val label: String, val unit: String) {
    STOP_LOSS("손절", "%"),
    TAKE_PROFIT("익절", "%"),
    TRAILING_STOP("고점 추적", "%"),
    TIME_EXIT("보유 기간", "일"),
    INTRADAY_RISE("당일 상승", "%"),
    PRICE_ABOVE("목표가 이상", "원"),
    PRICE_BELOW("목표가 이하", "원");

    val isFixedPriceRule get() = this == PRICE_ABOVE || this == PRICE_BELOW

    fun meetsPrice(price: Long, target: Long): Boolean = when (this) {
        PRICE_ABOVE -> price >= target
        PRICE_BELOW -> price <= target
        else -> false
    }
}

enum class StockRuleAction(val label: String) {
    NOTIFY_ONLY("알림만"),
    AUTO_SELL("자동 매도"),
    AUTO_BUY("자동 매수"),
}

internal data class StockPriceCondition(
    val code: String,
    val price: Long,
    val direction: ReviewDirection,
    val side: KisOrderSide?,
    val quantity: Long?,
) {
    val type get() = if (direction == ReviewDirection.ABOVE) StockExitRuleType.PRICE_ABOVE else StockExitRuleType.PRICE_BELOW
}

internal data class StockPriceInstruction(val name: String, val condition: StockPriceCondition)

internal data class StockPriceRow(
    val line: Int,
    val instruction: StockPriceInstruction? = null,
    val issue: String? = null,
    val verified: Boolean = false,
)

internal fun String.stockNameKey() = filterNot(Char::isWhitespace).uppercase()

private val priceFields = Regex("""\s+""")
private val priceNumber = Regex("""(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3}){1,6})""")
private val productWithCode = Regex("""(.+?)\s*\(([A-Za-z0-9]{6,7})\)""")
private val productCodePattern = Regex("[A-Z0-9]{6,7}")

internal fun parseStockPriceRows(
    text: String,
    automatic: Boolean,
    holdings: List<Pair<String, String>>,
    market: List<Pair<String, String>>,
): List<StockPriceRow> {
    val products = (holdings + market).distinct()
    val namesByCode = products.groupBy({ it.first }, { it.second.stockNameKey() })
    val codesByName = products.groupBy({ it.second.stockNameKey() }, { it.first })
    val ownedCodes = holdings.mapTo(mutableSetOf()) { it.first }
    val seen = mutableMapOf<StockPriceCondition, Int>()
    val suppliedNames = mutableMapOf<String, String>()
    return text.lineSequence().mapIndexedNotNull { index, raw ->
        if (raw.isBlank()) return@mapIndexedNotNull null
        val line = index + 1
        fun errorRow(message: String) = StockPriceRow(line, issue = message)
        // 종목명에 숫자와 공백이 포함될 수 있어 조건부터 오른쪽에서 구분한다.
        val fields = raw.trim().removeSuffix("\\").trimEnd().split(priceFields)
        val fieldCount = if (automatic) 4 else 2
        if (fields.size <= fieldCount) return@mapIndexedNotNull errorRow(
            if (automatic) "종목명 가격 이상/이하 매수/매도 수량주 순서로 입력해 주세요."
            else "종목명(코드) 가격 이상/이하 순서로 입력해 주세요."
        )
        val values = fields.takeLast(fieldCount)
        val (amount, comparison) = values
        val direction = ReviewDirection.values().firstOrNull { it.label == comparison }
            ?: return@mapIndexedNotNull errorRow(if (automatic) "가격 뒤에 이상 또는 이하를 입력해 주세요." else "알림은 이상 또는 이하까지만 입력해 주세요.")
        val price = amount.removeSuffix("원").takeIf(priceNumber::matches)?.replace(",", "")?.toLongOrNull()
        if (price == null || price <= 0) return@mapIndexedNotNull errorRow("가격은 1원 이상의 정수로 입력해 주세요.")
        val side = if (!automatic) null else {
            KisOrderSide.values().firstOrNull { it.label == values[2] }
                ?: return@mapIndexedNotNull errorRow("매수 또는 매도를 입력해 주세요.")
        }
        val quantity = if (!automatic) null else {
            val count = values[3]
            count.removeSuffix("주").takeIf { count.endsWith("주") && priceNumber.matches(it) }
                ?.replace(",", "")?.toLongOrNull()?.takeIf { it > 0 }
                ?: return@mapIndexedNotNull errorRow("수량은 1주, 2주처럼 입력해 주세요.")
        }
        val productFields = fields.dropLast(fieldCount)
        if (productFields.any { '\\' in it || it == "이상" || it == "이하" || it == "매수" || it == "매도" }) {
            return@mapIndexedNotNull errorRow("한 줄에 한 조건만 입력해 주세요.")
        }
        val product = productFields.joinToString(" ")
        val match = productWithCode.matchEntire(product)
        val name = match?.groupValues?.get(1)?.trim() ?: product
        val key = name.stockNameKey()
        val supplied = match?.groupValues?.get(2)?.uppercase()
        val candidates = codesByName[key].orEmpty().distinct()
        val code = supplied ?: candidates.singleOrNull()
        if (code == null || !productCodePattern.matches(code)) {
            return@mapIndexedNotNull errorRow(when {
                candidates.size > 1 -> "이름이 겹칩니다. 종목명(코드)으로 구분해 주세요."
                side == KisOrderSide.SELL -> "보유 종목에서 찾을 수 없습니다. 종목명과 계좌를 확인해 주세요."
                else -> "종목명 뒤에 코드 6~7자리를 괄호로 붙여 주세요."
            })
        }
        val knownNames = namesByCode[code].orEmpty()
        if ((candidates.isNotEmpty() && code !in candidates) || (knownNames.isNotEmpty() && key !in knownNames) ||
            suppliedNames.getOrPut(code) { key } != key) {
            return@mapIndexedNotNull errorRow("종목명과 코드가 일치하지 않습니다. 두 값을 확인해 주세요.")
        }
        if (side == KisOrderSide.SELL && code !in ownedCodes) {
            return@mapIndexedNotNull errorRow("해당 계좌에서 보유 중인 종목만 매도할 수 있습니다.")
        }
        val condition = StockPriceCondition(code, price, direction, side, quantity)
        val previous = seen.put(condition, line)
        if (previous != null) return@mapIndexedNotNull errorRow("${previous}행과 같은 조건입니다. 중복된 줄을 지워 주세요.")
        StockPriceRow(line, StockPriceInstruction(name, condition), verified = key in knownNames)
    }.toList()
}

internal fun StockExitRuleEntity.priceCondition(): StockPriceCondition? {
    val direction = when (ruleType) {
        StockExitRuleType.PRICE_ABOVE.name, ReviewDirection.ABOVE.name -> ReviewDirection.ABOVE
        StockExitRuleType.PRICE_BELOW.name, ReviewDirection.BELOW.name -> ReviewDirection.BELOW
        else -> return null
    }
    val side = if (reviewBasis != null) reviewSide else when (actionMode) {
        StockRuleAction.AUTO_BUY.name -> KisOrderSide.BUY
        StockRuleAction.AUTO_SELL.name -> KisOrderSide.SELL
        else -> return null
    }
    return StockPriceCondition(productCode, triggerPrice ?: return null, direction, side, plannedQuantity)
}

internal val StockExitRuleEntity.isFixedPriceRule: Boolean
    get() = ruleType == StockExitRuleType.PRICE_ABOVE.name || ruleType == StockExitRuleType.PRICE_BELOW.name

internal val StockExitRuleEntity.isPriceBuy: Boolean
    get() = isFixedPriceRule && actionMode == StockRuleAction.AUTO_BUY.name

data class KisBuyableQuantity(
    val quantity: Long,
    val amount: Long,
)

data class StockOrderAvailability(
    val side: KisOrderSide,
    val holdingQuantity: Long,
    val availableQuantity: Long,
    val availableAmount: Long?,
    val currentPrice: Long,
    val quoteUnit: Long?,
)

/** KIS 체결내역과 앱 주문 기록을 비교한 한 번의 동기화 결과다. */
data class StockOrderReconciliationResult(
    val checkedAt: LocalDateTime,
    val matchedExecutionCount: Int,
    val importedExternalOrderCount: Int,
    val unresolvedOrderCount: Int,
)

data class KisMarketIndex(
    val code: String,
    val name: String,
    val currentValue: String,
    val changeRatePercent: Double,
)

data class KisOrderExecution(
    val orderNumber: String,
    val productCode: String,
    val productName: String,
    val side: KisOrderSide,
    val orderDate: LocalDate,
    val orderTime: String,
    val orderedQuantity: Long,
    val orderedUnitPrice: Long,
    val orderDivisionCode: String,
    val exchangeCode: String,
    val filledQuantity: Long,
    val filledAveragePrice: Long?,
    val remainingQuantity: Long,
    val canceledQuantity: Long,
    val rejectedQuantity: Long,
    val isCanceled: Boolean,
)

data class StockBuyLotRow(
    val order: StockOrderEntity,
    val currentPrice: Long?,
    val estimatedReturnPercent: Double?,
    val soldQuantity: Long,
    val realizedAverageSellPrice: Long?,
    val realizedProfit: Long?,
    val realizedReturnPercent: Double?,
)

data class StockBulkSellFailure(
    val productCode: String,
    val productName: String,
    val reason: String,
)

data class StockBulkSellResult(
    val submittedOrders: List<StockOrderEntity>,
    val failures: List<StockBulkSellFailure>,
)

data class StockRebalanceLine(
    val productCode: String,
    val productName: String,
    val targetPercent: Double,
    val currentPercent: Double,
    val currentQuantity: Long,
    val targetQuantity: Long,
    val orderSide: KisOrderSide?,
    val orderQuantity: Long,
    val referencePrice: Long,
)

data class StockJournalAnalysis(
    val filledBuyCount: Int,
    val filledSellCount: Int,
    val realizedTradeCount: Int,
    val profitableTradeCount: Int,
    val estimatedRealizedProfit: Long,
    val winRatePercent: Double?,
    val sourceCounts: Map<StockOrderSource, Int>,
)

data class StockAutomationNotice(
    val title: String,
    val message: String,
    val productCode: String? = null,
)

data class StockAutomationCycleResult(
    val checkedAt: LocalDateTime,
    val notices: List<StockAutomationNotice>,
    val skippedReason: String? = null,
    val monitoredProductCount: Int = 0,
    val activeRuleCount: Int = 0,
)

data class StockRealtimePosition(
    val productCode: String,
    val productName: String,
    val holdingQuantity: Long,
    val averagePrice: Double,
    val initialPrice: Long?,
    val ruleIds: Set<Long>,
)

data class StockRealtimeMonitoringSnapshot(
    val positions: List<StockRealtimePosition>,
    val notices: List<StockAutomationNotice>,
    val globalOrderBlocked: Boolean,
    val blockReason: String?,
)

data class StockRealtimeTickResult(
    val notices: List<StockAutomationNotice>,
    val triggeredRuleIds: Set<Long> = emptySet(),
    val referenceHighPrices: Map<Long, Long> = emptyMap(),
)
