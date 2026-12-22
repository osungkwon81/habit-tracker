package com.habittracker.ui.notification

import android.Manifest
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.unit.dp
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.PersonalAlerts
import com.habittracker.data.objects
import com.habittracker.data.billPaid
import com.habittracker.data.recordBillPayment
import com.habittracker.ui.components.*
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.math.BigInteger
import java.time.LocalDate
import java.util.UUID
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.activity.compose.BackHandler

class PersonalAlertsViewModel(private val store: PersonalAlerts, private val saved: SavedStateHandle) : ViewModel() {
    val snapshot = store.snapshot
    val message = kotlinx.coroutines.flow.MutableStateFlow<String?>(null)
    val busy = kotlinx.coroutines.flow.MutableStateFlow(false)
    val isMutating = kotlinx.coroutines.flow.MutableStateFlow(false)
    val loadIssue = kotlinx.coroutines.flow.MutableStateFlow<String?>(null)
    val errors = kotlinx.coroutines.flow.MutableStateFlow<Map<String, String>>(emptyMap())
    val selected = saved.getStateFlow("selected", saved.get<String>("accountId").orEmpty())
    fun select(id: String) { if (!busy.value) { clearDraft(); saved["selected"] = id } }
    fun clearDraft() { listOf("keyword", "accountName", "balance", "expenseName", "expenseAmount", "billId", "billName", "billAmount", "day", "advance").forEach { set(it, "") }; saved["draftBaseline"] = "" }
    private val draftKeys = listOf("keyword", "accountName", "balance", "expenseName", "expenseAmount", "billName", "billAmount", "day", "advance")
    private fun draftValues() = JSONObject().also { json -> draftKeys.forEach { json.put(it, text(it)) } }.toString()
    fun captureDraft() { saved["draftBaseline"] = draftValues() }
    fun hasChanges() = draftValues() != (saved.get<String>("draftBaseline").takeUnless { it.isNullOrEmpty() }
        ?: JSONObject().also { json -> draftKeys.forEach { json.put(it, "") } }.toString())
    fun field(key: String) = saved.getStateFlow(key, "")
    fun text(key: String): String = saved[key] ?: ""
    fun set(key: String, value: String) { saved[key] = value; errors.value = errors.value - key }
    init { refresh() }
    fun refresh() = operation(isRefresh = true) {
        loadIssue.value = null
        val data = store.load()
        if (selected.value.isEmpty()) data.getJSONArray("accounts").objects().firstOrNull()?.let { saved["selected"] = it.getString("id") }
        store.schedule()
        store.chargeDueBills()
    }
    private fun operation(isRefresh: Boolean = false, action: suspend () -> Unit) {
        if (busy.value) return
        isMutating.value = !isRefresh
        busy.value = true
        viewModelScope.launch {
            try { action() }
            catch (cancelled: CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("PersonalAlerts", "phase=user-operation failed", error)
                message.value = error.message ?: "저장 정보를 확인해 주세요."
                if (!isRefresh) errors.value = draftKeys.filter { error.message?.startsWith(label(it)) == true }
                    .associateWith { error.message.orEmpty() }
                if (snapshot.value == null) loadIssue.value = "저장 정보를 불러오지 못했습니다."
            } finally {
                busy.value = false
                isMutating.value = false
            }
        }
    }
    private fun name(key: String) = text(key).trim().also { require(it.isNotEmpty() && it.length <= 100) { "${label(key)}: 1~100자로 입력해 주세요." } }
    private fun amount(key: String) = text(key).toLongOrNull()?.also { require(key == "balance" || it >= 0) { "${label(key)}: 0 이상으로 입력해 주세요." } }
        ?: throw IllegalArgumentException("${label(key)}: 올바른 정수를 입력해 주세요.")
    fun save(kind: String) = operation {
        val word = if (kind == "keyword") name("keyword") else null
        if (word != null) require(word.split(',').any { it.isNotBlank() }) { "${label("keyword")}: 쉼표 외에 검색할 단어를 입력해 주세요." }
        val accountName = if (kind == "account") name("accountName") else null
        val money = when (kind) { "balance" -> amount("balance"); "expense" -> amount("expenseAmount"); "subscription" -> amount("billAmount"); else -> 0L }
        val title = when (kind) { "expense" -> name("expenseName"); "subscription" -> name("billName"); else -> "" }
        val day = if (kind == "subscription") text("day").toIntOrNull()?.takeIf { it in 1..31 }
            ?: throw IllegalArgumentException("${label("day")}: 1~31일로 입력해 주세요.") else 1
        val advance = if (kind == "subscription") text("advance").toIntOrNull()?.takeIf { it in 0..31 }
            ?: throw IllegalArgumentException("${label("advance")}: 0~31일 전으로 입력해 주세요.") else 0
        val id = UUID.randomUUID().toString()
        store.change { data ->
            val accounts = data.getJSONArray("accounts")
            val account = accounts.objects().find { it.getString("id") == selected.value }
            when (kind) {
                "keyword" -> {
                    val words = data.getJSONArray("keywords")
                    require(words.objects().none { it.getString("word").equals(word, true) }) { "이미 등록한 키워드입니다." }
                    words.put(JSONObject().put("id", id).put("word", word))
                }
                "account" -> {
                    require(accounts.objects().none { it.getString("name") == accountName }) { "같은 이름의 계정이 있습니다." }
                    accounts.put(JSONObject().put("id", id).put("name", accountName).put("balance", 0L))
                }
                else -> {
                    requireNotNull(account) { "계정을 먼저 선택해 주세요." }
                    when (kind) {
                        "balance" -> account.put("balance", money).put("revision", account.optLong("revision") + 1)
                        "expense" -> {
                            require(money > 0 && money <= account.getLong("balance")) { "${label("expenseAmount")}: 0보다 크고 입력 잔액 이하여야 합니다." }
                            account.put("balance", account.getLong("balance") - money)
                            data.getJSONArray("expenses").put(JSONObject().put("id", id).put("account", selected.value).put("name", title)
                                .put("amount", money).put("date", LocalDate.now().toString()).put("revision", account.optLong("revision")))
                        }
                        "subscription" -> {
                            require(money > 0) { "${label("billAmount")}: 0보다 커야 합니다." }
                            val editId = text("billId")
                            val bills = data.getJSONArray("subscriptions")
                            val bill = bills.objects().find { it.getString("id") == editId && it.getString("account") == selected.value }
                                ?: JSONObject().put("id", id).put("account", selected.value)
                                    .put("autoChargeFrom", LocalDate.now(java.time.ZoneId.of("Asia/Seoul")).toString()).also { bills.put(it) }
                            bill.put("name", title).put("amount", money).put("day", day).put("advance", advance)
                        }
                    }
                }
            }
        }
        if (kind == "account") saved["selected"] = id
        val fields = when (kind) { "keyword" -> listOf("keyword"); "account" -> listOf("accountName"); "balance" -> listOf("balance");
            "expense" -> listOf("expenseName", "expenseAmount"); else -> listOf("billId", "billName", "billAmount", "day", "advance") }
        fields.forEach { set(it, "") }
        captureDraft()
        store.schedule()
        store.chargeDueBills()
        message.value = "저장했습니다."
    }
    fun editBill(bill: JSONObject) {
        set("billId", bill.getString("id")); set("billName", bill.getString("name")); set("billAmount", bill.getLong("amount").toString())
        set("day", bill.getInt("day").toString()); set("advance", bill.getInt("advance").toString())
        captureDraft()
    }
    fun payBill(id: String) = operation {
        store.change { data ->
            val bill = data.getJSONArray("subscriptions").objects().first { it.getString("id") == id && it.getString("account") == selected.value }
            val today = LocalDate.now(java.time.ZoneId.of("Asia/Seoul"))
            val month = java.time.YearMonth.from(today)
            val date = month.atDay(minOf(bill.getInt("day"), month.lengthOfMonth()))
            recordBillPayment(data, bill, date, today)
        }
        message.value = "결제를 기록했습니다."
    }
    fun delete(collection: String, id: String) = operation {
        store.change { data ->
            val entries = data.getJSONArray(collection).objects()
            val target = entries.find { it.getString("id") == id } ?: error("삭제 대상이 없습니다.")
            if (collection == "expenses") {
                val account = data.getJSONArray("accounts").objects().first { it.getString("id") == target.getString("account") }
                if (account.optLong("revision") == target.optLong("revision")) account.put("balance", Math.addExact(account.getLong("balance"), target.getLong("amount")))
                // 사용 내역을 취소해도 해당 월의 자동 차감이 다시 실행되지 않도록 처리 월은 유지한다.
            }
            data.put(collection, JSONArray(entries.filterNot { it.getString("id") == id }))
            if (collection == "accounts") listOf("expenses", "subscriptions").forEach { key ->
                data.put(key, JSONArray(data.getJSONArray(key).objects().filterNot { it.getString("account") == id }))
            }
        }
        message.value = "삭제했습니다."
        store.schedule()
    }
}

private fun label(key: String) = when (key) {
    "keyword" -> "제목 검색 키워드"; "accountName" -> "계정 이름 또는 이메일"; "balance" -> "현재 잔액(원)";
    "expenseName" -> "사용 내용"; "expenseAmount" -> "사용 금액(원)"; "billName" -> "정기결제 이름";
    "billAmount" -> "월 결제 금액(원)"; "day" -> "매월 결제일(1~31)"; else -> "결제 며칠 전 알림(0~31)"
}

private fun alertMoney(value: Number): String = java.text.NumberFormat.getIntegerInstance(java.util.Locale.KOREA).format(value) + "원"

@Composable
fun PersonalAlertsScreen(
    viewModel: PersonalAlertsViewModel,
    google: Boolean,
    accountDetails: Boolean = false,
    onOpenAccount: ((String) -> Unit)? = null,
    onBack: (() -> Unit)? = null,
) {
    val raw by viewModel.snapshot.collectAsStateWithLifecycle()
    val selected by viewModel.selected.collectAsStateWithLifecycle()
    val message by viewModel.message.collectAsStateWithLifecycle()
    val busy by viewModel.busy.collectAsStateWithLifecycle()
    val isMutating by viewModel.isMutating.collectAsStateWithLifecycle()
    val loadIssue by viewModel.loadIssue.collectAsStateWithLifecycle()
    val errors by viewModel.errors.collectAsStateWithLifecycle()
    val data = remember(raw) { raw?.let(::JSONObject) }
    val account = remember(data, selected, accountDetails) {
        if (accountDetails) data?.getJSONArray("accounts")?.objects()?.find { it.getString("id") == selected }
        else null
    }
    var deleting by remember { mutableStateOf<Pair<String, JSONObject>?>(null) }
    var editor by rememberSaveable { mutableStateOf("") }
    LaunchedEffect(editor) { if (editor.isNotEmpty()) viewModel.message.value = null }
    var paying by remember { mutableStateOf<JSONObject?>(null) }
    LaunchedEffect(message) { if (message == "저장했습니다.") editor = "" }
    AppActionNotice(message) { viewModel.message.value = null }
    val context = LocalContext.current
    var permissionRevision by remember { mutableStateOf(0) }
    val lifecycleOwner = androidx.lifecycle.compose.LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner) {
        val observer = androidx.lifecycle.LifecycleEventObserver { _, event ->
            if (event == androidx.lifecycle.Lifecycle.Event.ON_RESUME) {
                permissionRevision++
                if (google) viewModel.refresh()
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        viewModel.message.value = if (granted) "알림을 허용했습니다." else "알림 권한이 없어 알림을 표시할 수 없습니다."
    }
    val fields = if (google) listOf("accountName", "balance", "expenseName", "expenseAmount", "billName", "billAmount", "day", "advance") else listOf("keyword")
    fields.forEach { key -> viewModel.field(key).collectAsStateWithLifecycle().value }
    val dirty = viewModel.hasChanges()
    val guard = LocalAppNavigationGuard.current
    SideEffect { guard.hasUnsavedChanges = dirty }
    DisposableEffect(Unit) { onDispose { guard.hasUnsavedChanges = false } }
    val closeEditor = { guard.navigate { viewModel.clearDraft(); editor = "" } }
    BackHandler(enabled = editor.isNotEmpty(), onBack = closeEditor)
    val editorTitle = when (editor) {
        "account" -> "계정 등록"
        "balance" -> "잔액 수정"
        "expense" -> "사용 기록"
        else -> "정기결제"
    }
    val detailTopBar: (@Composable () -> Unit)? = if (accountDetails) { {
        AppHeroCard(
            title = if (editor.isEmpty()) "구글 기프트 잔액" else editorTitle,
            onBack = if (editor.isNotEmpty()) closeEditor else onBack?.let { back -> { guard.navigate(back) } },
            trailingAction = if (editor.isEmpty() && account != null) { {
                GiftBalanceMenu(
                    label = "계정 더보기",
                    deleteLabel = "계정 삭제",
                    deleteEnabled = !busy,
                    onDelete = { deleting = "accounts" to account },
                )
            } } else null,
        )
    } } else null
    @Composable fun input(key: String, modifier: Modifier = Modifier) {
        val value by viewModel.field(key).collectAsStateWithLifecycle()
        AppTextField(value = value, onValueChange = { viewModel.set(key, it) }, label = label(key), enabled = !busy, modifier = modifier,
            isError = errors.containsKey(key),
            supportingText = errors[key],
            keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(keyboardType = if (key in listOf("balance", "expenseAmount", "billAmount", "day", "advance")) androidx.compose.ui.text.input.KeyboardType.Number else androidx.compose.ui.text.input.KeyboardType.Text))
    }
    deleting?.let { (collection, target) -> AppConfirmDialog(title = "삭제 확인", message = "${target.optString("name", target.optString("word"))} 삭제${if (collection == "accounts") " 및 연결된 사용·정기결제 내역 삭제" else if (collection == "expenses") {
        val revision = data?.getJSONArray("accounts")?.objects()?.find { it.getString("id") == target.getString("account") }?.optLong("revision")
        if (revision == target.optLong("revision")) " 후 잔액 복원" else "(잔액 보정 전 내역이므로 현재 잔액 유지)"
    } else ""}할까요?${if (collection == "subscriptions") "\n이후 자동 차감은 중단하며 기존 사용 내역은 유지합니다."
        else if (collection == "expenses" && target.has("bill")) "\n해당 결제 월은 다시 자동 차감하지 않습니다." else ""}",
        confirmText = "삭제", onConfirm = { viewModel.delete(collection, target.getString("id")); deleting = null }, onDismiss = { deleting = null }) }
    paying?.let { bill -> AppConfirmDialog(title = "결제 기록", message = "${bill.getString("name")} ${bill.getLong("amount")}원을 사용 내역에 기록하고 잔액에서 차감합니다.",
        confirmText = "결제 완료", onConfirm = { viewModel.payBill(bill.getString("id")); paying = null }, onDismiss = { paying = null }) }
    if (editor.isNotEmpty()) {
        AppScreen(topBar = detailTopBar, bottomBar = {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                AppSecondaryButton(text = "취소", enabled = !busy, modifier = Modifier.weight(1f), onClick = closeEditor)
                AppPrimaryButton(text = if (isMutating) "저장 중" else "저장", enabled = !busy, modifier = Modifier.weight(1f), onClick = { viewModel.save(editor) })
            }
        }) {
            if (!accountDetails) item { AppHeroCard(title = editorTitle) }
            item {
                Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    when (editor) {
                        "account" -> input("accountName")
                        "balance" -> input("balance")
                        "expense" -> { input("expenseName"); input("expenseAmount") }
                        else -> {
                            input("billName"); input("billAmount"); input("day"); input("advance")
                            AppSupportText("매월 반복 · 없는 날짜는 말일 · 0일 전은 당일 알림")
                        }
                    }
                }
            }
        }
        return
    }
    val channelId = PersonalAlerts.channelId(google)
    val channelBlocked = remember(permissionRevision, google, raw) {
        val manager = context.getSystemService(android.app.NotificationManager::class.java)
        (manager.getNotificationChannel(channelId) ?: manager.getNotificationChannel("personal-alerts"))?.importance == android.app.NotificationManager.IMPORTANCE_NONE
    }
    val today = LocalDate.now(java.time.ZoneId.of("Asia/Seoul"))
    val upcoming = remember(data, selected, account, today) {
        if (account != null && data != null) com.habittracker.data.upcomingBills(data, selected, today)
        else emptyList()
    }
    val subscriptions = remember(data, selected, account) {
        if (account != null && data != null) data.getJSONArray("subscriptions").objects().filter { it.getString("account") == selected }
        else emptyList()
    }
    val expenses = remember(data, selected, account) {
        if (account != null && data != null) data.getJSONArray("expenses").objects().filter { it.getString("account") == selected }.asReversed()
        else emptyList()
    }
    val showPermissionNotice = !androidx.core.app.NotificationManagerCompat.from(context).areNotificationsEnabled() || channelBlocked
    @Composable fun permissionNotice() {
        Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
            AppSupportText(if (channelBlocked) "이 기능의 알림이 차단되어 있습니다." else "알림을 허용해 주세요.")
            AppSecondaryButton(text = "알림 권한 설정", onClick = {
                if (Build.VERSION.SDK_INT >= 33 && androidx.core.content.ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) permission.launch(Manifest.permission.POST_NOTIFICATIONS)
                else context.startActivity(android.content.Intent(if (channelBlocked) android.provider.Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS else android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                    .putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, context.packageName)
                    .putExtra(android.provider.Settings.EXTRA_CHANNEL_ID, channelId))
            })
        }
    }
    AppScreen(topBar = detailTopBar) {
        if (!accountDetails) item { AppHeroCard(title = if (google) "구글 잔액 관리" else "뽐뿌 알림") }
        if (showPermissionNotice && account == null) item { permissionNotice() }
        if (data == null) item {
            if (loadIssue == null) AppLoadingCard("불러오는 중") else AppEmptyCard(loadIssue!!)
            if (loadIssue != null) AppSecondaryButton(text = "다시 불러오기", onClick = { viewModel.refresh() })
        }
        else if (!google) {
            item {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    input("keyword", Modifier.weight(1f))
                    AppPrimaryButton(text = "등록", enabled = !busy, onClick = { viewModel.save("keyword") })
                }
            }
            item { AppSupportText("쉼표로 구분한 단어를 순서 없이 모두 포함 · 예: 감귤, 고당도, 5KG")
                AppSupportText("제목 검색 · 영문 대소문자 구분 없음 · 약 15분 간격 · 절전 시 지연 가능")
                AppSupportText(data.optString("ppomppuError").ifEmpty { "최근 확인: ${data.optString("ppomppuCheckedAt", "아직 확인 전")}" }) }
            if (data.getJSONArray("keywords").length() == 0) item { AppEmptyCard("알림 받을 키워드를 등록해 주세요.") }
            else item { AppTableRow(listOf("등록 키워드"), header = true, trailingContent = { Text("관리") }) }
            data.getJSONArray("keywords").objects().forEach { keyword -> item(key = keyword.getString("id")) {
                AppTableRow(listOf(keyword.getString("word")), trailingContent = {
                    TextButton(enabled = !busy, onClick = { deleting = "keywords" to keyword }) { Text("삭제") }
                })
            } }
        } else if (!accountDetails) {
            if (data.getJSONArray("accounts").length() == 0) item { AppEmptyCard("관리할 구글 계정을 등록해 주세요.") }
            item {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Text("계정", style = MaterialTheme.typography.titleMedium)
                    AppSecondaryButton(text = "계정 추가", enabled = !isMutating, compact = true, onClick = { editor = "account" })
                }
            }
            if (data.getJSONArray("accounts").length() > 0) item { AppTableRow(listOf("계정", "잔액"), header = true, trailingContent = { Text("내역") }) }
            data.getJSONArray("accounts").objects().forEach { account -> item(key = account.getString("id")) {
                AppTableRow(listOf(account.getString("name"), alertMoney(account.getLong("balance"))),
                    modifier = Modifier.sizeIn(minHeight = 48.dp).clickable(
                        enabled = !busy && onOpenAccount != null,
                        role = androidx.compose.ui.semantics.Role.Button,
                        onClickLabel = "계정 내역 보기",
                    ) { guard.navigate { onOpenAccount?.invoke(account.getString("id")) } }, trailingContent = {
                    Text("내역 보기 ›", color = MaterialTheme.colorScheme.primary)
                })
            } }
        } else if (account == null) {
            item { AppEmptyCard("계정이 없거나 삭제되었습니다.") }
        } else {
            val balance = account.getLong("balance")
            item {
                AppSummaryCard(highlighted = true) {
                    Text("현재 잔액", style = MaterialTheme.typography.labelLarge)
                    AppSummaryValue(alertMoney(balance))
                    AppSupportText(account.getString("name"))
                    AppButtonRow(
                        primaryText = "사용 기록",
                        onPrimaryClick = { editor = "expense" },
                        secondaryText = "잔액 수정",
                        onSecondaryClick = {
                            viewModel.set("balance", balance.toString())
                            viewModel.captureDraft()
                            editor = "balance"
                        },
                        primaryEnabled = !isMutating,
                        secondaryEnabled = !isMutating,
                    )
                }
            }
            item { GiftBalanceNextPayment(upcoming, balance) }
            if (showPermissionNotice) item { permissionNotice() }
            item {
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    AppSectionHeader("정기결제", modifier = Modifier.weight(1f))
                    TextButton(enabled = !isMutating, onClick = { editor = "subscription" }) { Text("+ 추가") }
                }
            }
            if (subscriptions.isEmpty()) item { AppEmptyCard("등록된 정기결제가 없습니다.") }
            subscriptions.forEach { bill ->
                item(key = bill.getString("id")) {
                    AppSummaryCard {
                        AppListItem(
                            title = bill.getString("name"),
                            supportingContent = {
                                AppSupportText("매월 ${bill.getInt("day")}일 · ${bill.getInt("advance")}일 전 알림")
                            },
                            trailingContent = { GiftBalanceAmount(bill.getLong("amount")) },
                        )
                        Row(
                            Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs, Alignment.End),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            if (billPaid(bill, java.time.YearMonth.from(today))) {
                                AppStatusBadge("이번 달 처리됨", AppStatusTone.Success)
                            } else {
                                AppSecondaryButton("결제 기록", { paying = bill }, enabled = !busy, compact = true)
                            }
                            GiftBalanceMenu(
                                label = "${bill.getString("name")} 정기결제 더보기",
                                deleteLabel = "삭제",
                                editEnabled = !isMutating,
                                deleteEnabled = !busy,
                                onEdit = {
                                    viewModel.editBill(bill)
                                    editor = "subscription"
                                },
                                onDelete = { deleting = "subscriptions" to bill },
                            )
                        }
                    }
                }
            }
            item { AppSupportText("삭제 전까지 매월 결제일에 등록 잔액에서 자동 차감합니다. 잔액이 부족하면 음수로 표시됩니다.") }
            item { AppSectionHeader(title = "사용 내역") }
            if (expenses.isEmpty()) item { AppEmptyCard("사용 내역이 없습니다.") }
            expenses.forEachIndexed { index, expense ->
                item(key = expense.getString("id")) {
                    AppListItem(
                        title = expense.getString("name"),
                        supportingContent = { AppSupportText(expense.getString("date").replace('-', '.')) },
                        trailingContent = {
                            Column(horizontalAlignment = Alignment.End) {
                                GiftBalanceAmount(expense.getLong("amount"))
                                TextButton(enabled = !busy, onClick = { deleting = "expenses" to expense }) { Text("취소") }
                            }
                        },
                    )
                    if (index < expenses.lastIndex) HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                }
            }
        }
    }
}

@Composable
private fun GiftBalanceNextPayment(upcoming: List<Pair<JSONObject, LocalDate>>, balance: Long) {
    val date = upcoming.firstOrNull()?.second
    AppSummaryCard {
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            AppSectionHeader("다음 결제", modifier = Modifier.weight(1f))
            if (date != null) {
                Text(
                    text = date.toString().replace('-', '.'),
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
        if (date == null) {
            AppSupportText("예정된 결제가 없습니다.")
        } else {
            val due = remember(upcoming, date) { upcoming.takeWhile { it.second == date }.map { it.first } }
            val dueTotal = remember(due) { due.fold(BigInteger.ZERO) { sum, bill -> sum + BigInteger.valueOf(bill.getLong("amount")) } }
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            due.forEach { bill ->
                AppListItem(
                    title = bill.getString("name"),
                    trailingContent = { GiftBalanceAmount(bill.getLong("amount")) },
                )
            }
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            AppListItem(title = "예정 합계", trailingContent = { GiftBalanceAmount(dueTotal) })
            val shortfall = dueTotal - BigInteger.valueOf(balance)
            if (shortfall.signum() > 0) {
                AppStatusText("${alertMoney(shortfall)} 부족", tone = AppStatusTone.Error)
            }
        }
    }
}

@Composable
private fun GiftBalanceAmount(amount: Number) {
    Text(
        alertMoney(amount),
        modifier = Modifier.widthIn(max = 144.dp),
        style = MaterialTheme.typography.titleMedium,
        textAlign = TextAlign.End,
    )
}

@Composable
private fun GiftBalanceMenu(
    label: String,
    deleteLabel: String,
    deleteEnabled: Boolean,
    onDelete: () -> Unit,
    editEnabled: Boolean = false,
    onEdit: (() -> Unit)? = null,
) {
    var expanded by remember { mutableStateOf(false) }
    Box {
        IconButton(
            onClick = { expanded = true },
            enabled = deleteEnabled || editEnabled,
            modifier = Modifier.size(48.dp).semantics { contentDescription = label },
        ) {
            val color = androidx.compose.material3.LocalContentColor.current
            Canvas(Modifier.size(24.dp)) {
                repeat(3) { index ->
                    drawCircle(color, radius = 1.5.dp.toPx(), center = Offset(center.x, center.y + (index - 1) * 5.dp.toPx()))
                }
            }
        }
        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            if (onEdit != null) {
                DropdownMenuItem(
                    text = { Text("수정") },
                    enabled = editEnabled,
                    onClick = {
                        expanded = false
                        onEdit()
                    },
                )
            }
            DropdownMenuItem(
                text = { Text(deleteLabel) },
                enabled = deleteEnabled,
                onClick = {
                    expanded = false
                    onDelete()
                },
            )
        }
    }
}
