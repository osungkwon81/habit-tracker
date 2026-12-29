package com.habittracker.data.stock.ip

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.os.SystemClock
import android.util.Log
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.habittracker.HabitTrackerApplication
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

internal sealed interface PublicIpLookup {
    data object Unavailable : PublicIpLookup
    data object Checking : PublicIpLookup
    data object Failed : PublicIpLookup
    data class Confirmed(val reading: PublicIpReading) : PublicIpLookup
}

internal enum class PublicIpHistoryLoad { LOADING, READY, FAILED }

internal data class PublicIpHistoryState(
    val lookup: PublicIpLookup = PublicIpLookup.Unavailable,
    val historyLoad: PublicIpHistoryLoad = PublicIpHistoryLoad.LOADING,
    val latestPeriod: PublicIpPeriod? = null,
    val earlierPeriods: List<PublicIpPeriod> = emptyList(),
)

internal class PublicIpHistory(private val context: Context) {
    private val connectivity by lazy { context.getSystemService(ConnectivityManager::class.java) }
    private val store by lazy { PublicIpHistoryStore(context) }
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val collectionLock = Mutex()
    private val connection = MutableStateFlow<Connection?>(null)
    private var lastCollection: CompletedCollection? = null
    private val _state = MutableStateFlow(PublicIpHistoryState())
    val state = _state.asStateFlow()

    fun start() {
        scope.launch { collectionLock.withLock { loadHistory() } }
        scope.launch {
            connection.collectLatest { target ->
                if (target == null) {
                    _state.update { it.copy(lookup = PublicIpLookup.Unavailable) }
                } else {
                    collect(target, networkChanged = true)
                }
            }
        }
        try {
            val manager = checkNotNull(connectivity) { "Android 연결 상태 서비스를 사용할 수 없습니다." }
            manager.registerDefaultNetworkCallback(object : ConnectivityManager.NetworkCallback() {
                override fun onCapabilitiesChanged(network: Network, capabilities: NetworkCapabilities) {
                    connection.value = capabilities.collectableConnection(network)
                }

                override fun onLost(network: Network) {
                    connection.update { if (it?.network == network) null else it }
                }
            })
        } catch (error: RuntimeException) {
            Log.e(logTag, "기본 네트워크 전환 감시 등록 실패", error)
        }
        scope.launch {
            try {
                PublicIpCollectionWorker.schedule(context)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e(logTag, "공인 IPv4 주기 수집 예약 실패", error)
            }
        }
    }

    suspend fun collectPeriodically(): Boolean = withContext(Dispatchers.IO) {
        val target = activeConnection() ?: return@withContext true
        collect(target, networkChanged = false)
    }

    private suspend fun collect(target: Connection, networkChanged: Boolean): Boolean {
        val requestedAt = SystemClock.elapsedRealtime()
        return collectionLock.withLock {
            if (activeConnection() != target) return@withLock true
            val completed = lastCollection
            // 주기 작업과 전환 감지가 겹친 경우 먼저 완료한 조회를 재사용한다.
            if (completed != null && completed.connection == target && completed.elapsedAt >= requestedAt) {
                return@withLock true
            }
            if (networkChanged) _state.update { it.copy(lookup = PublicIpLookup.Checking) }

            val address = try {
                readIpv4(target.network)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                currentCoroutineContext().ensureActive()
                if (activeConnection() != target) return@withLock true
                Log.w(logTag, "공인 IPv4 조회 실패 (${target.transport})", error)
                _state.update { it.copy(lookup = PublicIpLookup.Failed) }
                return@withLock false
            }
            currentCoroutineContext().ensureActive()
            if (activeConnection() != target) return@withLock true

            val reading = PublicIpReading(address, target.transport, System.currentTimeMillis())
            _state.update { it.copy(lookup = PublicIpLookup.Confirmed(reading)) }
            if (!loadHistory()) return@withLock false
            try {
                val previous = _state.value.latestPeriod
                val period = store.record(previous, reading)
                _state.update { state ->
                    val earlier = if (previous != null && period.id != previous.id) {
                        listOf(previous) + state.earlierPeriods
                    } else {
                        state.earlierPeriods
                    }
                    state.copy(latestPeriod = period, earlierPeriods = earlier)
                }
            } catch (error: RuntimeException) {
                Log.e(logTag, "공인 IP 이력 저장 실패", error)
                _state.update { it.copy(historyLoad = PublicIpHistoryLoad.FAILED) }
                return@withLock false
            }
            lastCollection = CompletedCollection(target, SystemClock.elapsedRealtime())
            true
        }
    }

    private fun loadHistory(): Boolean {
        if (_state.value.historyLoad == PublicIpHistoryLoad.READY) return true
        return try {
            val periods = store.readPeriods()
            _state.update {
                it.copy(
                    historyLoad = PublicIpHistoryLoad.READY,
                    latestPeriod = periods.firstOrNull(),
                    earlierPeriods = periods.drop(1),
                )
            }
            true
        } catch (error: RuntimeException) {
            Log.e(logTag, "공인 IP 이력 읽기 실패", error)
            _state.update { it.copy(historyLoad = PublicIpHistoryLoad.FAILED) }
            false
        }
    }

    private fun activeConnection(): Connection? {
        val manager = connectivity ?: return null
        val network = manager.activeNetwork ?: return null
        return manager.getNetworkCapabilities(network)?.collectableConnection(network)
    }

    private fun NetworkCapabilities.collectableConnection(network: Network): Connection? {
        if (!hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)) return null
        val transport = when {
            hasTransport(NetworkCapabilities.TRANSPORT_VPN) -> PublicIpTransport.OTHER
            hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> PublicIpTransport.WIFI
            hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> PublicIpTransport.MOBILE
            else -> PublicIpTransport.OTHER
        }
        return Connection(network, transport)
    }

    private fun readIpv4(network: Network): String {
        val request = network.openConnection(ipv4Url) as HttpURLConnection
        try {
            request.connectTimeout = 5_000
            request.readTimeout = 5_000
            request.instanceFollowRedirects = false
            request.useCaches = false
            val status = request.responseCode
            if (status != HttpURLConnection.HTTP_OK) throw IOException("IPv4 조회 HTTP $status")
            val address = request.inputStream.bufferedReader(Charsets.US_ASCII).use { reader ->
                buildString {
                    repeat(32) {
                        val next = reader.read()
                        if (next == -1) return@buildString
                        append(next.toChar())
                    }
                    throw IOException("IPv4 응답이 너무 깁니다.")
                }.trim()
            }
            if (!ipv4Pattern.matches(address) || address.split('.').any { it.toInt() > 255 }) {
                throw IOException("IPv4 응답 형식이 올바르지 않습니다.")
            }
            return address
        } finally {
            request.disconnect()
        }
    }

    private data class Connection(val network: Network, val transport: PublicIpTransport)
    private data class CompletedCollection(val connection: Connection, val elapsedAt: Long)

    private companion object {
        const val logTag = "NamuhPublicIp"
        val ipv4Url = URL("https://api.ipify.org")
        val ipv4Pattern = Regex("(?:0|[1-9][0-9]{0,2})(?:\\.(?:0|[1-9][0-9]{0,2})){3}")
    }
}

class PublicIpCollectionWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val history = (applicationContext as HabitTrackerApplication).appContainer.publicIpHistory
        return if (history.collectPeriodically()) Result.success() else Result.failure()
    }

    internal companion object {
        fun schedule(context: Context) {
            val intervalMinutes = 30L
            val request = PeriodicWorkRequestBuilder<PublicIpCollectionWorker>(intervalMinutes, TimeUnit.MINUTES)
                .setInitialDelay(intervalMinutes, TimeUnit.MINUTES)
                .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
                .build()
            WorkManager.getInstance(context)
                .enqueueUniquePeriodicWork("namuh-public-ip-collection", ExistingPeriodicWorkPolicy.KEEP, request)
                .result.get()
        }
    }
}
