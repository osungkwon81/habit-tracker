package com.habittracker.data.stock

import androidx.room.withTransaction
import com.habittracker.data.local.HabitTrackerDatabase
import com.habittracker.data.local.entity.KisApiConfigEntity
import com.habittracker.data.local.entity.NamuhOrderAttempt
import com.habittracker.data.local.entity.StockExitRuleEntity
import com.habittracker.data.local.entity.StockSafetyConfigEntity
import com.habittracker.data.security.AndroidKeystoreStringCipher
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import javax.crypto.KeyGenerator
import javax.crypto.Mac
import javax.crypto.SecretKey
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.UUID

internal data class NamuhSnapshot(
    val accountKey: String, val maskedAccount: String, val balance: NamuhBalance, val executions: List<NamuhExecution>,
    val pending: List<NamuhOrderAttempt>, val executionIssue: String?,
)

internal data class StockRuleAccount(val label: String, val key: String)

internal class NamuhTrading(
    private val db: HabitTrackerDatabase,
    private val backup: () -> Unit,
    private val validateLimit: (String, Long, NamuhQuote) -> Unit,
    private val safety: suspend () -> StockSafetyConfigEntity,
) {
    private val dao = db.habitDao()
    private val cipher = AndroidKeystoreStringCipher("habit_tracker_namuh")
    private val mutex = Mutex()
    private val provider = "namuh"
    private val client = NamuhStockClient { rejected ->
        val stored = dao.getKisApiConfig(provider)
        if (stored != null && stored.encryptedAccessToken?.let(cipher::decrypt) == rejected) {
            dao.upsertKisApiConfig(stored.copy(encryptedAccessToken = null, accessTokenExpiredAt = null))
        }
    }
    private class Account(val number: String, val token: String, val key: String) {
        val masked = "나무 •••• ${number.takeLast(4)}"
    }

    suspend fun isConfigured() = dao.hasKisApiConfig(provider)

    suspend fun realtimeToken() = withContext(Dispatchers.IO) {
        mutex.withLock { account().token }
    }

    suspend fun accountLabel() = withContext(Dispatchers.IO) {
        dao.getKisApiConfig(provider)?.let { "•••• ${cipher.decrypt(it.encryptedAccountNumber).takeLast(4)}" }
    }

    suspend fun ruleAccount() = withContext(Dispatchers.IO) {
        dao.getKisApiConfig(provider)?.let {
            val number = cipher.decrypt(it.encryptedAccountNumber)
            StockRuleAccount("•••• ${number.takeLast(4)}", stockAccountKey(provider, number))
        }
    }

    suspend fun holdings() = withContext(Dispatchers.IO) {
        mutex.withLock { account().let { client.balance(it.token, it.number).holdings } }
    }

    suspend fun connect(key: String, secret: String, number: String) = withContext(Dispatchers.IO) {
        require(key.isNotBlank() && secret.isNotBlank() && number.matches(Regex("[0-9]{11}"))) { "앱 키·시크릿과 나무 계좌번호 11자리를 확인해 주세요." }
        mutex.withLock {
            val token = client.issueToken(key.trim(), secret.trim())
            client.confirmAccount(token.value, number)
            dao.upsertKisApiConfig(KisApiConfigEntity(environment = provider,
                encryptedAppKey = cipher.encrypt(key.trim()), encryptedAppSecret = cipher.encrypt(secret.trim()),
                encryptedAccountNumber = cipher.encrypt(number), encryptedAccountProductCode = cipher.encrypt(""),
                encryptedAccessToken = cipher.encrypt(token.value), accessTokenExpiredAt = token.expiresAt))
            backup()
        }
    }

    private suspend fun account(): Account {
        val config = checkNotNull(dao.getKisApiConfig(provider)) { "나무 PLUG 연결을 먼저 설정해 주세요." }
        val token = config.encryptedAccessToken?.takeIf { config.accessTokenExpiredAt?.isAfter(LocalDateTime.now().plusSeconds(30)) == true }
            ?.let(cipher::decrypt) ?: client.issueToken(cipher.decrypt(config.encryptedAppKey), cipher.decrypt(config.encryptedAppSecret)).let {
                dao.updateKisAccessToken(provider, cipher.encrypt(it.value), it.expiresAt, LocalDateTime.now())
                it.value
            }
        val number = cipher.decrypt(config.encryptedAccountNumber)
        return Account(number, token, stockAccountKey(provider, number))
    }

    private fun day() = reviewNow().toLocalDate().format(DateTimeFormatter.BASIC_ISO_DATE)

    suspend fun snapshot() = withContext(Dispatchers.IO) {
        mutex.withLock {
            val a = account()
            val day = day()
            val balance = client.balance(a.token, a.number)
            var executionIssue: String? = null
            val executions = try {
                client.executions(a.token, a.number, day)
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.w("NamuhTrading", "당일 주문 조회 실패 (${error.javaClass.simpleName})")
                executionIssue = "오늘 주문·체결 조회 실패 · ${error.message.orEmpty()}"
                emptyList()
            }
            val pending = dao.getNamuhAttempts(a.key, day).filterNot { it.resolved }.groupBy { it.day }
            var changed = false
            for ((date, attempts) in pending) {
                if (attempts.none { it.orderNumber != null }) continue
                val orders = if (date == day) executions else try {
                    client.executions(a.token, a.number, date)
                } catch (cancelled: CancellationException) { throw cancelled }
                catch (error: Exception) {
                    android.util.Log.w("NamuhTrading", "과거 주문 확인 실패 day=$date (${error.javaClass.simpleName})")
                    executionIssue = "${date} 주문 상태 확인 실패 · ${error.message.orEmpty()}"
                    continue
                }
                for (attempt in attempts) {
                    val match = orders.firstOrNull { it.number.trimStart('0') == attempt.orderNumber?.trimStart('0') &&
                        it.code == attempt.code && it.open == 0L }
                    if (match != null) {
                        dao.resolveNamuhAttempt(a.key, attempt.id)
                        changed = true
                    }
                }
            }
            if (changed) backup()
            NamuhSnapshot(a.key, a.masked, balance, executions, dao.getNamuhAttempts(a.key, day).filterNot { it.resolved }, executionIssue)
        }
    }

    suspend fun quote(code: String, market: KisStockMarket) = withContext(Dispatchers.IO) {
        require(code.matches(Regex("[A-Z0-9]{6}"))) { "나무 종목코드 6자리를 입력해 주세요." }
        mutex.withLock { client.current(account().token, code, market) }
    }

    suspend fun preview(expectedAccount: String, code: String, side: KisOrderSide, quantity: Long, limit: Long?,
                        market: KisStockMarket): NamuhOrderPreview = withContext(Dispatchers.IO) {
        mutex.withLock {
            val a = account()
            check(expectedAccount == a.key) { "나무 계좌가 변경되었습니다. 잔고를 다시 조회해 주세요." }
            makePreview(a, code, side, quantity, limit, market)
        }
    }

    private suspend fun makePreview(a: Account, code: String, side: KisOrderSide, quantity: Long, limit: Long?,
                                    market: KisStockMarket): NamuhOrderPreview {
        require(code.matches(Regex("[A-Z0-9]{6}")) && quantity > 0L) { "종목코드 6자리와 수량을 확인해 주세요." }
        require(limit == null || limit > 0L) { "지정가는 1원 이상이어야 합니다." }
        require(side != KisOrderSide.SELL || limit != null) { "일반 매도는 현재가 지정가만 가능합니다." }
        val quote = client.current(a.token, code, market)
        val (name, price) = quote
        if (limit != null && limit != price) validateLimit(code, limit, quote)
        require(side != KisOrderSide.SELL || price == limit) { "나무 현재가 ${price}원으로 매도 지정가를 확인해 주세요." }
        val available = client.available(a.token, a.number, code, side, limit)
        require(quantity <= available) { "${side.label} 가능 수량은 ${available}주입니다." }
        return NamuhOrderPreview(UUID.randomUUID().toString(), a.key, a.masked, code, name, side, quantity, limit, market, price, available)
    }

    suspend fun submitRule(rule: StockExitRuleEntity, market: KisStockMarket, marketStillOpen: () -> Boolean): String = withContext(Dispatchers.IO) {
        mutex.withLock {
            val a = account()
            check(rule.reviewBasis == null && rule.reviewBroker == StockBroker.NAMUH && rule.reviewAccount == a.key &&
                rule.isFixedPriceRule && rule.orderDivisionCode == "00" && rule.enabled) {
                "나무 계좌 또는 자동 매매 규칙이 변경되었습니다."
            }
            val condition = requireNotNull(rule.priceCondition()) { "나무 목표가 조건이 없습니다." }
            val side = requireNotNull(condition.side)
            val quantity = requireNotNull(condition.quantity)
            val date = day()
            val remoteOrders = client.executions(a.token, a.number, date)
            require(remoteOrders.none { it.code == condition.code && it.side.contains(side.label) && it.open > 0L }) {
                "같은 종목의 미체결 ${side.label} 주문이 있습니다."
            }
            val limits = safety()
            check(limits.monitoringEnabled && limits.automaticOrderEnabled) { "자동 주문이 중지되었습니다." }
            check(!limits.globalOrderBlocked) { "전체 주문이 차단되어 있습니다." }
            val current = client.current(a.token, condition.code, market)
            check(current.name.stockNameKey() == rule.productName.stockNameKey()) { "나무 종목명과 등록한 이름이 다릅니다." }
            check(condition.type.meetsPrice(current.price, condition.price)) { "나무 현재가가 목표가 조건을 벗어났습니다." }
            val p = makePreview(a, condition.code, side, quantity, current.price, market)
            check(p.name.stockNameKey() == rule.productName.stockNameKey() && p.current == current.price) {
                "나무 주문 직전 종목 또는 현재가가 변경되었습니다."
            }
            val amount = p.estimatedAmount
            require(limits.maxOrderAmount?.let { amount <= it } != false) { "1회 주문 한도를 초과했습니다." }
            db.withTransaction {
                check(dao.getStockSafetyConfig() == limits && dao.getEnabledStockExitRules(p.code).any { it == rule }) {
                    "안전 설정이나 자동 매매 규칙이 변경되었습니다."
                }
                val attempts = dao.getNamuhAttempts(a.key, date)
                for (attempt in attempts) {
                    if (attempt.resolved || attempt.code != p.code || attempt.side != p.side.name) continue
                    val settled = attempt.day == date && attempt.orderNumber != null && remoteOrders.any {
                        it.number.trimStart('0') == attempt.orderNumber.trimStart('0') && it.code == p.code &&
                            it.side.contains(p.side.label) && it.ordered == attempt.quantity && it.open == 0L
                    }
                    check(settled) { "같은 종목의 주문이 확인 대기 중입니다. 나무 주문 내역을 갱신해 주세요." }
                    dao.resolveNamuhAttempt(a.key, attempt.id)
                }
                if (p.side == KisOrderSide.BUY && limits.dailyBuyLimit != null) {
                    val used = attempts.filter { it.day == date && it.side == "BUY" && (!it.resolved || it.orderNumber != null) }
                        .fold(0L) { sum, row -> Math.addExact(sum, Math.multiplyExact(row.quantity, row.unitPrice)) }
                    require(Math.addExact(used, amount) <= limits.dailyBuyLimit) { "나무 계좌의 하루 매수 한도를 초과했습니다." }
                }
                // 응답이 유실되어도 같은 규칙으로 두 번 전송하지 않도록 주문 시도와 함께 중지한다.
                check(date == day() && marketStillOpen()) { "주문 전에 거래 시간이 변경되었습니다." }
                val now = reviewNow()
                dao.insertNamuhAttempt(NamuhOrderAttempt(p.id, a.key, date, p.code, p.side.name, p.quantity, current.price))
                dao.updateStockExitRule(rule.copy(enabled = false, lastTriggeredAt = now, updatedAt = now))
            }
            backup()
            try {
                // 전송 이후 결과가 불명확하면 주문 확인 기록을 보존한다. 주문 POST는 재시도하지 않는다.
                withContext(NonCancellable + Dispatchers.IO) {
                    val number = client.order(a.token, a.number, p)
                    check(dao.setNamuhOrderNumber(a.key, p.id, number) == 1) { "주문번호 저장 실패" }
                    backup()
                    number
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                throw IllegalStateException("나무 주문 결과 확인이 필요합니다. 다시 전송하기 전에 나무 주문 내역을 확인해 주세요. ${error.message.orEmpty()}", error)
            }
        }
    }

    suspend fun resolve(attempt: NamuhOrderAttempt, receipt: String) = withContext(Dispatchers.IO) {
        mutex.withLock {
            val a = account()
            check(attempt.accountKey == a.key) { "나무 계좌가 변경되었습니다." }
            val attempts = dao.getNamuhAttempts(a.key, attempt.day)
            check(attempts.any { it == attempt && !it.resolved }) { "주문 상태가 변경되었습니다. 잔고를 다시 조회해 주세요." }
            if (attempt.orderNumber == null && receipt.isNotBlank()) {
                val number = receipt.trimStart('0')
                val orders = client.executions(a.token, a.number, attempt.day)
                val matched = orders.singleOrNull { it.number.trimStart('0') == number && it.code == attempt.code &&
                    it.side.contains(KisOrderSide.valueOf(attempt.side).label) && it.ordered == attempt.quantity }
                require(matched != null && attempts.none { it.orderNumber?.trimStart('0') == number }) {
                    "계좌·날짜·종목·수량에 맞는 미연결 주문번호를 확인해 주세요."
                }
                db.withTransaction {
                    check(dao.setNamuhOrderNumber(a.key, attempt.id, matched.number) == 1)
                    if (matched.open == 0L) dao.resolveNamuhAttempt(a.key, attempt.id)
                }
            } else {
                check(dao.resolveNamuhAttempt(a.key, attempt.id) == 1) { "대기 주문을 찾을 수 없습니다." }
            }
            backup()
        }
    }
}

@Synchronized
internal fun stockAccountKey(provider: String, number: String): String {
    val alias = "habit_tracker_${provider}_account_lookup"
    val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    val key = store.getKey(alias, null) as? SecretKey ?: KeyGenerator
        .getInstance(KeyProperties.KEY_ALGORITHM_HMAC_SHA256, "AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_SIGN).build())
            generateKey()
        }
    return Mac.getInstance("HmacSHA256").run {
        init(key)
        doFinal(number.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
    }
}
