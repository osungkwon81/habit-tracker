package com.habittracker.data.stock

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import okio.ByteString
import okio.ByteString.Companion.encodeUtf8
import org.json.JSONObject
import java.io.Closeable
import java.io.IOException
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

internal data class KisRealtimePrice(
    val productCode: String,
    val currentPrice: Long,
    val changeRatePercent: Double?,
    val receivedAtMillis: Long = System.currentTimeMillis(),
)

internal sealed interface KisRealtimeEvent {
    data object Connected : KisRealtimeEvent
    data class Price(val value: KisRealtimePrice) : KisRealtimeEvent
    data class Failure(val cause: Throwable) : KisRealtimeEvent
    data class Closed(val reason: String) : KisRealtimeEvent
}

internal class KisRealtimeStockClient(private val broker: StockBroker = StockBroker.KIS) : Closeable {
    private companion object {
        const val WEBSOCKET_URL = "ws://ops.koreainvestment.com:21000/tryitout"
        const val NAMUH_URL = "wss://api.nhplug.com:7070/websocket"
        const val MAX_SUBSCRIPTIONS = 41
        const val NAMUH_MAX_SUBSCRIPTIONS = 30
        val tradeTimeFormat: DateTimeFormatter = DateTimeFormatter.ofPattern("HHmmss")
            .withResolverStyle(java.time.format.ResolverStyle.STRICT)
        const val SUBSCRIPTION_INTERVAL_MILLIS = 150L
        const val KRX_EXECUTION_TR_ID = "H0STCNT0"
        const val NXT_EXECUTION_TR_ID = "H0NXCNT0"
        const val UNIFIED_EXECUTION_TR_ID = "H0UNCNT0"
    }

    private val client = OkHttpClient.Builder()
        .pingInterval(20L, TimeUnit.SECONDS)
        .build()
    private var activeConnection: Connection? = null

    @Synchronized
    fun connect(
        approvalKey: String,
        market: KisStockMarket,
        productCodes: Set<String>,
        onEvent: (KisRealtimeEvent) -> Unit,
    ): Connection {
        require(approvalKey.isNotBlank()) { "${broker.label} 실시간 접속키가 없습니다." }
        require(productCodes.isNotEmpty()) { "실시간으로 감시할 종목이 없습니다." }
        val limit = if (broker == StockBroker.NAMUH) NAMUH_MAX_SUBSCRIPTIONS else MAX_SUBSCRIPTIONS
        require(productCodes.size <= limit) {
            "${broker.label} 실시간 연결당 최대 ${limit}종목까지 등록할 수 있습니다. (현재=${productCodes.size}종목)"
        }
        activeConnection?.close()
        return Connection(
            approvalKey = approvalKey,
            market = market,
            productCodes = productCodes,
            onEvent = onEvent,
        ).also {
            activeConnection = it
            it.open()
        }
    }

    override fun close() {
        synchronized(this) {
            activeConnection?.close()
            activeConnection = null
        }
        client.dispatcher.executorService.shutdown()
        client.connectionPool.evictAll()
    }

    inner class Connection internal constructor(
        private val approvalKey: String,
        private val market: KisStockMarket,
        private val productCodes: Set<String>,
        private val onEvent: (KisRealtimeEvent) -> Unit,
    ) : Closeable {
        private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
        private val isClosed = AtomicBoolean(false)
        private val pending = productCodes.toMutableSet()
        private val namuhChannel = when (market) {
            KisStockMarket.UNIFIED -> "mc"
            KisStockMarket.NXT -> "nc"
            KisStockMarket.KRX -> "oc"
        }
        private val kisChannel = when (market) {
            KisStockMarket.KRX -> KRX_EXECUTION_TR_ID
            KisStockMarket.NXT -> NXT_EXECUTION_TR_ID
            KisStockMarket.UNIFIED -> UNIFIED_EXECUTION_TR_ID
        }
        private var webSocket: WebSocket? = null

        internal fun open() {
            val request = Request.Builder().url(if (broker == StockBroker.NAMUH) NAMUH_URL else WEBSOCKET_URL).build()
            webSocket = client.newWebSocket(
                request,
                object : WebSocketListener() {
                    override fun onOpen(webSocket: WebSocket, response: Response) {
                        scope.launch {
                            productCodes.sorted().forEachIndexed { index, productCode ->
                                if (isClosed.get()) return@launch
                                val sent = webSocket.send(subscriptionMessage(productCode))
                                if (!sent) {
                                    onEvent(KisRealtimeEvent.Failure(IOException("${broker.label} 실시간 종목 구독 요청을 보내지 못했습니다.")))
                                    webSocket.cancel()
                                    return@launch
                                }
                                if (index < productCodes.size - 1) delay(SUBSCRIPTION_INTERVAL_MILLIS)
                            }
                        }
                    }

                    override fun onMessage(webSocket: WebSocket, text: String) {
                        if (isClosed.get()) return
                        if (broker == StockBroker.NAMUH) {
                            try {
                                handleNamuhMessage(JSONObject(text))
                            } catch (error: Exception) {
                                onEvent(KisRealtimeEvent.Failure(IOException("나무증권 시세 또는 구독 응답 오류", error)))
                                webSocket.cancel()
                            }
                            return
                        }
                        if (text.startsWith("0|") || text.startsWith("1|")) {
                            val prices = parsePrices(text)
                            if (prices.isEmpty()) {
                                onEvent(KisRealtimeEvent.Failure(IOException("한국투자증권 체결 시세 형식 오류")))
                                return
                            }
                            prices.forEach { price ->
                                if (price.productCode in productCodes) {
                                    acknowledge(price.productCode)
                                    onEvent(KisRealtimeEvent.Price(price))
                                }
                            }
                            return
                        }
                        handleSystemMessage(webSocket, text)
                    }

                    override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                        webSocket.close(code, reason)
                    }

                    override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                        if (!isClosed.get()) {
                            onEvent(KisRealtimeEvent.Closed("${broker.label} 실시간 연결 종료 (code=$code)"))
                        }
                    }

                    override fun onFailure(webSocket: WebSocket, error: Throwable, response: Response?) {
                        if (!isClosed.get()) onEvent(KisRealtimeEvent.Failure(error))
                    }

                    private fun handleSystemMessage(webSocket: WebSocket, text: String) {
                        val message = runCatching { JSONObject(text) }.getOrNull() ?: return
                        val header = message.optJSONObject("header") ?: return
                        if (header.optString("tr_id") == "PINGPONG") {
                            if (!sendPong(webSocket, text)) {
                                onEvent(KisRealtimeEvent.Failure(IOException("KIS 실시간 연결의 PINGPONG 응답에 실패했습니다.")))
                                webSocket.cancel()
                            }
                            return
                        }
                        val body = message.optJSONObject("body") ?: return
                        if (body.optString("rt_cd") == "0" && header.optString("tr_id") == kisChannel) {
                            acknowledge(header.optString("tr_key"))
                        } else {
                            val code = body.optString("msg_cd")
                            onEvent(KisRealtimeEvent.Failure(IOException("KIS 실시간 구독 거부 (code=$code)")))
                            webSocket.cancel()
                        }
                    }
                },
            )
        }

        private fun acknowledge(code: String) {
            if (pending.remove(code) && pending.isEmpty()) onEvent(KisRealtimeEvent.Connected)
        }

        private fun handleNamuhMessage(message: JSONObject) {
            val header = message.getJSONObject("header")
            if (header.has("rsp_cd") || header.has("tr_type")) {
                check(header.getString("rsp_cd") == "00000") { "나무증권 구독 거부" }
                check(header.getString("tr_cd") == namuhChannel)
                val keys = message.getJSONObject("body").getJSONArray("tr_key")
                for (i in 0 until keys.length()) acknowledge(keys.getString(i).trim())
                return
            }
            if (header.getString("tr_cd") != namuhChannel) return
            val body = message.getJSONObject("body")
            val code = body.getString("code").trim()
            check(code == header.getString("tr_key").trim() && code in productCodes)
            val price = body.getString("price").trim().toLong()
            check(price > 0L)
            val tradedAt = requireNotNull(tradeTimeMillis(body.getString("time"))) { "나무 체결 시각 오류" }
            val rate = body.optString("chrate").trim().toDoubleOrNull()?.takeIf { it.isFinite() }?.let {
                when (body.optString("sign").trim()) {
                    "4", "5", "8", "9" -> -kotlin.math.abs(it)
                    else -> it
                }
            }
            acknowledge(code)
            onEvent(KisRealtimeEvent.Price(KisRealtimePrice(code, price, rate, tradedAt)))
        }

        private fun tradeTimeMillis(value: String): Long? {
            val time = try {
                LocalTime.parse(value.trim().replace(":", "").take(6), tradeTimeFormat)
            } catch (error: DateTimeParseException) {
                return null
            }
            val now = reviewNow()
            val trade = now.toLocalDate().atTime(time)
            if (trade > now || trade < now.minusMinutes(1)) return null
            return trade.atZone(reviewZone).toInstant().toEpochMilli()
        }

        private fun subscriptionMessage(productCode: String): String {
            if (broker == StockBroker.NAMUH) {
                return JSONObject()
                    .put("header", JSONObject().put("token", approvalKey).put("tr_type", "1"))
                    .put("body", JSONObject().put("tr_cd", namuhChannel).put("tr_key", productCode))
                    .toString()
            }
            return JSONObject()
                .put(
                    "header",
                    JSONObject()
                        .put("approval_key", approvalKey)
                        .put("custtype", "P")
                        .put("tr_type", "1")
                        .put("content-type", "utf-8"),
                )
                .put(
                    "body",
                    JSONObject().put(
                        "input",
                        JSONObject()
                            .put("tr_id", kisChannel)
                            .put("tr_key", productCode),
                    ),
                )
                .toString()
        }

        private fun parsePrices(text: String): List<KisRealtimePrice> {
            val parts = text.split("|", limit = 4)
            if (parts.size < 4 || parts[1] != kisChannel) {
                return emptyList()
            }
            val recordCount = parts[2].toIntOrNull()?.takeIf { it > 0 } ?: return emptyList()
            val fields = parts[3].split("^")
            val fieldsPerRecord = fields.size / recordCount
            if (fieldsPerRecord < 6) return emptyList()
            return buildList {
                repeat(recordCount) { index ->
                    val offset = index * fieldsPerRecord
                    val productCode = fields.getOrNull(offset).orEmpty()
                    val currentPrice = fields.getOrNull(offset + 2)
                        ?.replace(",", "")
                        ?.toLongOrNull()
                        ?.takeIf { it > 0L }
                    val changeRatePercent = fields.getOrNull(offset + 5)
                        ?.replace(",", "")
                        ?.toDoubleOrNull()
                    val tradedAt = tradeTimeMillis(fields[offset + 1])
                    if (productCode.isNotBlank() && currentPrice != null && tradedAt != null) {
                        add(KisRealtimePrice(productCode, currentPrice, changeRatePercent, tradedAt))
                    }
                }
            }
        }

        private fun sendPong(webSocket: WebSocket, text: String): Boolean {
            // KIS sends its heartbeat as a text payload but requires the same payload in a PONG frame.
            return runCatching {
                val method = webSocket.javaClass.getMethod("pong", ByteString::class.java)
                method.invoke(webSocket, text.encodeUtf8()) as? Boolean ?: false
            }.getOrDefault(false)
        }

        override fun close() {
            if (!isClosed.compareAndSet(false, true)) return
            scope.cancel()
            webSocket?.close(1000, "monitoring session changed")
            webSocket = null
        }
    }
}
