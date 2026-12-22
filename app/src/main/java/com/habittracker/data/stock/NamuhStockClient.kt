package com.habittracker.data.stock

import kotlinx.coroutines.delay
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONException
import org.json.JSONObject
import java.io.IOException
import java.io.InterruptedIOException
import java.net.ConnectException
import java.net.UnknownHostException
import java.time.DateTimeException
import java.time.LocalDateTime
import java.util.concurrent.TimeUnit
import javax.net.ssl.SSLException

internal class NamuhAuthException(message: String, cause: Throwable? = null) : IOException(message, cause)

internal data class NamuhBalance(val cash: Long, val total: Long, val holdings: List<KisBalanceStock>)
internal data class NamuhQuote(val name: String, val price: Long, val tickPolicy: KisQuoteUnitPolicy)
internal data class NamuhExecution(val number: String, val code: String, val name: String, val side: String,
    val ordered: Long, val filled: Long, val open: Long)
internal data class NamuhOrderPreview(
    val id: String, val accountKey: String, val maskedAccount: String, val code: String, val name: String,
    val side: KisOrderSide, val quantity: Long, val limit: Long?, val market: KisStockMarket,
    val current: Long, val available: Long,
) {
    val estimatedAmount get() = Math.multiplyExact(quantity, limit ?: current)
}

internal class NamuhStockClient(private val invalidateToken: suspend (String) -> Unit) {
    private val base = "https://api.nhplug.com:8443"
    private val http = OkHttpClient.Builder().followRedirects(false).followSslRedirects(false)
        .retryOnConnectionFailure(false).callTimeout(15, TimeUnit.SECONDS).build()
    private val rateLock = Mutex()
    private var lastRequest = 0L

    fun issueToken(key: String, secret: String): KisAccessToken {
        val url = "$base/oauth2/token".toHttpUrl().newBuilder().addQueryParameter("appkey", key)
            .addQueryParameter("appsecretkey", secret).addQueryParameter("scope", "oob")
            .addQueryParameter("grant_type", "client_credentials").build()
        val req = Request.Builder().url(url)
            .post(ByteArray(0).toRequestBody("application/x-www-form-urlencoded".toMediaType())).build()
        return try {
            http.newCall(req).execute().use { response ->
                val raw = response.body?.string().orEmpty()
                val body = try { JSONObject(raw) } catch (error: JSONException) {
                    if (!response.isSuccessful) throw tokenRejection(response.code, null, error)
                    throw NamuhAuthException("나무 인증 서버 응답이 JSON 형식이 아닙니다 (HTTP ${response.code}).", error)
                }
                val token = (body.opt("access_token") as? String)?.takeIf(String::isNotBlank)
                if (!response.isSuccessful || token == null || !body.isNull("error") && body.optString("error").isNotBlank()) {
                    throw tokenRejection(response.code, body)
                }
                // 공식 SDK는 만료시간이 생략된 성공 응답에 문서상 유효기간인 24시간을 사용한다.
                val ttl = if (body.isNull("expires_in")) TimeUnit.DAYS.toSeconds(1) else
                    body.optString("expires_in").toLongOrNull()?.takeIf { it > 0 }
                        ?: throw NamuhAuthException("나무 토큰 응답의 유효시간을 확인할 수 없습니다.")
                try { KisAccessToken(token, LocalDateTime.now().plusSeconds(ttl)) } catch (error: DateTimeException) {
                    throw NamuhAuthException("나무 토큰 응답의 만료시각을 확인할 수 없습니다.", error)
                } catch (error: ArithmeticException) {
                    throw NamuhAuthException("나무 토큰 응답의 만료시각을 확인할 수 없습니다.", error)
                }
            }
        } catch (error: NamuhAuthException) {
            throw error
        } catch (error: IOException) {
            val message = when (error) {
                is UnknownHostException -> "나무 인증 서버 주소를 찾지 못했습니다. 기기의 네트워크 연결을 확인해 주세요."
                is SSLException -> "나무 인증 서버와 보안 연결(TLS)을 맺지 못했습니다."
                is InterruptedIOException -> "나무 인증 서버 응답 시간이 초과되었습니다."
                is ConnectException -> "나무 인증 서버에 접속할 수 없습니다. 기기의 네트워크 연결을 확인해 주세요."
                else -> "나무 인증 서버와 통신하는 중 연결이 끊겼습니다."
            }
            throw NamuhAuthException(message, error)
        }
    }

    private fun tokenRejection(status: Int, body: JSONObject?, cause: Exception? = null): NamuhAuthException {
        // 게이트웨이가 돌려주는 원문에는 입력값이 포함될 수 있으므로 식별 가능한 오류 코드만 사용한다.
        val gatewayCode = sequenceOf("error_code", "error", "rsp_cd", "error_description", "rsp_msg")
            .mapNotNull { field -> body?.optString(field) }
            .firstNotNullOfOrNull { Regex("""\bIGW\d{5}\b""").find(it)?.value }
        val oauthCode = body?.optString("error")?.takeIf {
            it in setOf("invalid_client", "invalid_request", "invalid_grant", "invalid_scope", "unauthorized_client", "unsupported_grant_type")
        }
        val code = gatewayCode ?: oauthCode
        val reason = when (code) {
            "IGW40031" -> "나무 PLUG에서 App Key를 인식하지 못했습니다."
            "IGW40032", "invalid_client" -> "나무 PLUG에서 앱 인증 정보를 거절했습니다. 같은 앱에서 발급한 키와 시크릿인지 확인해 주세요."
            "IGW40301", "unauthorized_client" -> "나무 PLUG 포털에서 API 사용 권한을 확인해 주세요."
            "IGW42901", "IGW42902", "IGW42903" -> "나무 API 호출 한도에 도달했습니다. 잠시 후 다시 시도해 주세요."
            else -> when (status) {
                429 -> "나무 API 호출 한도에 도달했습니다. 잠시 후 다시 시도해 주세요."
                in 500..599 -> "나무 인증 서버에서 요청을 처리하지 못했습니다."
                in 200..299 -> "나무 인증 서버가 접근 토큰을 반환하지 않았습니다."
                else -> "나무 인증 서버가 토큰 발급 요청을 거절했습니다."
            }
        }
        val diagnostic = listOfNotNull("HTTP $status", code).joinToString(" · ")
        return NamuhAuthException("$reason ($diagnostic)", cause)
    }

    private data class Page(val data: JSONObject, val cursor: String?, val flag: String?)

    private suspend fun request(path: String, input: JSONObject, token: String, previous: Page? = null): Page {
        rateLock.withLock {
            val left = 250L - (android.os.SystemClock.elapsedRealtime() - lastRequest)
            if (left > 0) delay(left)
            lastRequest = android.os.SystemClock.elapsedRealtime()
        }
        val payload = JSONObject().put("Input_0", input).toString().toByteArray(Charsets.UTF_8)
        val body = object : okhttp3.RequestBody() {
            override fun contentType() = "application/json; charset=utf-8".toMediaType()
            override fun contentLength() = payload.size.toLong()
            override fun isOneShot() = path.startsWith("/krstock/order/")
            override fun writeTo(sink: okio.BufferedSink) { sink.write(payload) }
        }
        val req = Request.Builder().url(base + path).header("Authorization", "Bearer $token")
            .apply {
                previous?.cursor?.let { header("cts", it) }
                previous?.flag?.let { header("cts_flag", it) }
            }
            .post(body)
            .build()
        return http.newCall(req).execute().use { response ->
            if (response.code == 401) {
                invalidateToken(token)
                throw IOException("나무 접근 토큰이 만료되었습니다. 계좌를 다시 조회해 주세요.")
            }
            if (!response.isSuccessful) throw IOException("나무 요청 실패 (HTTP ${response.code}, $path)")
            val data = try { JSONObject(requireNotNull(response.body).string()) }
                catch (error: org.json.JSONException) { throw IOException("나무 응답의 JSON 형식을 확인할 수 없습니다. ($path)", error) }
            check(!data.has("error_code") && data.has("rsp_cd")) { "나무 응답을 확인해 주세요. (${data.optString("error_code")})" }
            Page(data, response.header("cts")?.trim()?.takeIf { it.isNotEmpty() }, response.header("cts_flag")?.trim())
        }
    }

    private suspend fun pages(path: String, input: JSONObject, token: String, read: (JSONObject) -> Unit) {
        var previous: Page? = null
        val seen = mutableSetOf<String>()
        while (true) {
            val page = request(path, input, token, previous)
            read(page.data)
            if (page.flag == "N" || (page.flag != "Y" && page.data.optString("rsp_cd") !in setOf("00165", "00218", "XA109"))) return
            check(page.cursor != null && seen.add(page.cursor)) { "나무 연속조회가 중단되었습니다. ($path)" }
            previous = page
        }
    }

    private fun JSONObject.rows(block: String): List<JSONObject> {
        val rows = optJSONArray(block)
        if (rows != null && rows.length() > 0) return (0 until rows.length()).map { rows.getJSONObject(it) }
        val msg = optString("rsp_msg")
        check(((msg.contains("없") || msg.contains("존재하지 않")) && (msg.contains("자료") || msg.contains("데이터") || msg.contains("내역") || msg.contains("잔고"))) ||
            (has("Output_0") && !isNull("Output_0") && msg.contains("조회") && (msg.contains("완료") || msg.contains("정상")))) {
            "나무 조회 실패 (${optString("rsp_cd")}) $msg"
        }
        return emptyList()
    }

    private fun JSONObject.output(): JSONObject = optJSONObject("Output_0")
        ?: throw IOException("나무 응답 확인 필요 (${optString("rsp_cd")}) ${optString("rsp_msg")}")

    suspend fun confirmAccount(token: String, account: String) {
        var found = false
        pages("/n2/acctinfo", JSONObject(), token) { body ->
            if (body.rows("Output_0").any { it.optString("acct_type") in setOf("01", "02") && it.optString("acct_no") == account }) found = true
        }
        require(found) { "이 앱 키에 연결된 나무 실전 계좌번호를 확인해 주세요." }
    }

    suspend fun balance(token: String, account: String): NamuhBalance {
        val input = JSONObject().put("act_no", account).put("bnc_bse_cd", "5").put("ltg_aot_dit_cd", "9")
            .put("aet_bse", "2").put("qut_dit_cd", "UNT").put("aly_qut_cd", "2")
        var summary: JSONObject? = null
        val holdings = mutableListOf<KisBalanceStock>()
        pages("/krstock/inquiry/v1/balance", input, token) { body ->
            body.optJSONObject("Output_0")?.let { summary = it }
            val rows = if ((body.optJSONArray("Output_1")?.length() ?: 0) == 0 && body.optJSONObject("Output_0")?.has("dca") == true)
                emptyList() else body.rows("Output_1")
            for (row in rows) {
                val name = row.getString("iem_nm").trim()
                if (isCmaOrRpBalance(name)) continue
                val code = row.getString("iem_cd").trim()
                val quantity = row.optString("itg_bnc_qty").trim().toBigDecimalOrNull()
                    ?: throw IOException("나무 보유 수량을 확인할 수 없습니다. (종목=$code)")
                if (quantity.signum() <= 0) continue
                holdings += KisBalanceStock(code, name, quantity.stripTrailingZeros().toPlainString(),
                    row.getString("phs_pr"), row.getString("now_pr"))
            }
        }
        val totals = checkNotNull(summary) { "나무 계좌 잔고 합계를 확인하지 못했습니다." }
        return NamuhBalance(totals.integer("dca"), totals.integer("tot_aet_amt"), holdings)
    }

    private fun isCmaOrRpBalance(label: String): Boolean {
        val compact = label.filterNot(Char::isWhitespace).uppercase()
        return when (compact) {
            "CMA", "RP", "CMARP", "원화RP" -> true
            else -> compact.startsWith("CMA원화RP")
        }
    }

    suspend fun executions(token: String, account: String, day: String): List<NamuhExecution> {
        val input = JSONObject().put("act_no", account).put("orr_dt", day).put("orr_mkt_cd", "00").put("ost_cns_dit", "0")
        val rows = mutableListOf<NamuhExecution>()
        pages("/krstock/inquiry/v1/dailyOrderExecution", input, token) { body ->
            body.rows("Output_0").forEach { row -> rows += NamuhExecution(row.getString("itg_orr_no"), row.getString("iem_cd"),
                row.getString("iem_nm"), row.getString("sby_dit_cd_nm"), row.integer("orr_qty"),
                row.integer("tot_cns_qty"), row.integer("ny_cns_qty")) }
        }
        return rows
    }

    suspend fun current(token: String, code: String, market: KisStockMarket): NamuhQuote {
        val input = JSONObject().put("iem_cd", code).put("market_cd", if (market == KisStockMarket.UNIFIED) "UNT" else market.name)
        val data = request("/krstock/quote/v1/currentPrice", input, token).data.output()
        check(data.getString("iem_cd").trim() == code) { "나무 시세의 종목코드가 요청과 다릅니다." }
        val price = data.integer("stck_prpr")
        require(price > 0L) { "나무 현재가를 확인할 수 없습니다." }
        val group = listOf("scrt_grp_isnm", "mrkt_div_isnm", "bstp_kor_isnm").joinToString(" ") { data.optString(it) }.uppercase()
        val policy = when {
            "ETF" in group || "ETN" in group -> KisQuoteUnitPolicy.ETF_ETN
            (data.optString("stck_fcam").toBigDecimalOrNull()?.signum() ?: 0) > 0 -> KisQuoteUnitPolicy.STOCK
            else -> KisQuoteUnitPolicy.UNKNOWN
        }
        return NamuhQuote(data.getString("iem_nm"), price, policy)
    }

    suspend fun available(token: String, account: String, code: String, side: KisOrderSide, limit: Long?): Long {
        val input = JSONObject().put("act_no", account).put("iem_cd", code)
        val buy = side == KisOrderSide.BUY
        if (buy) input.put("ost_dit_cd", "1").put("nmn_pr_tp_cd", if (limit == null) "05" else "01")
            .put("orr_pr", limit ?: 0L)
        else input.put("cfd_lon_cd", "00")
        val action = if (buy) "buyableQuantity" else "sellableQuantity"
        return request("/krstock/inquiry/v1/$action", input, token).data.output().integer(if (buy) "csh_orr_pbl_qty" else "sll_pbl_qty")
    }

    suspend fun order(token: String, account: String, p: NamuhOrderPreview): String {
        val input = JSONObject().put("act_no", account).put("iem_cd", p.code).put("orr_qty", p.quantity)
            .put("orr_pr", p.limit ?: 0L).put("nmn_pr_tp_cd", if (p.limit == null) "05" else "01")
            .put("orr_cnd_dit_cd", "00").put("ssl_nmn_pr_dit_cd", "00")
            .put("rmt_mkt_cd", p.market.orderExchangeCode).put("sor_mkt_sli_yn", "N")
        val path = if (p.side == KisOrderSide.BUY) "cashBuy" else "cashSell"
        val response = request("/krstock/order/v1/$path", input, token).data
        val number = response.optJSONObject("Output_0")?.optString("mkt_orr_no")?.trim()
        val message = response.optString("rsp_msg")
        check(number?.toLongOrNull()?.let { it > 0 } == true && message.isNotBlank() &&
            listOf("거부", "실패", "오류", "불가", "부족").none(message::contains)) {
            "나무 주문 접수 확인 필요 (${response.optString("rsp_cd")}) $message"
        }
        return requireNotNull(number)
    }

    private fun JSONObject.integer(field: String): Long = getString(field).trim().toBigDecimal().longValueExact()
}
