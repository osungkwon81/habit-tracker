package com.habittracker.ui.diary

import com.habittracker.R
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.BackHandler
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.ui.components.AppActionNotice
import com.habittracker.ui.components.AppDatePicker
import com.habittracker.ui.components.AppEditButton
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppHeroCard
import com.habittracker.ui.components.AppMarkdownEditor
import com.habittracker.ui.components.AppMarkdownText
import com.habittracker.ui.components.LocalAppNavigationGuard
import com.habittracker.ui.components.AppPrimaryButton
import com.habittracker.ui.components.AppSaveButton
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSelectableChip
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTextField
import com.habittracker.ui.components.AppVoiceInputButton
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.util.UUID

private data class WeatherOption(
    val label: String,
)

private val DiaryTextStrongColor: Color
    @Composable get() = MaterialTheme.colorScheme.onSurface
private val DiaryTextMutedColor: Color
    @Composable get() = MaterialTheme.colorScheme.onSurfaceVariant
private const val DiaryImageTokenPrefix = "![image]("
private const val DiaryImageTokenSuffix = ")"

@Composable
fun DiaryScreen(viewModel: DiaryViewModel, startNew: Boolean = false) {
    LaunchedEffect(viewModel, startNew) {
        if (startNew) viewModel.initializeNewEntry()
    }
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    AppActionNotice(uiState.statusMessage, viewModel::clearStatusMessage)
    when (uiState.screenMode) {
        DiaryScreenMode.EDITOR -> DiaryEditorScreen(viewModel = viewModel, uiState = uiState)
        DiaryScreenMode.DETAIL -> DiaryDetailScreen(viewModel = viewModel, uiState = uiState)
        DiaryScreenMode.LIST -> DiaryListScreen(viewModel = viewModel, uiState = uiState)
    }
}

@Composable
private fun DiaryListScreen(viewModel: DiaryViewModel, uiState: DiaryUiState) {
    AppScreen(bottomBar = {
        AppPrimaryButton(text = "새 일기", onClick = viewModel::startNewDiary, modifier = Modifier.fillMaxWidth())
    }) {
        item {
            AppHeroCard(
                title = "일기",
            )
        }
        item {
            AppSectionCard {
                AppTextField(
                    value = uiState.searchQuery,
                    onValueChange = viewModel::updateSearchQuery,
                    label = "제목 또는 내용 검색",
                    singleLine = true,
                )
            }
        }
        item {
            uiState.statusMessage?.let { message ->
                AppStatusText(message)
            }
        }
        if (uiState.searchResults.isEmpty()) {
            item { AppEmptyCard(if (uiState.searchQuery.isBlank()) "아직 작성한 일기가 없습니다. 새 일기로 하루를 남겨 보세요." else "검색 결과가 없습니다. 다른 단어로 검색해 보세요.") }
        } else {
            itemsIndexed(uiState.searchResults, key = { _, result -> result.diaryDate }) { index, result ->
                if (index == uiState.searchResults.lastIndex && uiState.canLoadMore) {
                    LaunchedEffect(result.diaryDate, uiState.searchQuery, uiState.searchResults.size) {
                        viewModel.loadMoreDiaries()
                    }
                }
                AppSectionCard(modifier = Modifier.clickable { viewModel.openSearchResult(result.diaryDate) }) {
                    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(text = result.title.ifBlank { "무제" }, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Text(text = result.preview.ifBlank { "본문 미리보기 없음" }, style = MaterialTheme.typography.bodyMedium, color = DiaryTextMutedColor, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        Text(
                            text = "${result.diaryDate} · ${weatherEmoji(result.weather)}",
                            style = MaterialTheme.typography.bodySmall,
                            color = DiaryTextMutedColor,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun DiaryEditorScreen(viewModel: DiaryViewModel, uiState: DiaryUiState) {
    val context = LocalContext.current
    var dateInput by rememberSaveable(uiState.diaryDate, stateSaver = TextFieldValue.Saver) { mutableStateOf(TextFieldValue(uiState.diaryDate.toString())) }
    var title by rememberSaveable(uiState.diaryDate, uiState.title, stateSaver = TextFieldValue.Saver) { mutableStateOf(TextFieldValue(uiState.title)) }
    var body by rememberSaveable(uiState.diaryDate, uiState.body, stateSaver = TextFieldValue.Saver) { mutableStateOf(TextFieldValue(uiState.body)) }
    var selectedWeather by rememberSaveable(uiState.diaryDate, uiState.weather) { mutableStateOf(uiState.weather) }
    var speechStatusMessage by remember(uiState.diaryDate) { mutableStateOf<String?>(null) }
    var imageUris by rememberSaveable(uiState.diaryDate, uiState.imageUris) { mutableStateOf(ArrayList(uiState.imageUris)) }
    var expandedImageUri by remember { mutableStateOf<String?>(null) }
    val guard = LocalAppNavigationGuard.current
    SideEffect {
        guard.hasUnsavedChanges = title.text != uiState.title || body.text != uiState.body ||
            selectedWeather != uiState.weather || imageUris != uiState.imageUris
        guard.onDiscardChanges = {
            title = TextFieldValue(uiState.title)
            body = TextFieldValue(uiState.body)
            selectedWeather = uiState.weather
            imageUris = ArrayList(uiState.imageUris)
        }
    }
    DisposableEffect(guard) { onDispose {
        guard.hasUnsavedChanges = false
        guard.onDiscardChanges = null
    } }
    BackHandler { guard.navigate(viewModel::showList) }
    val weatherOptions = listOf(
        WeatherOption("맑음"),
        WeatherOption("흐림"),
        WeatherOption("비"),
        WeatherOption("눈"),
        WeatherOption("바람"),
    )

    var showDatePicker by rememberSaveable { mutableStateOf(false) }
    if (showDatePicker) {
        AppDatePicker(
            initialDate = uiState.diaryDate,
            onDismiss = { showDatePicker = false },
            onSelect = { pickedDate ->
                showDatePicker = false
                if (pickedDate != uiState.diaryDate) {
                    guard.navigate { viewModel.loadDiary(pickedDate.toString()) }
                }
            },
        )
    }

    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
        uris.forEach { uri ->
            runCatching {
                context.contentResolver.takePersistableUriPermission(
                    uri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION,
                )
            }
            val storedUri = copyDiaryImageToAppStorage(context, uri) ?: uri.toString()
            val imageToken = "\n$DiaryImageTokenPrefix$storedUri$DiaryImageTokenSuffix\n"
            val cursorPosition = body.selection.start
            val updatedText = body.text.substring(0, cursorPosition) + imageToken + body.text.substring(cursorPosition)
            val nextCursor = cursorPosition + imageToken.length
            body = TextFieldValue(text = updatedText, selection = TextRange(nextCursor))
            imageUris = ArrayList(imageUris + storedUri)
        }
    }

    if (expandedImageUri != null) {
        Dialog(onDismissRequest = { expandedImageUri = null }) {
            Surface(shape = RoundedCornerShape(24.dp), color = Color.Black.copy(alpha = 0.92f)) {
                Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    DiaryImage(uri = expandedImageUri.orEmpty(), modifier = Modifier.fillMaxWidth().height(420.dp))
                    AppSecondaryButton(text = "닫기", onClick = { expandedImageUri = null }, modifier = Modifier.fillMaxWidth())
                }
            }
        }
    }

    AppScreen(bottomBar = {
        com.habittracker.ui.components.AppButtonRow(
            primaryText = "저장",
            onPrimaryClick = { viewModel.saveDiary(dateInput.text, title.text, body.text, selectedWeather, imageUris.distinct()) },
            secondaryText = "목록",
            onSecondaryClick = { guard.navigate(viewModel::showList) },
        )
    }) {
        item {
            AppHeroCard(
                title = "일기 작성",
            )
        }
        item {
            AppSectionCard {
                AppTextField(
                    value = dateInput.text,
                    onValueChange = { },
                    label = "작성 날짜",
                    readOnly = true,
                    singleLine = true,
                    trailingOverlay = {
                        Box(modifier = Modifier.matchParentSize().clickable { showDatePicker = true })
                    },
                )
            }
        }
        item {
            AppSectionCard {
                Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(
                        text = "날씨",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold,
                        color = MaterialTheme.colorScheme.onSurface,
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                        weatherOptions.forEach { weather ->
                            WeatherTextCard(weather = weather, selected = weather.label == selectedWeather, onClick = { selectedWeather = weather.label }, modifier = Modifier.weight(1f))
                        }
                    }
                }
            }
        }
        item { AppTextField(value = title.text, onValueChange = { title = TextFieldValue(it) }, label = "제목", singleLine = true) }
        item {
            AppMarkdownEditor(
                value = body,
                onValueChange = { body = it },
                label = "일기 내용",
                trailingContent = {
                    AppVoiceInputButton(
                        onRecognizedText = { recognizedText ->
                            val separator = if (body.text.isEmpty() || body.text.last().isWhitespace()) "" else "\n"
                            val updatedText = body.text + separator + recognizedText.trim()
                            body = TextFieldValue(updatedText, selection = TextRange(updatedText.length))
                        },
                        onStatusMessage = { speechStatusMessage = it },
                    )
                },
                supportingText = speechStatusMessage,
                previewContent = { text -> DiaryContentPreview(text, onImageClick = { expandedImageUri = it }) },
            )
        }
        item { AppSecondaryButton(text = "사진 첨부", onClick = { imagePicker.launch(arrayOf("image/*")) }, modifier = Modifier.fillMaxWidth()) }
        item { uiState.statusMessage?.let { message -> AppStatusText(message) } }
        if (imageUris.isNotEmpty()) {
            item { Text(text = "첨부 이미지", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
            items(imageUris.distinct(), key = { uri -> uri }) { uri ->
                AppSectionCard(modifier = Modifier.clickable { expandedImageUri = uri }) {
                    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        DiaryImage(uri = uri, modifier = Modifier.fillMaxWidth().height(200.dp))
                        Text(text = "이미지 크게 보기", color = MaterialTheme.colorScheme.primary)
                    }
                }
            }
        }
    }
}

@Composable
private fun DiaryDetailScreen(viewModel: DiaryViewModel, uiState: DiaryUiState) {
    var expandedImageUri by remember { mutableStateOf<String?>(null) }

    if (expandedImageUri != null) {
        Dialog(onDismissRequest = { expandedImageUri = null }) {
            Surface(shape = RoundedCornerShape(24.dp), color = Color.Black.copy(alpha = 0.92f)) {
                Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    DiaryImage(uri = expandedImageUri.orEmpty(), modifier = Modifier.fillMaxWidth().height(420.dp))
                    AppSecondaryButton(text = "닫기", onClick = { expandedImageUri = null }, modifier = Modifier.fillMaxWidth())
                }
            }
        }
    }

    AppScreen {
        item {
            AppHeroCard(
                title = "일기 상세",
            )
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                AppEditButton(onClick = viewModel::editCurrentDiary, modifier = Modifier.weight(1f))
                AppSecondaryButton(text = "목록", onClick = viewModel::showList, modifier = Modifier.weight(1f))
            }
        }
        item {
            AppSectionCard {
                Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(text = uiState.title.ifBlank { "무제" }, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, color = DiaryTextStrongColor)
                    Text(
                        text = "${uiState.diaryDate} · ${uiState.weather}",
                        color = DiaryTextMutedColor,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
        }
        item {
            DiaryContentPreview(
                body = uiState.body,
                onImageClick = { uri -> expandedImageUri = uri },
            )
        }
    }
}

@Composable
private fun WeatherTextCard(weather: WeatherOption, selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = androidx.compose.foundation.BorderStroke(
            width = if (selected) 2.dp else 1.dp,
            color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant,
        ),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = 12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Text(
                text = weather.label,
                style = MaterialTheme.typography.labelLarge,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
                color = MaterialTheme.colorScheme.onSurface,
            )
        }
    }
}

private fun weatherEmoji(weather: String): String {
    return when (weather) {
        "맑음" -> "☀️"
        "흐림" -> "☁️"
        "비" -> "🌧️"
        "눈" -> "❄️"
        "바람" -> "🌬️"
        else -> "☀️"
    }
}

@Composable
private fun DiaryContentPreview(
    body: String,
    onImageClick: (String) -> Unit,
) {
    val blocks = remember(body) {
        runCatching { parseDiaryContentBlocks(body) }.getOrDefault(listOf(DiaryContentBlock.TextBlock(body)))
    }

    AppSectionCard {
        Column(
            modifier = Modifier
                .fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (blocks.isEmpty()) {
                Text(
                    text = "아직 본문 내용이 없습니다.",
                    color = DiaryTextMutedColor,
                )
            } else {
                blocks.forEach { block ->
                    when (block) {
                        is DiaryContentBlock.TextBlock -> {
                            AppMarkdownText(block.text)
                        }

                        is DiaryContentBlock.ImageBlock -> {
                            AppSectionCard(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clickable { onImageClick(block.uri) },
                            ) {
                                Column(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    DiaryImage(
                                        uri = block.uri,
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .height(220.dp),
                                    )
                                    Text(
                                        text = "이미지 크게 보기",
                                        color = MaterialTheme.colorScheme.primary,
                                        style = MaterialTheme.typography.bodySmall,
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

private sealed interface DiaryContentBlock {
    data class TextBlock(val text: String) : DiaryContentBlock
    data class ImageBlock(val uri: String) : DiaryContentBlock
}

private fun parseDiaryContentBlocks(body: String): List<DiaryContentBlock> {
    if (body.isBlank()) return emptyList()
    val blocks = mutableListOf<DiaryContentBlock>()
    val textBuffer = mutableListOf<String>()

    body.lineSequence().forEach { rawLine ->
        val line = rawLine.trimEnd()
        if (line.startsWith(DiaryImageTokenPrefix) && line.endsWith(DiaryImageTokenSuffix)) {
            val uri = line
                .removePrefix(DiaryImageTokenPrefix)
                .removeSuffix(DiaryImageTokenSuffix)
                .trim()

            if (textBuffer.isNotEmpty()) {
                blocks += DiaryContentBlock.TextBlock(textBuffer.joinToString("\n").trim())
                textBuffer.clear()
            }

            if (uri.isNotBlank()) {
                blocks += DiaryContentBlock.ImageBlock(uri)
            }
        } else {
            textBuffer += rawLine
        }
    }

    if (textBuffer.isNotEmpty()) {
        val text = textBuffer.joinToString("\n").trim()
        if (text.isNotBlank()) {
            blocks += DiaryContentBlock.TextBlock(text)
        }
    }

    return blocks
}

private fun copyDiaryImageToAppStorage(context: android.content.Context, sourceUri: Uri): String? {
    return runCatching {
        val extension = when (context.contentResolver.getType(sourceUri)) {
            "image/png" -> "png"
            "image/webp" -> "webp"
            else -> "jpg"
        }
        val diaryImageDir = File(context.filesDir, "diary-images").apply { mkdirs() }
        val targetFile = File(diaryImageDir, "${UUID.randomUUID()}.$extension")

        context.contentResolver.openInputStream(sourceUri)?.use { input ->
            targetFile.outputStream().use { output ->
                input.copyTo(output)
            }
        } ?: return null

        Uri.fromFile(targetFile).toString()
    }.getOrNull()
}

@Composable
private fun DiaryImage(uri: String, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val bitmapState = produceState<android.graphics.Bitmap?>(initialValue = null, key1 = uri) {
        value = withContext(Dispatchers.IO) {
            runCatching {
                decodeSampledBitmap(context, Uri.parse(uri))
            }.getOrNull()
        }
    }

    val bitmap = bitmapState.value
    if (bitmap == null) {
        Card(
            modifier = modifier,
            shape = RoundedCornerShape(16.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant),
        ) {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(16.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    text = "이미지를 불러올 수 없습니다.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
        return
    }

    Image(
        bitmap = bitmap.asImageBitmap(),
        contentDescription = null,
        modifier = modifier,
    )
}

private fun decodeSampledBitmap(context: android.content.Context, uri: Uri, maxSizePx: Int = 1600): android.graphics.Bitmap? {
    resolveLocalImageFile(uri)?.let { file ->
        val bounds = BitmapFactory.Options().apply {
            inJustDecodeBounds = true
        }
        BitmapFactory.decodeFile(file.absolutePath, bounds)
        val sampleSize = calculateInSampleSize(bounds, maxSizePx, maxSizePx)
        val options = BitmapFactory.Options().apply {
            inSampleSize = sampleSize
            inPreferredConfig = android.graphics.Bitmap.Config.RGB_565
        }
        return BitmapFactory.decodeFile(file.absolutePath, options)
    }

    val bounds = BitmapFactory.Options().apply {
        inJustDecodeBounds = true
    }
    openImageInputStream(context, uri)?.use { input ->
        BitmapFactory.decodeStream(input, null, bounds)
    } ?: return null

    val sampleSize = calculateInSampleSize(bounds, maxSizePx, maxSizePx)
    val options = BitmapFactory.Options().apply {
        inSampleSize = sampleSize
        inPreferredConfig = android.graphics.Bitmap.Config.RGB_565
    }
    return openImageInputStream(context, uri)?.use { input ->
        BitmapFactory.decodeStream(input, null, options)
    }
}

private fun resolveLocalImageFile(uri: Uri): File? {
    return when (uri.scheme) {
        "file" -> uri.path?.let(::File)
        null -> uri.toString().takeIf(String::isNotBlank)?.let(::File)
        else -> null
    }?.takeIf(File::exists)
}

private fun openImageInputStream(
    context: android.content.Context,
    uri: Uri,
): java.io.InputStream? {
    return when (uri.scheme) {
        "file" -> resolveLocalImageFile(uri)?.inputStream()
        null -> resolveLocalImageFile(uri)?.inputStream()
        else -> context.contentResolver.openInputStream(uri)
    }
}

private fun calculateInSampleSize(options: BitmapFactory.Options, reqWidth: Int, reqHeight: Int): Int {
    val height = options.outHeight
    val width = options.outWidth
    var inSampleSize = 1

    if (height > reqHeight || width > reqWidth) {
        val halfHeight = height / 2
        val halfWidth = width / 2

        while (halfHeight / inSampleSize >= reqHeight && halfWidth / inSampleSize >= reqWidth) {
            inSampleSize *= 2
        }
    }

    return inSampleSize.coerceAtLeast(1)
}
