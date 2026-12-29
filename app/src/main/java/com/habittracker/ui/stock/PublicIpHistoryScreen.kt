package com.habittracker.ui.stock

import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.lazy.items
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.stock.ip.PublicIpHistory
import com.habittracker.data.stock.ip.PublicIpHistoryLoad
import com.habittracker.data.stock.ip.PublicIpHistoryState
import com.habittracker.data.stock.ip.PublicIpLookup
import com.habittracker.data.stock.ip.PublicIpPeriod
import com.habittracker.data.stock.ip.PublicIpTransport
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppErrorState
import com.habittracker.ui.components.AppHeroCard
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppSummaryCard
import com.habittracker.ui.components.AppSummaryValue
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTableRow
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

internal class PublicIpHistoryViewModel(history: PublicIpHistory) : ViewModel() {
    val state = history.state
}

@Composable
internal fun PublicIpHistoryScreen(viewModel: PublicIpHistoryViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    BoxWithConstraints {
        val contentWidth = minOf(maxWidth, 840.dp) - AppSpacing.screen * 2
        val tableWidth = 320.dp * LocalDensity.current.fontScale.coerceAtLeast(1f)
        PublicIpHistoryContent(state, compactTable = contentWidth < tableWidth)
    }
}

@Composable
private fun PublicIpHistoryContent(state: PublicIpHistoryState, compactTable: Boolean) {
    val columnWeights = if (compactTable) listOf(1f, 1.15f) else listOf(1.35f, 1f, 1f)
    AppScreen {
        item { AppHeroCard(title = "공인 IP 변경 이력") }
        item { AppSectionHeader(title = "현재 공인 IPv4") }
        item {
            when (val lookup = state.lookup) {
                PublicIpLookup.Unavailable -> AppSupportText("인터넷이 연결되면 공인 IPv4를 확인합니다.")
                PublicIpLookup.Checking -> AppLoadingCard("공인 IPv4 확인 중")
                PublicIpLookup.Failed -> AppErrorState("공인 IPv4를 확인하지 못했습니다. 다음 수집 때 다시 확인합니다.")
                is PublicIpLookup.Confirmed -> AppSummaryCard {
                    val reading = lookup.reading
                    AppSummaryValue(reading.address)
                    AppSupportText("${reading.transport.label} · ${reading.address.ipRange()}")
                    AppSupportText("확인 ${formatIpTime(reading.confirmedAt)}")
                }
            }
        }
        item { AppSupportText("네트워크 전환 시와 30분 주기로 확인합니다. 절전 시 지연될 수 있습니다.") }
        item { AppSectionHeader(title = "변경 이력") }
        when (state.historyLoad) {
            PublicIpHistoryLoad.LOADING -> item { AppLoadingCard("공인 IP 이력 불러오는 중") }
            PublicIpHistoryLoad.FAILED -> item { AppErrorState("공인 IP 이력을 읽거나 저장하지 못했습니다.") }
            PublicIpHistoryLoad.READY -> if (state.latestPeriod == null) {
                item { AppEmptyCard("아직 수집된 공인 IP가 없습니다.") }
            }
        }
        val latestPeriod = state.latestPeriod
        if (latestPeriod != null) {
            item {
                AppTableRow(
                    values = if (compactTable) listOf("공인 IPv4", "확인 시각") else listOf("공인 IPv4", "최초 확인", "마지막 확인"),
                    modifier = Modifier.semantics(mergeDescendants = true) { heading() },
                    header = true,
                    columnWeights = columnWeights,
                )
            }
            item(key = latestPeriod.id) { PublicIpPeriodRow(latestPeriod, compactTable, columnWeights) }
        }
        items(state.earlierPeriods, key = { it.id }) { period ->
            PublicIpPeriodRow(period, compactTable, columnWeights)
        }
    }
}

@Composable
private fun PublicIpPeriodRow(period: PublicIpPeriod, compactTable: Boolean, columnWeights: List<Float>) {
    val reading = period.latest
    val first = formatIpTime(period.firstConfirmedAt)
    val last = formatIpTime(reading.confirmedAt)
    val range = reading.address.ipRange()
    val transport = if (reading.transport == PublicIpTransport.MOBILE) "모바일 데이터" else reading.transport.label
    val connection = "대역 $range\n$transport"
    val values = if (compactTable) {
        listOf(reading.address, "최초 $first\n마지막 $last")
    } else {
        listOf(reading.address, first.substringBefore(' '), last.substringBefore(' '))
    }
    val supportingValues = if (compactTable) listOf(connection) else {
        listOf(connection, first.substringAfter(' '), last.substringAfter(' '))
    }
    AppTableRow(
        values = values,
        modifier = Modifier.clearAndSetSemantics {
            contentDescription = "공인 IPv4 ${reading.address}, 대역 $range, 최초 확인 $first, 마지막 확인 $last, $transport"
        },
        columnWeights = columnWeights,
        supportingValues = supportingValues,
    )
}

private val PublicIpTransport.label: String
    get() = when (this) {
        PublicIpTransport.WIFI -> "Wi-Fi"
        PublicIpTransport.MOBILE -> "모바일 데이터 (LTE·5G)"
        PublicIpTransport.OTHER -> "기타 연결"
    }

private fun String.ipRange(): String = "${substringBeforeLast('.')}.*"

private val ipTimeFormat = DateTimeFormatter.ofPattern("yyyy.MM.dd HH:mm:ss")

private fun formatIpTime(epochMillis: Long): String =
    Instant.ofEpochMilli(epochMillis).atZone(ZoneId.systemDefault()).format(ipTimeFormat)
