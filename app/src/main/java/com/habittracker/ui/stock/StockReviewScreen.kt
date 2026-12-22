package com.habittracker.ui.stock

import android.Manifest
import android.app.NotificationManager
import android.content.Intent
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.compose.LifecycleResumeEffect
import com.habittracker.data.local.entity.StockExitRuleEntity
import com.habittracker.data.stock.*
import com.habittracker.ui.components.*
import kotlinx.coroutines.delay
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

@Composable
internal fun StockReviewScreen(viewModel: StockViewModel, broker: StockBroker) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val listing by viewModel.reviewRules.collectAsStateWithLifecycle(initialValue = StockReviewList())
    val rules = remember(listing, broker) { listing.rules?.filter { it.reviewBroker == broker } }
    val readings by viewModel.reviewReadings.collectAsStateWithLifecycle()
    val saving by viewModel.reviewSaving.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val manager = remember(context) { context.getSystemService(NotificationManager::class.java) }
    fun canNotify() = manager.areNotificationsEnabled() &&
        manager.getNotificationChannel(StockAutomationService.alertChannelId)?.importance != NotificationManager.IMPORTANCE_NONE
    var allowed by remember { mutableStateOf(canNotify()) }
    var permissionRequested by rememberSaveable { mutableStateOf(false) }
    LifecycleResumeEffect(Unit) {
        allowed = canNotify()
        onPauseOrDispose { }
    }
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { allowed = canNotify() }
    var editId by rememberSaveable { mutableStateOf<Long?>(null) }
    var revision by rememberSaveable { mutableStateOf<LocalDateTime?>(null) }
    var original by rememberSaveable { mutableStateOf<StockReviewDraft?>(null) }
    var draft by rememberSaveable { mutableStateOf<StockReviewDraft?>(null) }
    var importing by rememberSaveable { mutableStateOf(false) }
    var reload by remember { mutableIntStateOf(0) }
    var accountLabel by remember(broker) { mutableStateOf<String?>(null) }
    var referenceIssue by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(broker) {
        try { accountLabel = viewModel.reviewAccountLabel(broker) }
        catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
        catch (error: Exception) {
            android.util.Log.w("StockReview", "투자 계좌 표시 실패 broker=$broker", error)
            referenceIssue = "연결 계좌를 불러오지 못했습니다. 계좌 별칭을 입력해 주세요."
        }
    }
    val guard = LocalAppNavigationGuard.current
    SideEffect { if (!importing) guard.hasUnsavedChanges = draft != original }
    DisposableEffect(guard) { onDispose { guard.hasUnsavedChanges = false } }
    fun close() { original = null; draft = null; editId = null; revision = null }
    fun afterSave() {
        close()
        importing = false
        if (!canNotify() && Build.VERSION.SDK_INT >= 33 && !permissionRequested &&
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            permissionRequested = true
            permission.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }
    fun edit(rule: StockExitRuleEntity) {
        val initial = rule.reviewDraft()
        editId = rule.id
        revision = rule.updatedAt
        original = initial
        draft = initial
    }
    BackHandler(enabled = draft != null) { if (!saving) guard.navigate { close() } }
    StockStatusDialog(state, viewModel::clearStatusMessage)
    val pending = remember(rules) { rules.orEmpty().filter { it.reviewStatus(reviewNow()) == "대기" }.map { it.id to it.updatedAt } }
    LaunchedEffect(allowed, pending) {
        if (allowed && pending.isNotEmpty()) StockReviewAlertService.start(context)
    }
    val quoteKeys = remember(rules) { rules?.map { it.quoteKey() }?.toSet() }
    var refreshing by remember { mutableStateOf(false) }
    LaunchedEffect(quoteKeys, reload, state.isConfigSaved) {
        if (!rules.isNullOrEmpty()) {
            refreshing = true
            try {
                viewModel.refreshReviewQuotes(rules)
            } finally {
                refreshing = false
            }
        }
    }
    val editing = draft
    if (editing != null || importing) {
        var namuhProducts by remember { mutableStateOf(emptyList<StockProductOption>()) }
        var loadingNamuh by remember { mutableStateOf(broker == StockBroker.NAMUH) }
        LaunchedEffect(state.isConfigSaved, broker) {
            if (state.isConfigSaved && broker == StockBroker.KIS) viewModel.loadReferenceStocks()
            if (broker == StockBroker.NAMUH) {
                try { namuhProducts = viewModel.namuhReviewProducts() }
                catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
                catch (error: Exception) {
                    android.util.Log.w("StockReview", "나무 보유 종목 조회 실패 (${error.javaClass.simpleName})")
                    referenceIssue = "보유 종목 조회에 실패했습니다. 종목코드와 이름을 입력해 주세요."
                } finally { loadingNamuh = false }
            }
        }
        if (editing == null) {
            StockTextRegistration(
                viewModel, state, broker, automatic = false, accountLabel = accountLabel,
                existing = rules.orEmpty(),
                namuhProducts = namuhProducts, loadingNamuh = loadingNamuh, referenceIssue = referenceIssue,
                onClose = { importing = false }, onSaved = { afterSave() },
            )
            return
        }
        AppScreen(bottomBar = {
            Row(horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                AppSecondaryButton("취소", { guard.navigate { close() } }, Modifier.weight(1f), enabled = !saving)
                AppSaveButton(onClick = { viewModel.saveReview(editId, editing, revision) { afterSave() } },
                    modifier = Modifier.weight(1f), enabled = editing.valid && !saving,
                    text = if (saving) "저장 중" else "수정 후 활성화")
            }
        }) {
            item { StockHeroCard("알림 수정", broker.label) }
            referenceIssue?.let { item { AppStatusText(it) } }
            item {
                if (saving) AppLoadingCard("알림을 저장하고 있습니다.")
                else ReviewFields(editing, if (broker == StockBroker.KIS) state.allProductOptions() else namuhProducts, { draft = it })
            }
        }
        return
    }
    var now by remember { mutableStateOf(reviewNow()) }
    LaunchedEffect(rules) {
        while (!rules.isNullOrEmpty()) {
            now = reviewNow()
            delay((60_000L - now.second * 1000L - now.nano / 1_000_000L).coerceAtLeast(1L))
        }
    }
    AppScreen {
        item { StockPageHeader(broker, "가격 알림", "정규장에 1분마다 확인해 알림만 보냅니다.") }
        item { AppPrimaryButton("알림 조건 텍스트 등록", { importing = true }, Modifier.fillMaxWidth()) }
        if (!allowed) item {
            AppSecondaryButton("알림 권한 설정", {
                if (Build.VERSION.SDK_INT >= 33 && !permissionRequested && !manager.areNotificationsEnabled() &&
                    context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
                    permissionRequested = true
                    permission.launch(Manifest.permission.POST_NOTIFICATIONS)
                } else context.startActivity(Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName))
            }, Modifier.fillMaxWidth())
        }
        when {
            listing.issue != null -> item { AppStatusText(listing.issue.orEmpty()) }
            rules == null -> item { AppSupportText("등록된 알림을 불러오는 중입니다.") }
            rules.isEmpty() -> item { AppEmptyCard("등록된 가격 알림이 없습니다.") }
            else -> {
                item {
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            StockSectionTitle("등록 알림 ${rules.size}건")
                            AppSupportText("대기 ${rules.count { it.reviewStatus(now) == "대기" }}건")
                        }
                        StockRefreshIconButton(refreshing, !refreshing, { reload++ }, "알림 시세 갱신")
                    }
                }
                items(rules, key = { it.id }) { rule ->
                    ReviewRow(rule, readings[rule.quoteKey()], maxOf(now, reviewNow()), { edit(rule) }, { viewModel.disableReview(rule.id) })
                }
            }
        }
    }
}

private fun StockPriceInstruction.summary(): String = with(condition) {
    val trade = if (side != null && quantity != null) " · ${side.label} ${quantity}주" else ""
    "$name ($code) · ${price.toWon()} ${direction.label}$trade"
}

@Composable
internal fun StockTextRegistration(
    viewModel: StockViewModel,
    state: StockUiState,
    broker: StockBroker,
    automatic: Boolean,
    accountLabel: String?,
    existing: List<StockExitRuleEntity>,
    accountKey: String? = null,
    monitoringReady: Boolean = true,
    namuhProducts: List<StockProductOption> = emptyList(),
    loadingNamuh: Boolean = false,
    referenceIssue: String? = null,
    onClose: () -> Unit,
    onSaved: () -> Unit,
) {
    val clipboard = LocalClipboardManager.current
    val guard = LocalAppNavigationGuard.current
    val saving by viewModel.reviewSaving.collectAsStateWithLifecycle()
    var text by rememberSaveable { mutableStateOf("") }
    var pastedEmpty by remember { mutableStateOf(false) }
    var editedAccount by rememberSaveable { mutableStateOf<String?>(null) }
    val account = editedAccount ?: accountLabel.orEmpty()
    var todayOnly by rememberSaveable { mutableStateOf(true) }
    SideEffect { guard.hasUnsavedChanges = text.isNotBlank() || editedAccount != null || !todayOnly }
    DisposableEffect(guard) { onDispose { guard.hasUnsavedChanges = false } }
    BackHandler { if (!saving) guard.navigate(onClose) }

    val kis = broker == StockBroker.KIS
    val loading = if (kis || automatic) state.isLoadingOwnedStocks || state.isLoadingMarketCapStocks else loadingNamuh
    val holdings = remember(state.ownedStocks, namuhProducts, kis) { if (kis || automatic) state.ownedProductOptions() else namuhProducts }
    val market = remember(state.marketCapStocks, kis) { if (kis || automatic) state.buyProductOptions() else emptyList() }
    var preview by remember(text, holdings, market, loading, existing, account) { mutableStateOf<List<StockPriceRow>?>(null) }
    LaunchedEffect(text, holdings, market, loading, existing, account) {
        if (!loading && text.isNotBlank()) {
            preview = viewModel.previewStockPrices(text, automatic, broker, holdings, market, existing, account)
        }
    }
    val rows = preview.orEmpty()
    val instructions = remember(rows) { rows.mapNotNull { it.instruction } }
    val valid = instructions.isNotEmpty() && instructions.size == rows.size && account.isNotBlank() && (!automatic || accountKey != null)
    val label = if (automatic) "자동 매매 규칙" else "가격 알림"
    val expiry = if (todayOnly) "오늘 장 마감까지" else "직접 해제할 때까지"
    var confirming by remember(rows, account, accountKey, todayOnly) { mutableStateOf(false) }
    if (confirming && valid && !saving) {
        AppConfirmDialog(
            title = "$label ${instructions.size}건 등록",
            confirmText = when {
                automatic && rows.any { !it.verified } -> "코드 확인 후 실전 등록"
                automatic -> "실전 규칙 등록"
                else -> "알림 등록"
            },
            onDismiss = { confirming = false },
            onConfirm = {
                confirming = false
                viewModel.saveStockPrices(instructions, broker, automatic, account, accountKey, todayOnly, onSaved)
            },
        ) {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(AppSpacing.sm)) {
                Text("${broker.label} · $account")
                Text(if (automatic) {
                    "모니터링과 자동 주문이 켜져 있으면 조건 충족 시 추가 확인 없이 이 계좌로 실전 주문합니다. 각 규칙은 독립적으로 현재가 지정가 주문을 냅니다."
                } else "$expiry 알림만 보냅니다. 주문은 실행하지 않습니다.")
                rows.forEach { row ->
                    Text(requireNotNull(row.instruction).summary())
                    if (!row.verified) AppStatusText("종목명 미확인 · 입력한 코드가 맞는지 확인해 주세요.")
                }
            }
        }
    }
    AppScreen(bottomBar = {
        Row(horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
            AppSecondaryButton("취소", { guard.navigate(onClose) }, Modifier.weight(1f), enabled = !saving)
            AppSaveButton(
                onClick = { confirming = true }, modifier = Modifier.weight(1f), enabled = valid && !saving,
                text = if (saving) "저장 중" else "등록 전 확인 (${instructions.size}건)",
            )
        }
    }) {
        item { StockPageHeader(broker, "$label 등록", "한 줄에 한 조건씩 붙여넣으세요.") }
        referenceIssue?.let { item { AppStatusText(it) } }
        if (saving) {
            item { AppLoadingCard("$label 저장 중입니다.") }
            return@AppScreen
        }
        item {
            Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                AppTextField(text, { text = it; pastedEmpty = false }, if (automatic) "매매 조건" else "가격 조건", minLines = 4,
                    isError = pastedEmpty || rows.any { it.issue != null },
                    supportingText = when {
                        pastedEmpty -> "복사한 텍스트가 없습니다."
                        text.isNotBlank() -> rows.firstOrNull { it.issue != null }?.let { "${it.line}행 · ${it.issue}" }
                        automatic -> "삼성전자(005930) 150000 이하 매수 3주\nKODEX 200 80000 이상 매도 5주"
                        else -> "삼성전자(005930) 160000 이하\nKODEX 200(069500) 79000 이상"
                    })
                if (text.isBlank()) AppSecondaryButton("클립보드에서 붙여넣기", {
                    text = clipboard.getText()?.text.orEmpty()
                    pastedEmpty = text.isBlank()
                }, Modifier.fillMaxWidth())
                if (automatic && text.isBlank()) AppSupportText("매도는 보유 종목만 가능합니다. 목록에 없는 매수 종목은 종목명(코드)으로 입력해 주세요.")
            }
        }
        if (automatic) item {
            Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                Text("실전 계좌 ${account.ifBlank { if (referenceIssue == null) "확인 중" else "확인 실패" }}",
                    style = MaterialTheme.typography.titleMedium)
                AppSupportText("가격은 발동 기준입니다. 발동 시 현재가 지정가로 입력한 수량만큼 주문합니다. 가능 수량이 부족하면 주문하지 않습니다.")
                AppStatusText(when {
                    state.safetyConfig.globalOrderBlocked -> "전체 주문 차단 중"
                    !monitoringReady -> "${broker.label} 계좌 연결 필요"
                    !state.safetyConfig.monitoringEnabled -> "모니터링 중지됨"
                    !state.safetyConfig.automaticOrderEnabled -> "자동 주문 실행 꺼짐"
                    else -> "모니터링 및 실전 자동 주문 켜짐"
                })
            }
        } else {
            item { AppTextField(account, { editedAccount = it }, "투자 계좌 별칭", singleLine = true) }
            item {
                ReviewOptions("유효기간", listOf(true, false), todayOnly, { if (it) "오늘 장 마감까지" else "직접 해제할 때까지" }) {
                    todayOnly = it
                }
            }
        }
        if (loading) item { AppLoadingCard("종목 목록을 불러오고 있습니다.") }
        if (rows.isNotEmpty()) {
            item { AppSectionHeader("등록 미리보기", "인식 ${instructions.size}건 · 수정 필요 ${rows.size - instructions.size}건") }
            items(rows, key = { it.line }) { row ->
                Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                    if (row.instruction == null) AppStatusText("${row.line}행 · ${row.issue}")
                    else {
                        val instruction = row.instruction
                        val condition = instruction.condition
                        StockConditionHeading(instruction.name, condition.code, "${row.line}행", row.verified)
                        val order = condition.side?.let { " · ${it.label} ${condition.quantity}주" }.orEmpty()
                        Text("${condition.price.toWon()} ${condition.direction.label}$order", style = MaterialTheme.typography.titleLarge)
                        if (!row.verified) AppStatusText("목록에 없는 종목입니다. 입력한 코드와 이름을 직접 확인해 주세요.")
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                }
            }
        }
    }
}

@Composable
private fun ReviewFields(d: StockReviewDraft, products: List<StockProductOption>, change: (StockReviewDraft) -> Unit) {
    var showMemo by rememberSaveable { mutableStateOf(d.memo.isNotEmpty()) }
    Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.sm)) {
        AppTextField(d.account, { change(d.copy(account = it)) }, "투자 계좌 별칭", singleLine = true)
        if (products.isNotEmpty()) StockProductDropdown("종목 선택", d.code, products) {
            change(d.copy(code = it.code, name = it.name))
        }
        AppTextField(d.code, { change(d.copy(code = it.trim().uppercase(), name = "")) }, "종목코드", singleLine = true,
            isError = d.code.isNotEmpty() && !d.validCode, supportingText = if (d.code.isNotEmpty() && !d.validCode) "영문·숫자 6~7자리를 입력해 주세요." else null)
        AppTextField(d.name, { change(d.copy(name = it)) }, "종목명", singleLine = true)
        if (!d.priceOnly) {
            ReviewOptions("매매 구분", KisOrderSide.values().toList(), d.side, { it.label }) { change(d.copy(side = it)) }
            AppTextField(d.quantity, { change(d.copy(quantity = it)) }, "매매 예정 수량 (주)", singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                isError = d.quantity.isNotEmpty() && !d.validQuantity, supportingText = if (d.quantity.isNotEmpty() && !d.validQuantity) "1주 이상의 정수를 입력해 주세요." else null)
            ReviewOptions("알림 기준", StockReviewBasis.values().toList(), d.basis, { it.label }) { change(d.copy(basis = it, target = if (d.basis == it) d.target else "")) }
        }
        val stock = d.basis == StockReviewBasis.PRODUCT
        AppTextField(d.target, { change(d.copy(target = it)) }, if (stock) "목표 가격 (원)" else "목표 지수 (p)", singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = if (stock) KeyboardType.Number else KeyboardType.Decimal),
            isError = d.target.isNotEmpty() && !d.validTarget, supportingText = if (d.target.isNotEmpty() && !d.validTarget) {
                if (stock) "1원 이상의 정수를 입력해 주세요." else "0보다 큰 지수를 입력해 주세요."
            } else null)
        ReviewOptions("도달 조건", ReviewDirection.values().toList(), d.direction, { it.label }) { change(d.copy(direction = it)) }
        ReviewOptions("유효기간", listOf(true, false), d.todayOnly, { if (it) "오늘 장 마감까지" else "직접 해제할 때까지" }) { change(d.copy(todayOnly = it)) }
        if (showMemo) AppTextField(d.memo, { change(d.copy(memo = it)) }, "메모 (선택)")
        else AppSecondaryButton("메모 추가 (선택)", { showMemo = true })
    }
}

@Composable
internal fun <T> ReviewOptions(label: String, values: List<T>, selected: T?, name: (T) -> String, select: (T) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
        Text(label)
        values.chunked(2).forEach { pair ->
            Row(horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                pair.forEach { value -> AppSelectableChip(name(value), selected == value, { select(value) }, Modifier.weight(1f)) }
            }
        }
    }
}

@Composable
private fun ReviewRow(rule: StockExitRuleEntity, reading: ReviewReading?, now: LocalDateTime, edit: () -> Unit, disable: () -> Unit) {
    val basis = requireNotNull(rule.reviewBasis)
    val status = rule.reviewStatus(now)
    val quote = reading?.quote
    Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
        StockConditionHeading(rule.productName, rule.productCode, status, status == "대기")
        val target = if (basis == StockReviewBasis.PRODUCT && rule.triggerPrice != null) rule.triggerPrice.toWon()
            else "${basis.label} ${basis.format(rule.reviewTarget())}"
        Text("$target ${ReviewDirection.valueOf(rule.ruleType).label}", style = MaterialTheme.typography.titleLarge)
        val metadata = listOfNotNull(rule.reviewAccount, rule.reviewTradeLabel).joinToString(" · ")
        if (metadata.isNotBlank()) AppSupportText(metadata)
        val problem = reading?.error ?: if (quote != null && !quote.isFresh(now)) "시세 지연" else null
        if (problem != null) AppStatusText(problem)
        if (quote == null) AppSupportText("현재값 · 남은 차이 확인 전")
        else {
            val asOf = quote.asOf.format(DateTimeFormatter.ofPattern("MM.dd HH:mm:ss"))
            AppSupportText("${if (problem == null) "현재" else "마지막 확인"} ${basis.format(quote.value)} · 남은 차이 ${basis.format(rule.remaining(quote.value))}")
            AppSupportText("${quote.source} · $asOf")
        }
        rule.reviewMemo?.let { AppSupportText(it) }
        AppSupportText(rule.reviewExpiresAt?.let { "${it.toLocalDate()} 장 마감까지" } ?: "직접 해제할 때까지")
        Row(horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
            AppEditButton(edit, Modifier.weight(1f))
            if (status == "대기") AppSecondaryButton("비활성화", disable, Modifier.weight(1f))
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
}
