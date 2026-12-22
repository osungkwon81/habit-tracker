package com.habittracker.ui.components

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.gestures.snapping.rememberSnapFlingBehavior
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.habittracker.R
import kotlinx.coroutines.launch
import java.time.LocalDate
import java.time.LocalTime
import java.time.YearMonth
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.abs

private val PickerDateFormat = DateTimeFormatter.ofPattern("uuuu년 M월 d일 EEEE", Locale.KOREAN)
private val PickerMonthFormat = DateTimeFormatter.ofPattern("uuuu년 M월", Locale.KOREAN)
private val PickerWeekdays = listOf("일", "월", "화", "수", "목", "금", "토")

@Composable
fun AppDatePicker(
    initialDate: LocalDate?,
    onDismiss: () -> Unit,
    onSelect: (LocalDate) -> Unit,
    enabled: Boolean = true,
) {
    val today = remember { LocalDate.now() }
    val initialMonth = YearMonth.from(initialDate ?: today)
    val firstYear = minOf(1900, initialMonth.year, today.year)
    val lastYear = maxOf(2100, initialMonth.year, today.year)
    var selectedDateText by rememberSaveable { mutableStateOf(initialDate?.toString()) }
    var monthText by rememberSaveable { mutableStateOf(initialMonth.toString()) }
    var directInput by rememberSaveable { mutableStateOf(false) }
    var dateInput by rememberSaveable { mutableStateOf(initialDate?.toString().orEmpty()) }
    val selectedDate = selectedDateText?.let(LocalDate::parse)
    val month = YearMonth.parse(monthText)
    val inputDate = remember(dateInput, firstYear, lastYear) {
        runCatching { LocalDate.parse(dateInput.trim()) }.getOrNull()
            ?.takeIf { it.year in firstYear..lastYear }
    }
    val dateToConfirm = if (directInput) inputDate else selectedDate

    fun selectDate(date: LocalDate) {
        selectedDateText = date.toString()
        monthText = YearMonth.from(date).toString()
        dateInput = date.toString()
    }

    AppBottomSheet(
        title = "날짜 선택",
        onDismiss = onDismiss,
        bottomBar = {
            AppButtonRow(
                primaryText = "선택",
                onPrimaryClick = { dateToConfirm?.let(onSelect) },
                primaryEnabled = enabled && dateToConfirm != null,
                secondaryText = "오늘",
                onSecondaryClick = { selectDate(today) },
                secondaryEnabled = enabled,
                modifier = Modifier.padding(top = AppSpacing.xs, bottom = AppSpacing.xs),
            )
        },
    ) {
        Column(
            modifier = Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = dateToConfirm?.format(PickerDateFormat) ?: "날짜를 선택해 주세요",
                    modifier = Modifier.weight(1f),
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.onSurface,
                )
                TextButton(
                    onClick = {
                        if (directInput) inputDate?.let(::selectDate) else dateInput = selectedDateText.orEmpty()
                        directInput = !directInput
                    },
                ) { Text(if (directInput) "달력" else "직접 입력") }
            }
            if (directInput) {
                AppTextField(
                    value = dateInput,
                    onValueChange = { dateInput = it },
                    label = "날짜",
                    singleLine = true,
                    isError = dateInput.isNotBlank() && inputDate == null,
                    supportingText = if (dateInput.isNotBlank() && inputDate == null) {
                        "$firstYear~${lastYear}년의 날짜를 YYYY-MM-DD 형식으로 입력해 주세요."
                    } else "YYYY-MM-DD",
                )
            } else {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    AppIconButton(
                        icon = R.drawable.ic_chevron_right,
                        label = "이전 달",
                        rotation = 180f,
                        enabled = month > YearMonth.of(firstYear, 1),
                        onClick = { monthText = month.minusMonths(1).toString() },
                    )
                    Box(Modifier.weight(1f), contentAlignment = Alignment.Center) {
                        Text(
                            text = month.format(PickerMonthFormat),
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold,
                            modifier = Modifier.semantics { heading() },
                        )
                    }
                    AppIconButton(
                        icon = R.drawable.ic_chevron_right,
                        label = "다음 달",
                        enabled = month < YearMonth.of(lastYear, 12),
                        onClick = { monthText = month.plusMonths(1).toString() },
                    )
                }
                PickerCalendar(month, today, selectedDate, ::selectDate)
            }
        }
    }
}

@Composable
private fun PickerCalendar(
    month: YearMonth,
    today: LocalDate,
    selectedDate: LocalDate?,
    onSelect: (LocalDate) -> Unit,
) {
    val firstDayOffset = month.atDay(1).dayOfWeek.value % 7
    val dayCount = month.lengthOfMonth()
    val weekCount = (firstDayOffset + dayCount + 6) / 7
    val minimumDayWidth = maxOf(40.dp, with(LocalDensity.current) { 24.sp.toDp() })
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val calendarWidth = maxOf(maxWidth, minimumDayWidth * 7)
        Column(
            modifier = Modifier.horizontalScroll(rememberScrollState()).width(calendarWidth).selectableGroup(),
        ) {
            Row(Modifier.fillMaxWidth()) {
                PickerWeekdays.forEach { weekday ->
                    Box(
                        modifier = Modifier.weight(1f).padding(vertical = AppSpacing.xs),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            text = weekday,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }
            repeat(weekCount) { week ->
                Row(Modifier.fillMaxWidth()) {
                    repeat(7) { weekday ->
                        val day = week * 7 + weekday - firstDayOffset + 1
                        if (day in 1..dayCount) {
                            val date = month.atDay(day)
                            PickerCalendarDay(
                                date = date,
                                isToday = date == today,
                                selected = date == selectedDate,
                                onClick = { onSelect(date) },
                                modifier = Modifier.weight(1f),
                            )
                        } else {
                            Box(Modifier.weight(1f).heightIn(min = 48.dp))
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun PickerCalendarDay(
    date: LocalDate,
    isToday: Boolean,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val colors = MaterialTheme.colorScheme
    val shape = MaterialTheme.shapes.medium
    val label = date.format(PickerDateFormat) + if (isToday) ", 오늘" else ""
    Box(
        modifier = modifier
            .heightIn(min = 48.dp)
            .selectable(selected = selected, role = Role.RadioButton, onClick = onClick)
            .semantics { contentDescription = label }
            .padding(2.dp),
        contentAlignment = Alignment.Center,
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 44.dp)
                .then(if (selected) Modifier.background(colors.primary, shape) else Modifier)
                .then(if (isToday && !selected) Modifier.border(1.dp, colors.primary, shape) else Modifier),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = date.dayOfMonth.toString(),
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = if (selected || isToday) FontWeight.SemiBold else FontWeight.Normal,
                color = if (selected) colors.onPrimary else if (isToday) colors.primary else colors.onSurface,
                modifier = Modifier.clearAndSetSemantics {},
            )
        }
    }
}

@Composable
fun AppTimePicker(
    initialTime: LocalTime,
    onDismiss: () -> Unit,
    onSelect: (LocalTime) -> Unit,
    enabled: Boolean = true,
) {
    val hourState = rememberLazyListState(initialTime.hour)
    val minuteState = rememberLazyListState(initialTime.minute)
    val hour by remember(hourState) { derivedStateOf { hourState.centeredIndex() } }
    val minute by remember(minuteState) { derivedStateOf { minuteState.centeredIndex() } }

    AppBottomSheet(
        title = "시간 선택",
        onDismiss = onDismiss,
        bottomBar = {
            AppPrimaryButton(
                text = "선택",
                onClick = { onSelect(LocalTime.of(hour, minute)) },
                enabled = enabled && !hourState.isScrollInProgress && !minuteState.isScrollInProgress,
                modifier = Modifier.fillMaxWidth().padding(top = AppSpacing.xs, bottom = AppSpacing.xs),
            )
        },
    ) {
        Column(
            modifier = Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(AppSpacing.sm),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                PickerTimeWheel("시", 24, hourState, hour, Modifier.weight(1f))
                PickerTimeWheel("분", 60, minuteState, minute, Modifier.weight(1f))
            }
        }
    }
}

private fun LazyListState.centeredIndex(): Int {
    val layout = layoutInfo
    val center = (layout.viewportStartOffset + layout.viewportEndOffset) / 2
    return layout.visibleItemsInfo.minByOrNull { abs(it.offset + it.size / 2 - center) }?.index
        ?: firstVisibleItemIndex
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun PickerTimeWheel(
    unit: String,
    count: Int,
    state: LazyListState,
    selected: Int,
    modifier: Modifier = Modifier,
) {
    val scope = rememberCoroutineScope()
    val colors = MaterialTheme.colorScheme
    val rowHeight = maxOf(48.dp, with(LocalDensity.current) { 32.sp.toDp() } + AppSpacing.sm)
    Column(modifier = modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(unit, style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant)
        Box(Modifier.fillMaxWidth().height(rowHeight * 3), contentAlignment = Alignment.Center) {
            Box(
                Modifier.fillMaxWidth().height(rowHeight)
                    .background(colors.primaryContainer, MaterialTheme.shapes.medium),
            )
            LazyColumn(
                modifier = Modifier.fillMaxWidth().height(rowHeight * 3).selectableGroup(),
                state = state,
                contentPadding = PaddingValues(vertical = rowHeight),
                flingBehavior = rememberSnapFlingBehavior(state),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                items(count) { value ->
                    val isSelected = value == selected
                    Box(
                        modifier = Modifier.fillMaxWidth().height(rowHeight)
                            .selectable(selected = isSelected, role = Role.RadioButton) {
                                scope.launch { state.animateScrollToItem(value) }
                            }
                            .semantics { contentDescription = "$value$unit" },
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            text = value.toString().padStart(2, '0'),
                            style = MaterialTheme.typography.headlineSmall,
                            color = if (isSelected) colors.onPrimaryContainer else colors.onSurfaceVariant,
                            fontWeight = if (isSelected) FontWeight.SemiBold else FontWeight.Normal,
                            modifier = Modifier.clearAndSetSemantics {},
                        )
                    }
                }
            }
        }
    }
}
