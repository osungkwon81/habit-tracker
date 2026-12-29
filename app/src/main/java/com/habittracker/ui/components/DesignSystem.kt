package com.habittracker.ui.components

import androidx.annotation.DrawableRes
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.ime
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.ui.text.TextStyle
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.TextButton
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.SheetValue
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.Surface
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.habittracker.ui.theme.LocalAppSemanticColors

object AppSpacing {
    val xxs = 4.dp
    val xs = 8.dp
    val compact = 12.dp
    val sm = 16.dp
    val md = 24.dp
    val lg = 32.dp
    val screen = 20.dp
}

@Composable
fun AppFeatureIcon(key: String, @DrawableRes iconRes: Int, modifier: Modifier = Modifier) {
    val colors = LocalAppSemanticColors.current
    val tone = when (key.substringBefore('/')) {
        "stock", "exchange" -> colors.finance
        "card" -> colors.spending
        "lottery", "lotto" -> colors.lottery
        "memo", "diary" -> colors.notes
        else -> MaterialTheme.colorScheme.primary
    }
    Box(
        modifier = modifier.clip(MaterialTheme.shapes.medium).background(tone.copy(alpha = 0.12f)),
        contentAlignment = Alignment.Center,
    ) {
        androidx.compose.material3.Icon(
            painter = androidx.compose.ui.res.painterResource(iconRes),
            contentDescription = null,
            tint = tone,
            modifier = Modifier.padding(8.dp).fillMaxSize(),
        )
    }
}

val LocalAppSnackbar = staticCompositionLocalOf<SnackbarHostState> { error("Snackbar host is missing") }

class AppNavigationGuard {
    var hasUnsavedChanges by mutableStateOf(false)
    var pendingAction by mutableStateOf<(() -> Unit)?>(null)
    var onDiscardChanges: (() -> Unit)? = null

    fun navigate(action: () -> Unit) {
        if (hasUnsavedChanges) pendingAction = action else action()
    }

    fun discardChanges() {
        hasUnsavedChanges = false
        onDiscardChanges?.invoke()
    }
}

val LocalAppNavigationGuard = staticCompositionLocalOf<AppNavigationGuard> { error("Navigation guard is missing") }

@Composable
fun AppScaffold(
    snackbar: SnackbarHostState,
    topBar: @Composable () -> Unit = {},
    bottomBar: @Composable () -> Unit = {},
    content: @Composable (PaddingValues) -> Unit,
) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = { SnackbarHost(snackbar) },
        topBar = topBar,
        bottomBar = bottomBar,
        content = content,
    )
}

@Composable
fun <T> AppNavigationBar(
    items: List<T>,
    isSelected: (T) -> Boolean,
    label: (T) -> String,
    icon: @Composable (T, Color) -> Unit,
    onSelect: (T) -> Unit,
) {
    Surface(color = MaterialTheme.colorScheme.surface) {
        Column {
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            Row(Modifier.fillMaxWidth().navigationBarsPadding().selectableGroup()) {
                items.forEach { item ->
                    val selected = isSelected(item)
                    val color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant
                    Column(
                        modifier = Modifier.weight(1f)
                            .selectable(selected = selected, role = Role.Tab, onClick = { onSelect(item) })
                            .heightIn(min = 60.dp)
                            .padding(vertical = AppSpacing.xxs),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center,
                    ) {
                        Box(
                            modifier = Modifier.size(width = 48.dp, height = 30.dp).clip(MaterialTheme.shapes.large)
                                .background(if (selected) MaterialTheme.colorScheme.primaryContainer else Color.Transparent),
                            contentAlignment = Alignment.Center,
                        ) { icon(item, color) }
                        Text(
                            label(item),
                            color = color,
                            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                        )
                    }
                }
            }
        }
    }
}

/**
 * 모든 화면이 같은 여백과 배경을 사용하도록 만든 최상위 화면 컨테이너다.
 *
 * [content]가 `LazyListScope.() -> Unit`인 것은 Kotlin의 수신 객체 지정 람다 예시다.
 * 호출하는 쪽에서는 `item { ... }`, `items(...)`를 바로 사용할 수 있다.
 */
@Composable
fun AppScreen(
    modifier: Modifier = Modifier,
    bottomBar: (@Composable () -> Unit)? = null,
    floatingAction: (@Composable () -> Unit)? = null,
    topBar: (@Composable () -> Unit)? = null,
    content: LazyListScope.() -> Unit,
) {
    Column(
        modifier = modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .imePadding(),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        topBar?.let {
            Box(
                Modifier.widthIn(max = 840.dp).fillMaxWidth().padding(horizontal = AppSpacing.screen),
            ) { it() }
        }
        LazyColumn(
            modifier = Modifier.weight(1f).widthIn(max = 840.dp).fillMaxWidth(),
            contentPadding = PaddingValues(
                start = AppSpacing.screen,
                end = AppSpacing.screen,
                top = AppSpacing.xs,
                bottom = AppSpacing.md,
            ),
            verticalArrangement = Arrangement.spacedBy(AppSpacing.sm),
            content = content,
        )
        if (floatingAction != null && WindowInsets.ime.getBottom(LocalDensity.current) == 0) {
            Box(
                modifier = Modifier.widthIn(max = 840.dp).fillMaxWidth()
                    .padding(horizontal = AppSpacing.screen, vertical = AppSpacing.xs),
                contentAlignment = Alignment.CenterEnd,
            ) { floatingAction() }
        }
        bottomBar?.let {
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            Box(Modifier.widthIn(max = 840.dp).fillMaxWidth().background(MaterialTheme.colorScheme.surface)
                .padding(horizontal = AppSpacing.screen, vertical = AppSpacing.compact)) { it() }
        }
    }
}

/** 텍스트가 길면 줄바꿈하는 공통 표 행. 작업 버튼은 오른쪽에 둔다. */
@Composable
fun AppTableRow(
    values: List<String>,
    modifier: Modifier = Modifier,
    header: Boolean = false,
    firstColumnColor: Color? = null,
    columnWeights: List<Float> = emptyList(),
    supportingValues: List<String> = emptyList(),
    trailingContent: (@Composable () -> Unit)? = null,
) {
    Column(modifier.fillMaxWidth()) {
        Row(
            Modifier.fillMaxWidth().then(if (header) Modifier.background(MaterialTheme.colorScheme.surfaceVariant) else Modifier)
                .padding(horizontal = 12.dp, vertical = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = if (supportingValues.isEmpty()) Alignment.CenterVertically else Alignment.Top,
        ) {
            values.forEachIndexed { index, value ->
                val alignment = if (index == 0) androidx.compose.ui.text.style.TextAlign.Start else androidx.compose.ui.text.style.TextAlign.End
                Column(
                    modifier = Modifier.weight(columnWeights.getOrNull(index) ?: 1f),
                    verticalArrangement = Arrangement.spacedBy(AppSpacing.xxs),
                ) {
                    Text(
                        text = value,
                        modifier = Modifier.fillMaxWidth(),
                        style = if (header) MaterialTheme.typography.labelLarge else MaterialTheme.typography.bodyMedium,
                        color = (if (index == 0) firstColumnColor else null)
                            ?: if (header) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSurface,
                        textAlign = alignment,
                    )
                    supportingValues.getOrNull(index)?.let { supportingValue ->
                        Text(
                            text = supportingValue,
                            modifier = Modifier.fillMaxWidth(),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            textAlign = alignment,
                        )
                    }
                }
            }
            if (trailingContent != null) Box(Modifier.width(88.dp), contentAlignment = Alignment.CenterEnd) { trailingContent() }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
}

/**
 * 제목 영역의 공통 레이아웃이다.
 * nullable 매개변수와 Composable 슬롯을 사용해 화면마다 필요한 내용만 선택적으로 끼운다.
 */
@Composable
fun AppHeroCard(
    title: String,
    description: String? = null,
    icon: String? = null,
    @DrawableRes iconRes: Int? = null,
    eyebrow: String? = null,
    status: String? = null,
    modifier: Modifier = Modifier,
    trailingAction: (@Composable () -> Unit)? = null,
    onBack: (() -> Unit)? = null,
    action: (@Composable () -> Unit)? = null,
) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
        AppTopBar(onBack = onBack, trailingAction = trailingAction) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(AppSpacing.sm),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (iconRes != null || !icon.isNullOrBlank()) {
                    Box(
                        modifier = Modifier
                            .size(36.dp)
                            .clip(MaterialTheme.shapes.medium)
                            .background(MaterialTheme.colorScheme.surface),
                        contentAlignment = Alignment.Center,
                    ) {
                        if (iconRes != null) {
                            androidx.compose.foundation.Image(
                                painter = androidx.compose.ui.res.painterResource(iconRes),
                                contentDescription = null,
                                modifier = Modifier.size(32.dp),
                                contentScale = androidx.compose.ui.layout.ContentScale.Fit,
                            )
                        } else {
                            Text(icon.orEmpty(), style = MaterialTheme.typography.headlineSmall)
                        }
                    }
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    if (!eyebrow.isNullOrBlank()) {
                        Text(eyebrow, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Text(
                        title,
                        modifier = Modifier.semantics { heading() },
                        style = MaterialTheme.typography.headlineSmall,
                        color = MaterialTheme.colorScheme.onBackground,
                    )
                    if (!description.isNullOrBlank()) {
                        Text(description, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
        if (!status.isNullOrBlank()) {
            Text(status, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        action?.let {
            Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) { it() }
        }
    }
}

@Composable
fun AppTopBar(
    modifier: Modifier = Modifier,
    onBack: (() -> Unit)? = null,
    trailingAction: (@Composable () -> Unit)? = null,
    title: (@Composable () -> Unit)? = null,
) {
    Row(modifier.fillMaxWidth().heightIn(min = 56.dp), verticalAlignment = Alignment.CenterVertically) {
        onBack?.let {
            IconButton(onClick = it, modifier = Modifier.size(48.dp).semantics { contentDescription = "뒤로" }) {
                val color = MaterialTheme.colorScheme.onSurface
                Canvas(Modifier.size(24.dp)) {
                    val middle = center.y
                    val start = size.width * 0.24f
                    val arrow = size.width * 0.28f
                    val stroke = 1.8.dp.toPx()
                    drawLine(color, Offset(start, middle), Offset(size.width * 0.8f, middle), stroke, StrokeCap.Round)
                    drawLine(color, Offset(start, middle), Offset(start + arrow, middle - arrow), stroke, StrokeCap.Round)
                    drawLine(color, Offset(start, middle), Offset(start + arrow, middle + arrow), stroke, StrokeCap.Round)
                }
            }
        }
        Box(Modifier.weight(1f)) { title?.invoke() }
        trailingAction?.invoke()
    }
}

@Composable
fun AppIconButton(
    @DrawableRes icon: Int,
    label: String,
    onClick: () -> Unit,
    enabled: Boolean = true,
    rotation: Float = 0f,
    tint: Color? = null,
) {
    IconButton(onClick = onClick, enabled = enabled, modifier = Modifier.size(48.dp)) {
        Icon(
            painterResource(icon),
            contentDescription = label,
            modifier = Modifier.size(24.dp).rotate(rotation),
            tint = tint ?: androidx.compose.material3.LocalContentColor.current,
        )
    }
}

@Composable
fun AppFloatingActionButton(label: String, onClick: () -> Unit) {
    ExtendedFloatingActionButton(
        modifier = Modifier.semantics { contentDescription = label },
        text = { Text(label, modifier = Modifier.clearAndSetSemantics {}) },
        icon = { Text("+", modifier = Modifier.clearAndSetSemantics {}, style = MaterialTheme.typography.titleLarge) },
        onClick = onClick,
        containerColor = MaterialTheme.colorScheme.primary,
        contentColor = MaterialTheme.colorScheme.onPrimary,
        elevation = FloatingActionButtonDefaults.elevation(defaultElevation = 0.dp),
    )
}

@Composable
fun AppSummaryCard(
    modifier: Modifier = Modifier,
    highlighted: Boolean = false,
    content: @Composable ColumnScope.() -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = MaterialTheme.shapes.large,
        color = if (highlighted) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surface,
        contentColor = if (highlighted) MaterialTheme.colorScheme.onPrimaryContainer else MaterialTheme.colorScheme.onSurface,
    ) {
        Column(Modifier.padding(AppSpacing.sm), verticalArrangement = Arrangement.spacedBy(AppSpacing.xs), content = content)
    }
}

@Composable
fun AppSummaryValue(value: String, modifier: Modifier = Modifier) {
    Text(value, modifier = modifier, style = MaterialTheme.typography.displaySmall)
}

@Composable
fun AppSectionCard(
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit,
) {
    Column(modifier = modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = AppSpacing.compact),
            verticalArrangement = Arrangement.spacedBy(AppSpacing.compact),
            content = content,
        )
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
}

@Composable
fun AppPrimaryButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    Button(
        onClick = onClick,
        modifier = modifier
            .sizeIn(minHeight = 52.dp),
        enabled = enabled,
        shape = MaterialTheme.shapes.medium,
        contentPadding = PaddingValues(horizontal = AppSpacing.screen, vertical = AppSpacing.compact),
        colors = ButtonDefaults.buttonColors(
            containerColor = MaterialTheme.colorScheme.primary,
            contentColor = MaterialTheme.colorScheme.onPrimary,
        ),
        elevation = ButtonDefaults.buttonElevation(defaultElevation = 0.dp, pressedElevation = 0.dp),
    ) {
        Text(text = text, style = MaterialTheme.typography.labelLarge)
    }
}

@Composable
fun AppSaveButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    text: String = "저장",
    enabled: Boolean = true,
) {
    AppPrimaryButton(
        text = text,
        onClick = onClick,
        modifier = modifier,
        enabled = enabled,
    )
}

@Composable
fun AppEditButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    text: String = "수정",
    enabled: Boolean = true,
) {
    AppPrimaryButton(
        text = text,
        onClick = onClick,
        modifier = modifier,
        enabled = enabled,
    )
}

@Composable
fun AppSecondaryButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    compact: Boolean = false,
    showBorder: Boolean = false,
) {
    Button(
        onClick = onClick,
        modifier = modifier
            .sizeIn(minHeight = if (compact) 48.dp else 52.dp),
        enabled = enabled,
        shape = MaterialTheme.shapes.medium,
        contentPadding = if (compact) PaddingValues(horizontal = 8.dp, vertical = 6.dp)
            else PaddingValues(horizontal = AppSpacing.screen, vertical = AppSpacing.compact),
        colors = ButtonDefaults.buttonColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant,
            contentColor = MaterialTheme.colorScheme.onSurface,
        ),
        border = if (showBorder) BorderStroke(
            1.dp,
            if (enabled) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.outlineVariant,
        ) else null,
        elevation = ButtonDefaults.buttonElevation(defaultElevation = 0.dp, pressedElevation = 0.dp),
    ) {
        Text(text = text, style = if (compact) MaterialTheme.typography.labelMedium else MaterialTheme.typography.labelLarge)
    }
}

@Composable
fun AppTextField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    readOnly: Boolean = false,
    singleLine: Boolean = false,
    minLines: Int = 1,
    enabled: Boolean = true,
    visualTransformation: VisualTransformation = VisualTransformation.None,
    trailingContent: (@Composable () -> Unit)? = null,
    trailingOverlay: (@Composable BoxScope.() -> Unit)? = null,
    keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
    isError: Boolean = false,
    supportingText: String? = null,
) {
    Box(modifier = modifier.fillMaxWidth()) {
        AppOutlinedTextField(
            value = value,
            onValueChange = onValueChange,
            modifier = Modifier.fillMaxWidth(),
            readOnly = readOnly,
            singleLine = singleLine,
            minLines = minLines,
            enabled = enabled,
            label = { Text(label) },
            visualTransformation = visualTransformation,
            trailingIcon = trailingContent,
            keyboardOptions = keyboardOptions,
            isError = isError,
            supportingText = if (supportingText != null) { { Text(supportingText) } } else null,
        )
        trailingOverlay?.invoke(this)
    }
}

@Composable
fun AppOutlinedTextField(
    value: String,
    onValueChange: (String) -> Unit,
    modifier: Modifier = Modifier,
    label: (@Composable () -> Unit)? = null,
    singleLine: Boolean = false,
    minLines: Int = 1,
    readOnly: Boolean = false,
    enabled: Boolean = true,
    isError: Boolean = false,
    supportingText: (@Composable () -> Unit)? = null,
    trailingIcon: (@Composable () -> Unit)? = null,
    visualTransformation: VisualTransformation = VisualTransformation.None,
    keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
    keyboardActions: KeyboardActions = KeyboardActions.Default,
    textStyle: TextStyle = MaterialTheme.typography.bodyLarge,
    leadingIcon: (@Composable () -> Unit)? = null,
) {
    OutlinedTextField(
        value = value, onValueChange = onValueChange, modifier = modifier,
        label = label, singleLine = singleLine, minLines = minLines,
        readOnly = readOnly, enabled = enabled, isError = isError,
        supportingText = supportingText, leadingIcon = leadingIcon, trailingIcon = trailingIcon,
        visualTransformation = visualTransformation,
        keyboardOptions = keyboardOptions, keyboardActions = keyboardActions, textStyle = textStyle,
        shape = MaterialTheme.shapes.medium,
        colors = appOutlinedTextFieldColors(),
    )
}

@Composable
fun AppOutlinedTextField(
    value: TextFieldValue,
    onValueChange: (TextFieldValue) -> Unit,
    modifier: Modifier = Modifier,
    label: (@Composable () -> Unit)? = null,
    minLines: Int = 1,
    trailingIcon: (@Composable () -> Unit)? = null,
    supportingText: (@Composable () -> Unit)? = null,
) {
    OutlinedTextField(
        value = value, onValueChange = onValueChange, modifier = modifier,
        label = label, minLines = minLines, trailingIcon = trailingIcon, supportingText = supportingText,
        textStyle = MaterialTheme.typography.bodyLarge,
        shape = MaterialTheme.shapes.medium,
        colors = appOutlinedTextFieldColors(),
    )
}

@Composable
private fun appOutlinedTextFieldColors() = OutlinedTextFieldDefaults.colors(
    focusedBorderColor = MaterialTheme.colorScheme.primary,
    unfocusedBorderColor = MaterialTheme.colorScheme.outline,
    focusedContainerColor = MaterialTheme.colorScheme.surface,
    unfocusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
    errorContainerColor = MaterialTheme.colorScheme.errorContainer.copy(alpha = 0.35f),
    disabledContainerColor = MaterialTheme.colorScheme.surfaceVariant,
    focusedTextColor = MaterialTheme.colorScheme.onSurface,
    unfocusedTextColor = MaterialTheme.colorScheme.onSurface,
)

@Composable
fun AppSearchBar(value: String, onValueChange: (String) -> Unit, label: String, modifier: Modifier = Modifier) {
    AppOutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        modifier = modifier.fillMaxWidth(),
        label = { Text(label) },
        singleLine = true,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
        leadingIcon = {
            val color = MaterialTheme.colorScheme.onSurfaceVariant
            Canvas(Modifier.size(20.dp)) {
                val stroke = 1.6.dp.toPx()
                drawCircle(color, size.width * 0.28f, Offset(size.width * 0.42f, size.height * 0.42f), style = Stroke(stroke))
                drawLine(color, Offset(size.width * 0.63f, size.height * 0.63f),
                    Offset(size.width * 0.86f, size.height * 0.86f), stroke, StrokeCap.Round)
            }
        },
    )
}

data class AppMenuGroup(val title: String, val items: List<Pair<String, String>>)

@Composable
fun AppSectionNavigation(
    title: String,
    groups: List<AppMenuGroup>,
    selectedKey: String,
    onSelect: (String) -> Unit,
) {
    var menuOpen by rememberSaveable { mutableStateOf(false) }
    val group = groups.first { section -> section.items.any { it.first == selectedKey } }
    val selectedLabel = group.items.first { it.first == selectedKey }.second
    Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("$title › ${group.title}", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(selectedLabel, style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.Bold, modifier = Modifier.semantics { heading() })
            }
            TextButton(onClick = { menuOpen = true }) { Text("전체 메뉴 ▾") }
        }
        if (group.items.size > 1) {
            AppTabs(group.items, selectedKey, onSelect)
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
    if (menuOpen) {
        AppBottomSheet(title = "$title 메뉴", onDismiss = { menuOpen = false }) {
                Column(
                    modifier = Modifier.heightIn(max = 440.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(AppSpacing.md),
                ) {
                    groups.forEach { section ->
                        Column(
                            modifier = Modifier.selectableGroup(),
                            verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
                        ) {
                            Text(section.title,
                                modifier = Modifier.padding(horizontal = AppSpacing.sm).semantics { heading() },
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                            section.items.forEach { (key, label) ->
                                val selected = key == selectedKey
                                Row(
                                    modifier = Modifier.fillMaxWidth().clip(MaterialTheme.shapes.small)
                                        .background(if (selected) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surface)
                                        .selectable(selected = selected, role = Role.RadioButton, onClick = {
                                            menuOpen = false
                                            onSelect(key)
                                        })
                                        .sizeIn(minHeight = 52.dp)
                                        .padding(horizontal = AppSpacing.sm, vertical = 14.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Text(label, modifier = Modifier.weight(1f),
                                        style = MaterialTheme.typography.bodyLarge,
                                        color = if (selected) MaterialTheme.colorScheme.onPrimaryContainer else MaterialTheme.colorScheme.onSurface,
                                        fontWeight = FontWeight.Medium)
                                }
                            }
                        }
                    }
                }
        }
    }
}

@Composable
fun AppTabs(tabs: List<Pair<String, String>>, selectedKey: String, onSelect: (String) -> Unit) {
    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).selectableGroup()) {
        tabs.forEach { (key, label) ->
            val selected = selectedKey == key
            Column(
                modifier = Modifier.width(IntrinsicSize.Max)
                    .selectable(selected = selected, role = Role.Tab, onClick = { onSelect(key) })
                    .heightIn(min = 48.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(
                    label,
                    modifier = Modifier.padding(horizontal = AppSpacing.sm, vertical = AppSpacing.compact),
                    style = MaterialTheme.typography.labelLarge,
                    fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal,
                    color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Box(Modifier.fillMaxWidth().height(2.dp).background(
                    if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant,
                ))
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppBottomSheet(
    title: String,
    onDismiss: () -> Unit,
    confirmDismiss: () -> Boolean = { true },
    bottomBar: (@Composable () -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit,
) {
    val canDismiss by rememberUpdatedState(confirmDismiss)
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(
            skipPartiallyExpanded = true,
            confirmValueChange = { value -> value != SheetValue.Hidden || canDismiss() },
        ),
        shape = MaterialTheme.shapes.extraLarge,
        containerColor = MaterialTheme.colorScheme.surface,
        tonalElevation = 0.dp,
    ) {
        Column(Modifier.fillMaxWidth().imePadding().padding(horizontal = AppSpacing.screen),
            verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                AppSectionHeader(title, modifier = Modifier.weight(1f))
                TextButton(onClick = onDismiss) { Text("닫기") }
            }
            content()
            bottomBar?.invoke()
        }
    }
}

@Composable
fun AppSelectableChip(
    label: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    Box(
        modifier = modifier
            .border(
                width = 1.dp,
                color = if (selected && enabled) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant,
                shape = MaterialTheme.shapes.small,
            )
            .background(
                color = if (selected) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant,
                shape = MaterialTheme.shapes.small,
            )
            .clip(MaterialTheme.shapes.small)
            .selectable(
                selected = selected,
                role = Role.Tab,
                enabled = enabled,
                onClick = onClick,
            )
            .sizeIn(minHeight = 48.dp)
            .padding(horizontal = 16.dp, vertical = 10.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelLarge,
            color = when {
                !enabled -> MaterialTheme.colorScheme.onSurface.copy(alpha = 0.38f)
                selected -> MaterialTheme.colorScheme.onPrimaryContainer
                else -> MaterialTheme.colorScheme.onSurfaceVariant
            },
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
        )
    }
}

@Composable
fun <T> AppSegmentedControl(
    options: List<T>,
    selected: T,
    label: (T) -> String,
    onSelect: (T) -> Unit,
    enabled: Boolean = true,
) {
    Column(Modifier.fillMaxWidth().selectableGroup(), verticalArrangement = Arrangement.spacedBy(AppSpacing.xxs)) {
        val largeText = LocalDensity.current.fontScale > 1.3f
        options.chunked(if (largeText) 1 else options.size.coerceAtLeast(1)).forEach { row ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(AppSpacing.xxs)) {
                row.forEach { option ->
                    AppSelectableChip(label(option), option == selected, { onSelect(option) }, Modifier.weight(1f), enabled)
                }
            }
        }
    }
}

enum class AppStatusTone { Neutral, Success, Warning, Error }

@Composable
private fun AppStatusTone.foreground() = when (this) {
    AppStatusTone.Neutral -> MaterialTheme.colorScheme.onSurfaceVariant
    AppStatusTone.Success -> LocalAppSemanticColors.current.success
    AppStatusTone.Warning -> LocalAppSemanticColors.current.warning
    AppStatusTone.Error -> MaterialTheme.colorScheme.error
}

@Composable
fun AppStatusBadge(label: String, tone: AppStatusTone = AppStatusTone.Neutral) {
    val foreground = tone.foreground()
    Surface(shape = MaterialTheme.shapes.small, color = foreground.copy(alpha = 0.10f), contentColor = foreground) {
        Text(label, Modifier.padding(horizontal = AppSpacing.xs, vertical = AppSpacing.xxs), style = MaterialTheme.typography.labelMedium)
    }
}

@Composable
fun AppStatusText(
    message: String,
    modifier: Modifier = Modifier,
    tone: AppStatusTone = if (message.contains("실패")) AppStatusTone.Error else AppStatusTone.Neutral,
) {
    Text(
        text = message,
        modifier = modifier.fillMaxWidth().semantics { liveRegion = LiveRegionMode.Polite },
        style = MaterialTheme.typography.bodyMedium,
        color = tone.foreground(),
    )
}

@Composable
fun AppEmptyCard(message: String, modifier: Modifier = Modifier) {
    Box(modifier = modifier.fillMaxWidth().padding(vertical = AppSpacing.lg), contentAlignment = Alignment.Center) {
        Text(
            text = message,
            modifier = Modifier.fillMaxWidth(),
            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
fun AppNavigationRow(
    title: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    subtitle: String? = null,
    @DrawableRes iconRes: Int? = null,
    featureKey: String = "",
    enabled: Boolean = true,
) {
    AppListItem(
        title = title,
        modifier = modifier,
        onClick = onClick,
        enabled = enabled,
        supportingContent = if (!subtitle.isNullOrBlank()) { { AppSupportText(subtitle) } } else null,
        leadingContent = if (iconRes != null) { { AppFeatureIcon(featureKey, iconRes, Modifier.size(36.dp)) } } else null,
        trailingContent = { AppChevron() },
    )
}

@Composable
fun AppListItem(
    title: String,
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null,
    enabled: Boolean = true,
    supportingContent: (@Composable ColumnScope.() -> Unit)? = null,
    leadingContent: (@Composable () -> Unit)? = null,
    trailingContent: (@Composable () -> Unit)? = null,
) {
    Row(
        modifier = modifier.fillMaxWidth().clip(MaterialTheme.shapes.medium)
            .then(if (onClick != null) Modifier.clickable(enabled = enabled, role = Role.Button, onClick = onClick) else Modifier)
            .heightIn(min = 48.dp)
            .padding(vertical = AppSpacing.xs, horizontal = AppSpacing.xs),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(AppSpacing.sm),
    ) {
        leadingContent?.invoke()
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(AppSpacing.xxs)) {
            Text(title, style = MaterialTheme.typography.titleMedium,
                color = if (enabled) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurfaceVariant)
            supportingContent?.invoke(this)
        }
        trailingContent?.invoke()
    }
}

@Composable
fun AppChevron(modifier: Modifier = Modifier) {
    val color = MaterialTheme.colorScheme.onSurfaceVariant
    Canvas(modifier.size(18.dp)) {
        drawLine(color, Offset(size.width * 0.35f, size.height * 0.2f), Offset(size.width * 0.65f, size.height * 0.5f), 1.5.dp.toPx(), StrokeCap.Round)
        drawLine(color, Offset(size.width * 0.65f, size.height * 0.5f), Offset(size.width * 0.35f, size.height * 0.8f), 1.5.dp.toPx(), StrokeCap.Round)
    }
}

@Composable
fun AppSupportText(
    text: String,
    modifier: Modifier = Modifier,
) {
    Text(
        text = text,
        modifier = modifier.fillMaxWidth(),
        style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant,
    )
}

@Composable
fun AppLoadingCard(
    message: String,
    modifier: Modifier = Modifier,
) {
    AppSectionCard(modifier = modifier) {
        Row(
            modifier = Modifier.fillMaxWidth().semantics { liveRegion = LiveRegionMode.Polite },
            horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            CircularProgressIndicator(
                modifier = Modifier.sizeIn(maxWidth = 20.dp, maxHeight = 20.dp),
                strokeWidth = 2.dp,
            )
            Text(
                text = message,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
fun AppErrorState(message: String, modifier: Modifier = Modifier) {
    AppStatusText(message, modifier = modifier, tone = AppStatusTone.Error)
}

@Composable
fun AppChart(
    description: String,
    height: Dp,
    modifier: Modifier = Modifier,
    onDraw: DrawScope.() -> Unit,
) {
    val scaledHeight = height * LocalDensity.current.fontScale.coerceAtLeast(1f)
    Canvas(
        modifier.height(scaledHeight).semantics { contentDescription = description },
        onDraw = onDraw,
    )
}

@Composable
fun AppSectionHeader(
    title: String,
    subtitle: String? = null,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
    ) {
        Text(
            text = title,
            modifier = Modifier.semantics { heading() },
            style = MaterialTheme.typography.titleLarge,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.onBackground,
        )
        subtitle?.let {
            Text(
                text = it,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
fun AppNoticeDialog(
    message: String,
    onDismiss: () -> Unit,
    title: String = "처리 완료",
) {
    AppDialog(
        title = title,
        onDismiss = onDismiss,
        confirmButton = {
            TextButton(onClick = onDismiss) { Text("확인") }
        },
        text = { Text(message, color = MaterialTheme.colorScheme.onSurface) },
    )
}

/** 작업 결과는 화면을 가리지 않는 공통 Snackbar로 전달한다. */
@Composable
fun AppActionNotice(
    message: String?,
    onDismiss: () -> Unit,
) {
    val snackbar = LocalAppSnackbar.current
    val dismiss by rememberUpdatedState(onDismiss)
    LaunchedEffect(message) {
        if (!message.isNullOrBlank()) {
            snackbar.currentSnackbarData?.dismiss()
            snackbar.showSnackbar(message = message, withDismissAction = true)
            dismiss()
        }
    }
}

/** 단순 확인/취소 다이얼로그의 버튼 배치와 스타일을 공통화한다. */
@Composable
fun AppConfirmDialog(
    title: String,
    confirmText: String,
    onConfirm: () -> Unit,
    onDismiss: () -> Unit,
    message: String? = null,
    destructive: Boolean = false,
    content: (@Composable ColumnScope.() -> Unit)? = null,
) {
    AppDialog(
        title = title,
        onDismiss = onDismiss,
        confirmButton = {
            TextButton(
                onClick = onConfirm,
                colors = ButtonDefaults.textButtonColors(
                    contentColor = if (destructive) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary,
                ),
            ) { Text(confirmText) }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("취소") }
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                message?.let { Text(it, color = MaterialTheme.colorScheme.onSurface) }
                content?.invoke(this)
            }
        },
    )
}

@Composable
fun AppDialog(
    title: String,
    onDismiss: () -> Unit,
    confirmButton: @Composable () -> Unit,
    dismissButton: (@Composable () -> Unit)? = null,
    text: (@Composable () -> Unit)? = null,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        confirmButton = confirmButton,
        dismissButton = dismissButton,
        title = { Text(title, style = MaterialTheme.typography.titleLarge) },
        text = text,
        shape = MaterialTheme.shapes.extraLarge,
        containerColor = MaterialTheme.colorScheme.surface,
        tonalElevation = 0.dp,
    )
}

@Composable
fun AppButtonRow(
    primaryText: String,
    onPrimaryClick: () -> Unit,
    secondaryText: String? = null,
    onSecondaryClick: (() -> Unit)? = null,
    modifier: Modifier = Modifier,
    primaryEnabled: Boolean = true,
    secondaryEnabled: Boolean = true,
) {
    Row(
        modifier = modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
    ) {
        if (secondaryText != null && onSecondaryClick != null) {
            AppSecondaryButton(
                text = secondaryText,
                onClick = onSecondaryClick,
                modifier = Modifier.weight(1f),
                enabled = secondaryEnabled,
            )
        }
        AppPrimaryButton(
            text = primaryText,
            onClick = onPrimaryClick,
            modifier = Modifier.weight(1f),
            enabled = primaryEnabled,
        )
    }
}
