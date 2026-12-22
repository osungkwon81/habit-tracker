package com.habittracker.ui.household

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.*
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.*
import com.habittracker.data.local.entity.*
import com.habittracker.ui.components.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import org.json.JSONObject
import java.math.BigDecimal
import java.text.DecimalFormat
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.UUID

data class HouseholdPriceState(val loaded: Boolean = false, val rows: List<HouseholdSummary> = emptyList(), val issue: String? = null)
private data class TrackingPanel(val settings: HouseholdTrackingSettings? = null, val issue: String? = null)

class HouseholdPriceViewModel(private val store: HouseholdPrices, private val saved: SavedStateHandle) : ViewModel() {
    private val stateMutable = MutableStateFlow(HouseholdPriceState())
    val state = stateMutable.asStateFlow()
    val draft = saved.getStateFlow("household.draft", "")
    val selected = saved.getStateFlow("household.selected", "")
    fun observeTracking(id: String) = store.tracking.observe(id)
    fun observeFailedProducts() = store.tracking.observeFailedProducts()
    fun editLink(row: HouseholdSummary) {
        if (!busy.value) open(JSONObject().put("kind", "link").put("productId", row.history.product.id)
            .put("unit", row.history.product.unit).put("url", "").put("count", "").put("option", ""))
    }
    fun enableTracking(id: String, enabled: Boolean) = operation { store.tracking.setEnabled(id, enabled) }
    fun removeLink(id: String, linkId: String, unavailable: Boolean) = operation {
        store.tracking.remove(id, linkId, unavailable)
        messageMutable.value = "추적 링크를 삭제했습니다."
    }
    private val busyMutable = MutableStateFlow(false)
    val busy = busyMutable.asStateFlow()
    private val messageMutable = MutableStateFlow<String?>(null)
    val message = messageMutable.asStateFlow()
    private val errorsMutable = MutableStateFlow<Map<String, String>>(emptyMap())
    val errors = errorsMutable.asStateFlow()
    fun dismissMessage() { messageMutable.value = null }
    private var subscription: Job? = null
    init { refresh() }
    fun refresh() {
        subscription?.cancel()
        subscription = viewModelScope.launch {
            store.observe().map { rows -> rows.map { HouseholdSummary(it, it.purchases.sortedWith(compareBy<HouseholdPurchase> { p -> p.date }.thenBy { p -> p.recordedOrder }.thenBy { p -> p.id })) } }
                .flowOn(Dispatchers.Default).catch { error ->
                    if (error is CancellationException) throw error
                    android.util.Log.e("HouseholdPrices", "phase=load failed", error)
                    stateMutable.value = HouseholdPriceState(issue = "구매 기록을 불러오지 못했습니다.")
                }.collect { stateMutable.value = HouseholdPriceState(loaded = true, rows = it) }
        }
    }
    fun select(id: String) { if (!busy.value) saved["household.selected"] = id }
    fun close() { saved["household.draft"] = ""; saved["household.original"] = ""; errorsMutable.value = emptyMap() }
    val dirty: Boolean get() = draft.value.isNotEmpty() && draft.value != saved.get<String>("household.original")
    fun set(key: String, value: String) {
        if (busy.value) return
        saved["household.draft"] = JSONObject(draft.value).put(key, value).toString()
        errorsMutable.value = errors.value - key
    }
    fun editProduct(row: HouseholdSummary? = null) {
        if (busy.value) return
        val p = row?.history?.product
        open(JSONObject().put("kind", "product").put("id", p?.id ?: UUID.randomUUID().toString())
            .put("existing", p != null).put("name", p?.name ?: "").put("unit", p?.unit ?: "개")
            .put("size", "1").put("count", p?.defaultCount?.toString() ?: "1")
            .put("date", LocalDate.now().toString()).put("amount", "").put("shop", "").put("note", ""))
    }
    fun editPurchase(row: HouseholdSummary, purchase: HouseholdPurchase? = null) {
        if (busy.value) return
        val product = row.history.product
        val previous = purchase ?: row.latest
        open(JSONObject().put("kind", "purchase").put("id", purchase?.id ?: UUID.randomUUID().toString())
            .put("existing", purchase != null).put("productId", product.id).put("name", product.name).put("unit", product.unit)
            .put("date", purchase?.date ?: LocalDate.now().toString()).put("size", "1")
            .put("count", previous?.count?.toString() ?: product.defaultCount.toString()).put("amount", purchase?.amount?.toString() ?: "")
            .put("shop", previous?.shop ?: "").put("note", purchase?.note ?: ""))
    }
    fun useRegisteredProduct(row: HouseholdSummary) {
        if (busy.value || draft.value.isEmpty()) return
        val d = JSONObject(draft.value)
        if (d.getString("kind") != "product" || d.getBoolean("existing")) return
        val original = JSONObject(requireNotNull(saved.get<String>("household.original")))
        val product = row.history.product
        val updatedFields = mutableSetOf("name", "unit")
        if (d.optString("count") == original.optString("count")) {
            d.put("count", (row.latest?.count ?: product.defaultCount).toString())
            updatedFields.add("count")
        }
        if (d.optString("shop") == original.optString("shop")) {
            d.put("shop", row.latest?.shop ?: "")
            updatedFields.add("shop")
        }
        d.put("kind", "purchase").put("productId", product.id).put("name", product.name).put("unit", product.unit)
        saved["household.selected"] = product.id
        saved["household.draft"] = d.toString()
        errorsMutable.value = errors.value - updatedFields
    }
    private fun open(value: JSONObject) {
        saved["household.draft"] = value.toString(); saved["household.original"] = value.toString(); errorsMutable.value = emptyMap()
    }
    fun save() {
        if (busy.value || draft.value.isEmpty()) return
        val d = JSONObject(draft.value)
        if (d.getString("kind") == "link") {
            val url = d.getString("url").trim()
            val count = d.getString("count").toIntOrNull()
            val option = d.getString("option").trim()
            val problems = mutableMapOf<String, String>()
            if (!url.startsWith("https://") || url.length > 8192) problems["url"] = "상품 상세 페이지의 HTTPS 주소를 입력해 주세요."
            if (count == null || count <= 0) problems["count"] = "링크 구성에 들어 있는 수량을 1 이상으로 입력해 주세요."
            if (option.length > 200) problems["option"] = "옵션명을 200자 이내로 입력해 주세요."
            errorsMutable.value = problems
            if (problems.isEmpty()) operation {
                try { store.tracking.add(d.getString("productId"), url, requireNotNull(count), d.getString("unit"), option) }
                catch (invalid: IllegalArgumentException) {
                    errorsMutable.value = mapOf("url" to (invalid.message ?: "주소를 확인해 주세요."))
                    return@operation
                }
                close()
                messageMutable.value = "추적 링크를 등록했습니다."
            }
            return
        }
        val product = d.getString("kind") == "product"
        val newProduct = product && !d.getBoolean("existing")
        val problems = linkedMapOf<String, String>()
        fun text(key: String) = d.optString(key, if (key == "date") LocalDate.now().toString() else "").trim()
        val count = text("count").toIntOrNull()
        if (count == null || count <= 0) problems["count"] = "1 이상의 정수로 입력해 주세요."
        if (product) {
            if (text("name").isEmpty() || text("name").length > 100) problems["name"] = "제품명을 1~100자로 입력해 주세요."
            if (text("unit").isEmpty() || text("unit").length > 30) problems["unit"] = "비교 단위를 1~30자로 입력해 주세요."
        }
        if (!product || newProduct) {
            if (runCatching { LocalDate.parse(text("date")) }.isFailure) problems["date"] = "날짜를 확인해 주세요."
            if (text("amount").toLongOrNull()?.let { it >= 0 } != true) problems["amount"] = "0 이상의 원 단위 정수를 입력해 주세요."
            if (text("shop").length > 100) problems["shop"] = "100자 이내로 입력해 주세요."
            if (text("note").length > 1000) problems["note"] = "1,000자 이내로 입력해 주세요."
        }
        errorsMutable.value = problems
        if (problems.isNotEmpty()) return
        operation {
            if (product) {
                val item = HouseholdProduct(d.getString("id"), text("name"), text("unit"), "1", requireNotNull(count))
                if (newProduct) {
                    store.register(item, HouseholdPurchase("${item.id}:first-purchase", item.id, text("date"), "1",
                        requireNotNull(count), item.unit, text("amount").toLong(), text("shop"), text("note")))
                } else store.save(item, editing = true)
                saved["household.selected"] = d.getString("id")
            } else store.save(HouseholdPurchase(d.getString("id"), d.getString("productId"), text("date"), "1", requireNotNull(count), d.getString("unit"), text("amount").toLong(), text("shop"), text("note")), editing = d.getBoolean("existing"))
            close(); messageMutable.value = "저장했습니다."
        }
    }
    fun delete(product: Boolean, id: String) = operation {
        if (product) { store.deleteProduct(id); saved["household.selected"] = "" } else store.deletePurchase(id)
        messageMutable.value = "삭제했습니다."
    }
    private fun operation(action: suspend () -> Unit) {
        if (busy.value) return
        busyMutable.value = true
        viewModelScope.launch {
            try { action() }
            catch (error: CancellationException) { throw error }
            catch (error: Exception) { android.util.Log.e("HouseholdPrices", "phase=write failed", error); messageMutable.value = error.message ?: "저장하지 못했습니다." }
            finally { busyMutable.value = false }
        }
    }
}

private fun money(value: BigDecimal) = DecimalFormat("#,##0.##").format(value) + "원"
private fun money(value: Long) = money(BigDecimal.valueOf(value))
private fun unitPrice(p: HouseholdPurchase) = "${p.unit}당 ${money(householdPrice(p))}"
private fun configuration(p: HouseholdPurchase) = "${p.count}${p.unit} 구매"

@Composable
fun HouseholdPriceScreen(vm: HouseholdPriceViewModel, notificationProduct: String? = null, notificationLink: String? = null) {
    val state by vm.state.collectAsStateWithLifecycle()
    val selected by vm.selected.collectAsStateWithLifecycle()
    val raw by vm.draft.collectAsStateWithLifecycle()
    val busy by vm.busy.collectAsStateWithLifecycle()
    val message by vm.message.collectAsStateWithLifecycle()
    var searchQuery by rememberSaveable { mutableStateOf("") }
    val matchingProducts = remember(state.rows, searchQuery) {
        val query = searchQuery.trim()
        if (query.isEmpty()) state.rows
        else state.rows.filter { it.history.product.name.contains(query, ignoreCase = true) }
    }
    val row = state.rows.find { it.history.product.id == selected }
    var trackingRefresh by remember { mutableIntStateOf(0) }
    val productFailures = if (row == null && raw.isEmpty()) {
        remember(vm, trackingRefresh) {
            vm.observeFailedProducts().map { Result.success(it) }.catch { error ->
                if (error is CancellationException) throw error
                android.util.Log.e("HouseholdPrices", "가격 조회 오류 상태 불러오기 실패", error)
                emit(Result.failure(error))
            }
        }.collectAsStateWithLifecycle(initialValue = Result.success(emptySet())).value
    } else Result.success(emptySet<String>())
    val failedProducts = productFailures.getOrDefault(emptySet())
    val tracking = if (row != null && raw.isEmpty()) key(selected, trackingRefresh) {
        remember(selected, trackingRefresh) {
            vm.observeTracking(selected).map { TrackingPanel(settings = it) }.catch { error ->
                if (error is CancellationException) throw error
                android.util.Log.e("HouseholdPrices", "추적 설정 조회 실패 productId=$selected", error)
                emit(TrackingPanel(issue = "추적 링크를 불러오지 못했습니다."))
            }
        }.collectAsStateWithLifecycle(initialValue = TrackingPanel()).value
    } else TrackingPanel()
    var pendingLink by rememberSaveable { mutableStateOf(notificationLink) }
    var notificationOpened by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(notificationProduct) {
        if (!notificationOpened && notificationProduct != null) {
            vm.select(notificationProduct)
            notificationOpened = true
        }
    }
    val noticeTarget = tracking.settings?.links?.find { it.id == pendingLink && it.unavailable }
    if (pendingLink != null && selected == notificationProduct && tracking.settings != null) {
        if (noticeTarget != null && row != null) {
            ConfirmRemoveOffer(row, noticeTarget, { pendingLink = null }) {
                vm.removeLink(selected, noticeTarget.id, true)
                pendingLink = null
            }
        } else AppConfirmDialog(title = "판매 상태 변경", message = "현재 삭제를 안내할 링크가 없습니다.",
            confirmText = "확인", onConfirm = { pendingLink = null }, onDismiss = { pendingLink = null })
    }
    val guard = LocalAppNavigationGuard.current
    SideEffect { guard.hasUnsavedChanges = vm.dirty }
    DisposableEffect(Unit) { onDispose { guard.hasUnsavedChanges = false } }
    BackHandler(raw.isNotEmpty() || selected.isNotEmpty()) {
        if (!busy) guard.navigate { if (raw.isNotEmpty()) vm.close() else vm.select("") }
    }
    AppActionNotice(message, vm::dismissMessage)
    var deletion by rememberSaveable { mutableStateOf<String?>(null) }
    var deleteName by rememberSaveable { mutableStateOf("") }
    var deleteProduct by rememberSaveable { mutableStateOf(false) }
    if (raw.isNotEmpty()) {
        HouseholdEditor(vm, raw, row, state.rows, busy) { guard.navigate { vm.close() } }
    } else AppScreen {
        item { AppHeroCard(title = row?.history?.product?.name ?: "생활용품", description = if (row == null) "내가 산 가격을 기준으로 비교하세요." else null) }
        if (!state.loaded) {
            item { if (state.issue != null) { Text(state.issue!!); AppSecondaryButton("다시 불러오기", onClick = vm::refresh) } else AppLoadingCard("구매 기록을 불러오고 있습니다.") }
        } else if (row == null) {
            item {
                AppTextField(
                    value = searchQuery,
                    onValueChange = { searchQuery = it },
                    label = "제품 검색",
                    supportingText = "등록된 제품명 일부로 검색할 수 있습니다.",
                    singleLine = true,
                    trailingContent = {
                        if (searchQuery.isNotEmpty()) TextButton(onClick = { searchQuery = "" }) { Text("지우기") }
                    },
                )
            }
            item { AppPrimaryButton("제품 등록", onClick = { vm.editProduct() }) }
            if (productFailures.isFailure) item {
                AppSupportText("가격 조회 오류 상태를 불러오지 못했습니다.")
                AppSecondaryButton("다시 불러오기", onClick = { trackingRefresh++ })
            }
            if (state.rows.isEmpty()) item { AppEmptyCard("제품을 등록하고 첫 구매 가격을 남겨보세요.") }
            else if (matchingProducts.isEmpty()) item { AppEmptyCard("검색 결과가 없습니다.") }
            else item { AppTableRow(listOf("제품", "구매 가격"), header = true, trailingContent = { Text("기록") }) }
            items(matchingProducts, key = { it.history.product.id }) { summary ->
                val latest = summary.latest
                val product = summary.history.product
                val hasLookupFailure = product.id in failedProducts
                val productLabel = if (hasLookupFailure) "${product.name}\n조회 실패" else product.name
                AppTableRow(listOf(productLabel, if (latest == null) "구매 기록 없음" else
                    "최근 ${money(householdPrice(latest))}\n최저 ${money(householdPrice(requireNotNull(summary.cheapest)))}\n${latest.unit}당"),
                    firstColumnColor = if (hasLookupFailure) MaterialTheme.colorScheme.error else null,
                    modifier = Modifier.clickable { vm.select(summary.history.product.id) }, trailingContent = {
                        TextButton(onClick = { vm.select(summary.history.product.id); vm.editPurchase(summary) }) { Text("추가") }
                    })
            }
        } else {
            item {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    AppSecondaryButton("제품 목록", onClick = { vm.select("") }, modifier = Modifier.weight(1f))
                    AppPrimaryButton("구매 기록 추가", onClick = { vm.editPurchase(row) }, modifier = Modifier.weight(1f))
                }
            }
            val latest = row.latest
            val cheapest = row.cheapest
            if (latest == null || cheapest == null) item { AppEmptyCard("첫 구매를 기록하면 내 최저가와 할인 알림 기준을 확인할 수 있습니다.") }
            else {
                item {
                    AppSectionCard {
                        Text("내 최저가", style = MaterialTheme.typography.labelLarge)
                        Text(unitPrice(cheapest), style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.primary)
                        Text(listOf(cheapest.date, cheapest.shop).filter { it.isNotBlank() }.joinToString(" · "))
                        Text("${configuration(cheapest)} · 총 ${money(cheapest.amount)}", color = MaterialTheme.colorScheme.onSurfaceVariant)
                        HorizontalDivider(Modifier.padding(vertical = 12.dp))
                        Text("최근 ${unitPrice(latest)} · 총 ${money(latest.amount)}")
                        val difference = householdPrice(latest) - householdPrice(cheapest)
                        Text(if (difference.signum() == 0) "최근 구매가 내 최저가입니다." else "내 최저가보다 단위당 ${money(difference)} 높아요.")
                        row.ordered.dropLast(1).lastOrNull()?.let { previous ->
                            val change = householdPrice(latest) - householdPrice(previous)
                            Text(when (change.signum()) {
                                0 -> "직전 구매와 단위가격이 같아요."
                                1 -> "직전 구매보다 단위당 ${money(change)} 높아요."
                                else -> "직전 구매보다 단위당 ${money(change.abs())} 낮아요."
                            }, style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            }
            item(key = "tracking-$selected") {
                when {
                    tracking.settings != null -> HouseholdTrackingSection(vm, row, tracking.settings, busy)
                    tracking.issue != null -> { Text(tracking.issue); AppSecondaryButton("링크 다시 불러오기", onClick = { trackingRefresh++ }) }
                    else -> AppLoadingCard("추적 링크를 불러오고 있습니다.")
                }
            }
            item { AppSectionHeader("구매 가격 비교", subtitle = "${row.ordered.size}건 · 총 구매금액 ÷ 구입 개수") }
            if (row.ordered.isNotEmpty()) item { AppTableRow(listOf("구매 내역", "${row.history.product.unit}당 가격", "최저가 대비"), header = true) }
            items(row.ordered.asReversed(), key = { it.id }) { p ->
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    val price = householdPrice(p)
                    val difference = price - householdPrice(requireNotNull(row.cheapest))
                    AppTableRow(listOf("${p.date}\n${p.count}${p.unit} · ${money(p.amount)}${p.shop.takeIf { it.isNotBlank() }?.let { "\n$it" }.orEmpty()}",
                        money(price), if (difference.signum() == 0) "최저가" else "+${money(difference)}"))
                    if (p.note.isNotBlank()) Text(p.note)
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                        TextButton(enabled = !busy, onClick = { vm.editPurchase(row, p) }) { Text("수정") }
                        TextButton(enabled = !busy, onClick = { deleteProduct = false; deleteName = "${p.date} ${money(p.amount)} 구매 기록"; deletion = p.id }) { Text("삭제") }
                    }
                    HorizontalDivider()
                }
            }
            item {
                AppSecondaryButton("제품 정보 수정", onClick = { vm.editProduct(row) })
                TextButton(enabled = !busy, onClick = { deleteProduct = true; deleteName = "${row.history.product.name}, 구매 기록 ${row.ordered.size}건 및 가격 추적 기록"; deletion = row.history.product.id }) { Text("제품 삭제") }
            }
        }
    }
    if (deletion != null) AppConfirmDialog(title = "삭제할까요?", message = "$deleteName\n삭제한 기록은 복구할 수 없습니다.", confirmText = "삭제",
        onDismiss = { deletion = null }, onConfirm = { vm.delete(deleteProduct, requireNotNull(deletion)); deletion = null })
}

@Composable
private fun HouseholdEditor(vm: HouseholdPriceViewModel, raw: String, row: HouseholdSummary?, products: List<HouseholdSummary>, busy: Boolean, cancel: () -> Unit) {
    val draft = remember(raw) { JSONObject(raw) }
    val errors by vm.errors.collectAsStateWithLifecycle()
    val product = draft.getString("kind") == "product"
    val newProduct = product && !draft.getBoolean("existing")
    val recordsPurchase = !product || newProduct
    val unit = draft.getString("unit")
    var showDatePicker by rememberSaveable { mutableStateOf(false) }
    var nameFocused by remember { mutableStateOf(false) }
    val query = draft.optString("name").trim()
    val suggestions = remember(products, query, newProduct) {
        if (newProduct && query.isNotEmpty()) products.filter { it.history.product.name.contains(query, ignoreCase = true) }
        else emptyList()
    }
    @Composable fun field(key: String, label: String, numeric: Boolean = false, help: String? = null, modifier: Modifier = Modifier) {
        AppTextField(draft.optString(key), { vm.set(key, it) }, label, modifier = modifier, enabled = !busy, singleLine = key != "note",
            keyboardOptions = KeyboardOptions(keyboardType = if (!numeric) KeyboardType.Text else if (key == "size") KeyboardType.Decimal else KeyboardType.Number),
            isError = errors.containsKey(key), supportingText = errors[key] ?: help)
    }
    if (recordsPurchase && showDatePicker) {
        AppDatePicker(
            initialDate = LocalDate.parse(draft.optString("date", LocalDate.now().toString())),
            onDismiss = { showDatePicker = false },
            onSelect = { date ->
                showDatePicker = false
                vm.set("date", date.toString())
            },
            enabled = !busy,
        )
    }
    AppScreen(bottomBar = {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            AppSecondaryButton("취소", onClick = cancel, enabled = !busy, modifier = Modifier.weight(1f))
            AppSaveButton(onClick = vm::save, enabled = !busy, text = if (busy) "저장 중…" else "저장", modifier = Modifier.weight(1f))
        }
    }) {
        if (draft.getString("kind") == "link") {
            item { AppHeroCard(title = "추적 링크 추가", description = row?.history?.product?.name) }
            item { field("url", "네이버·쿠팡 상품 링크") }
            item { field("count", "한 묶음에 들어 있는 수량($unit)", numeric = true, help = "예: 치약 3개입 상품이고 비교 단위가 개라면 3") }
            if (draft.optString("url").contains("naver", ignoreCase = true))
                item { field("option", "브랜드·스마트스토어 옵션명 (선택)", help = "비워두면 대표 판매가를 추적합니다. 특정 옵션명은 판매 페이지와 동일하게 입력하세요. 복수 항목은 ' / '로 연결하세요.") }
            return@AppScreen
        }
        item { AppHeroCard(title = if (newProduct) "제품·첫 구매 등록" else if (product) "제품 정보" else "구매 기록", description = if (product) null else draft.getString("name")) }
        if (product) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    field("name", "제품명", help = if (newProduct) "등록한 제품명 검색 또는 새 제품명 입력" else "예: 보습 샴푸 500ml · 3겹 화장지 30롤",
                        modifier = Modifier.onFocusChanged { nameFocused = it.isFocused })
                    if (nameFocused && suggestions.isNotEmpty()) {
                        Text("등록된 제품", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        LazyColumn(Modifier.fillMaxWidth().heightIn(max = 200.dp)) {
                            items(suggestions, key = { it.history.product.id }) { suggestion ->
                                ListItem(
                                    headlineContent = { Text(suggestion.history.product.name) },
                                    supportingContent = { Text("${suggestion.history.product.unit} 단위 · 구매 기록 추가") },
                                    modifier = Modifier.clickable(enabled = !busy, onClickLabel = "이 제품에 구매 기록 추가") {
                                        vm.useRegisteredProduct(suggestion)
                                    },
                                )
                                HorizontalDivider()
                            }
                        }
                    }
                }
            }
        }
        item { field("count", if (product && !newProduct) "기본 구입 개수" else "구입 개수($unit)", numeric = true) }
        if (recordsPurchase) {
            item { field("amount", "총 구매금액(원)", numeric = true, help = "입력한 개수 전체의 결제 금액") }
            item {
                val count = draft.optString("count").toIntOrNull()
                val amount = draft.optString("amount").toLongOrNull()
                if (count != null && count > 0 && amount != null && amount >= 0) {
                    val preview = HouseholdPurchase("", "", "", "1", count, unit, amount, "", "")
                    val price = householdPrice(preview)
                    Text("${money(amount)} ÷ ${count}${unit}", style = MaterialTheme.typography.bodySmall)
                    Text(unitPrice(preview), style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.primary)
                    val minimum = row?.takeUnless { newProduct }?.ordered?.filter { it.id != draft.getString("id") }?.minByOrNull { householdPrice(it) }
                    if (minimum != null) {
                        val delta = price - householdPrice(minimum)
                        Text(if (delta.signum() <= 0) "기록하면 내 최저가입니다." else "내 최저가보다 단위당 ${money(delta)} 높아요.")
                    }
                }
            }
        }
        if (product) item { field("unit", "비교 단위", help = "예: 개 · 팩 · 묶음") }
        if (recordsPurchase) {
            item {
                val date = LocalDate.parse(draft.optString("date", LocalDate.now().toString()))
                AppSecondaryButton("구매일 ${date}", enabled = !busy, onClick = { showDatePicker = true })
            }
            item { field("shop", "판매처(선택)") }
            item { field("note", "메모(선택)") }
        }
    }
}

@Composable
internal fun HouseholdOfferPriceChart(link: HouseholdOfferLink) {
    val records = link.prices
    AppSectionHeader("가격 추이", subtitle = (if (link.tracksRepresentativePrice) "대표 판매가 · " else "판매가 · ") +
        "${link.unit}당 · 가격이 달라질 때 자동 기록")
    if (records.isEmpty()) {
        AppSupportText("아직 확인된 가격이 없습니다.")
        return
    }
    var selected by rememberSaveable(link.id) { mutableStateOf<Int?>(null) }
    val index = selected?.takeIf { it in records.indices } ?: records.lastIndex
    val current = records[index]
    val prices = remember(records, link.count) { records.map { householdOfferUnitPrice(it.amount, link.count).toDouble() } }
    val times = remember(records) { records.map { it.checkedAt } }
    val firstTime = times.minOrNull()!!
    val timeRange = (times.maxOrNull()!! - firstTime).toDouble()
    val low = prices.minOrNull()!!
    val high = prices.maxOrNull()!!
    val zone = ZoneId.systemDefault()
    val axisFormat = DateTimeFormatter.ofPattern("MM/dd HH:mm")
    val detailFormat = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm")
    fun formatTime(time: Long, format: DateTimeFormatter) = Instant.ofEpochMilli(time).atZone(zone).format(format)
    fun position(time: Long): Double = if (timeRange == 0.0) 0.5 else (time - firstTime) / timeRange
    val color = MaterialTheme.colorScheme.primary
    val grid = MaterialTheme.colorScheme.outlineVariant
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("${money(BigDecimal.valueOf(low))} ~ ${money(BigDecimal.valueOf(high))}", style = MaterialTheme.typography.bodySmall)
        Canvas(Modifier.fillMaxWidth().height(170.dp)
            .semantics { contentDescription = "온라인 가격 ${records.size}건의 단위가격 추이. 아래 이전·다음 기록으로 확인할 수 있습니다." }
            .pointerInput(times) {
                detectTapGestures { point ->
                    val width = (size.width - 24.dp.toPx()).coerceAtLeast(1f)
                    selected = times.indices.minByOrNull { kotlin.math.abs(position(times[it]) * width + 12.dp.toPx() - point.x) }
                }
            }) {
            val inset = 12.dp.toPx(); val width = size.width - inset * 2; val height = size.height - inset * 2
            val spread = (high - low).takeIf { it > 0 } ?: 1.0
            val points = prices.indices.map { i -> Offset(inset + (position(times[i]) * width).toFloat(),
                inset + height - ((prices[i] - low) / spread * height).toFloat()) }
            repeat(3) { n -> val y = inset + height * n / 2; drawLine(grid, Offset(inset, y), Offset(size.width - inset, y)) }
            points.zipWithNext().forEach { (a, b) ->
                val change = Offset(b.x, a.y)
                drawLine(color, a, change, strokeWidth = 2.dp.toPx())
                drawLine(color, change, b, strokeWidth = 2.dp.toPx())
            }
            points.forEachIndexed { i, p -> drawCircle(color, if (i == index) 6.dp.toPx() else 3.dp.toPx(), p) }
        }
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(formatTime(firstTime, axisFormat))
            Text(formatTime(firstTime + timeRange.toLong(), axisFormat))
        }
        Text("${formatTime(current.checkedAt, detailFormat)} · ${link.unit}당 ${money(householdOfferUnitPrice(current.amount, link.count))}", style = MaterialTheme.typography.titleSmall)
        Text("${link.count}${link.unit} · 상품 총액 ${money(current.amount)}")
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            TextButton(onClick = { selected = index - 1 }, enabled = index > 0) { Text("이전 기록") }
            TextButton(onClick = { selected = index + 1 }, enabled = index < records.lastIndex) { Text("다음 기록") }
        }
    }
}
