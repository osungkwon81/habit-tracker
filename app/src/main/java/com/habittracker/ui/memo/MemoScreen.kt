package com.habittracker.ui.memo

import android.content.Context
import androidx.activity.compose.BackHandler
import android.content.pm.PackageManager
import android.hardware.fingerprint.FingerprintManager
import androidx.compose.runtime.DisposableEffect
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import android.os.CancellationSignal
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.Checkbox
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.R
import com.habittracker.data.local.entity.MemoNoteEntity
import com.habittracker.ui.components.AppActionNotice
import com.habittracker.ui.components.AppButtonRow
import com.habittracker.ui.components.AppConfirmDialog
import com.habittracker.ui.components.AppDialog
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppHeroCard
import com.habittracker.ui.components.AppFloatingActionButton
import com.habittracker.ui.components.AppIconButton
import com.habittracker.ui.components.AppListItem
import com.habittracker.ui.components.AppMarkdownEditor
import com.habittracker.ui.components.AppMarkdownText
import com.habittracker.ui.components.LocalAppNavigationGuard
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSearchBar
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTextField
import com.habittracker.ui.components.AppVoiceInputButton
import java.time.format.DateTimeFormatter

@Composable
fun MemoScreen(viewModel: MemoViewModel, startNew: Boolean = false) {
    LaunchedEffect(viewModel, startNew) {
        if (startNew) viewModel.initializeNewEntry()
    }
    val context = LocalContext.current
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    var fingerprintTarget by remember { mutableStateOf<MemoNoteEntity?>(null) }
    var fingerprintMessage by remember { mutableStateOf<String?>(null) }
    var authenticationAttempt by remember { mutableStateOf(0) }
    val lifecycleOwner = LocalLifecycleOwner.current
    AppActionNotice(uiState.statusMessage, viewModel::clearStatusMessage)

    fingerprintTarget?.let { targetMemo ->
        DisposableEffect(targetMemo.id, authenticationAttempt, lifecycleOwner) {
            val signal = CancellationSignal()
            val observer = LifecycleEventObserver { _, event ->
                if (event == Lifecycle.Event.ON_STOP) {
                    signal.cancel()
                    fingerprintTarget = null
                }
            }
            lifecycleOwner.lifecycle.addObserver(observer)
            fingerprintMessage = "지문 센서에 손가락을 대 주세요."
            authenticateMemoFingerprint(
                context = context,
                signal = signal,
                onSuccess = {
                    if (!signal.isCanceled && fingerprintTarget?.id == targetMemo.id) {
                        fingerprintTarget = null
                        viewModel.unlockMemoWithBiometric(targetMemo.id)
                    }
                },
                onError = { if (!signal.isCanceled) fingerprintMessage = it },
            )
            onDispose {
                signal.cancel()
                lifecycleOwner.lifecycle.removeObserver(observer)
            }
        }
        AppDialog(
            onDismiss = { fingerprintTarget = null },
            title = "지문으로 메모 열기",
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("등록된 지문으로만 잠금을 해제할 수 있습니다.")
                    fingerprintMessage?.let { AppStatusText(it) }
                }
            },
            confirmButton = {
                TextButton(onClick = { authenticationAttempt++ }) { Text("다시 인증") }
            },
            dismissButton = {
                TextButton(onClick = { fingerprintTarget = null }) { Text("취소") }
            },
        )
    }

    when (uiState.screenMode) {
        MemoScreenMode.DETAIL -> MemoDetailScreen(viewModel = viewModel, uiState = uiState)
        MemoScreenMode.EDITOR -> MemoEditorScreen(viewModel = viewModel, uiState = uiState)
        MemoScreenMode.LIST -> MemoListScreen(
            uiState = uiState,
            onSearchQueryChange = viewModel::updateSearchQuery,
            onNewMemo = viewModel::startNewMemo,
            onOpenMemo = { memoNote ->
                if (memoNote.isLocked) {
                    fingerprintTarget = memoNote
                } else {
                    viewModel.openMemo(memoNote)
                }
            },
            onTogglePinned = viewModel::toggleMemoPinned,
            onLoadMore = viewModel::loadMoreMemoNotes,
        )
    }
}

@Suppress("DEPRECATION")
private fun memoFingerprintUnavailableReason(context: Context): String? {
    val manager = context.getSystemService(FingerprintManager::class.java)
    return when {
        !context.packageManager.hasSystemFeature(PackageManager.FEATURE_FINGERPRINT) ||
            manager == null || !manager.isHardwareDetected -> "지문 인식을 지원하지 않아 잠금 메모를 사용할 수 없습니다."
        !manager.hasEnrolledFingerprints() -> "기기 설정에서 지문을 등록해 주세요."
        else -> null
    }
}

@Suppress("DEPRECATION")
private fun authenticateMemoFingerprint(
    context: Context,
    signal: CancellationSignal,
    onSuccess: () -> Unit,
    onError: (String) -> Unit,
) {
    try {
        val unavailableReason = memoFingerprintUnavailableReason(context)
        if (unavailableReason != null) {
            onError(unavailableReason)
            return
        }
        val manager = context.getSystemService(FingerprintManager::class.java)
        if (manager == null) {
            onError("지문 인증을 시작할 수 없습니다. 기기 설정을 확인해 주세요.")
            return
        }
        manager.authenticate(null, signal, 0, object : FingerprintManager.AuthenticationCallback() {
            override fun onAuthenticationSucceeded(result: FingerprintManager.AuthenticationResult) {
                onSuccess()
            }

            override fun onAuthenticationFailed() {
                onError("지문이 일치하지 않습니다. 센서에 다시 손가락을 대 주세요.")
            }

            override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                if (errorCode != FingerprintManager.FINGERPRINT_ERROR_CANCELED) {
                    onError("지문 인증에 실패했습니다: $errString")
                }
            }

            override fun onAuthenticationHelp(helpCode: Int, helpString: CharSequence) {
                onError(helpString.toString())
            }
        }, null)
    } catch (error: Exception) {
        android.util.Log.e("MemoFingerprint", "지문 인증 시작 실패", error)
        onError("지문 인증을 시작할 수 없습니다. 기기 설정을 확인해 주세요.")
    }
}

@Composable
private fun MemoListScreen(
    uiState: MemoUiState,
    onSearchQueryChange: (String) -> Unit,
    onNewMemo: () -> Unit,
    onOpenMemo: (MemoNoteEntity) -> Unit,
    onTogglePinned: (MemoNoteEntity) -> Unit,
    onLoadMore: () -> Unit,
) {
    AppScreen(floatingAction = {
        AppFloatingActionButton(label = "새 메모", onClick = onNewMemo)
    }) {
        item {
            AppHeroCard(
                title = "메모",
            )
        }
        item {
            AppSearchBar(uiState.searchQuery, onSearchQueryChange, "제목 또는 내용 검색")
        }
        uiState.statusMessage?.let { message ->
            item { AppStatusText(message) }
        }
        if (uiState.memoNotes.isEmpty()) {
            item { AppEmptyCard(if (uiState.searchQuery.isBlank()) "저장된 메모가 없습니다." else "검색 결과가 없습니다.") }
        } else {
            itemsIndexed(uiState.memoNotes, key = { _, memoNote -> memoNote.id }) { index, memoNote ->
                if (index == 0 || uiState.memoNotes[index - 1].isPinned != memoNote.isPinned) {
                    AppSectionHeader(if (memoNote.isPinned) "고정 메모" else "일반 메모")
                }
                if (index == uiState.memoNotes.lastIndex && uiState.canLoadMore) {
                    LaunchedEffect(memoNote.id, uiState.visibleLimit, uiState.searchQuery) {
                        onLoadMore()
                    }
                }
                MemoListCard(memoNote = memoNote, onClick = { onOpenMemo(memoNote) }, onTogglePinned = { onTogglePinned(memoNote) })
            }
        }
    }
}

@Composable
private fun MemoDetailScreen(viewModel: MemoViewModel, uiState: MemoUiState) {
    BackHandler(onBack = viewModel::showList)

    AppScreen(bottomBar = {
        AppButtonRow(
            primaryText = "수정",
            onPrimaryClick = viewModel::editCurrentMemo,
            secondaryText = "목록",
            onSecondaryClick = viewModel::showList,
        )
    }) {
        item {
            AppHeroCard(
                title = uiState.title.ifBlank { "제목 없음" },
                description = if (uiState.isLocked) "잠금 메모" else null,
            )
        }
        item {
            if (uiState.content.isBlank()) {
                AppSupportText("내용 없음")
            } else {
                AppMarkdownText(uiState.content)
            }
        }
    }
}

@Composable
private fun MemoEditorScreen(viewModel: MemoViewModel, uiState: MemoUiState) {
    val context = LocalContext.current
    // 본문 초안은 기존 ViewModel에 유지하고 잠금 메모 내용을 saved instance state에 추가하지 않는다.
    var body by remember(uiState.selectedMemoId) { mutableStateOf(TextFieldValue(viewModel.currentContent())) }
    LaunchedEffect(uiState.content) {
        // 이전 Flow 방출이 방금 입력한 본문과 커서 위치를 덮어쓰지 않도록 실제 초안만 반영한다.
        if (uiState.content == viewModel.currentContent() && body.text != uiState.content) {
            body = TextFieldValue(uiState.content)
        }
    }
    val guard = LocalAppNavigationGuard.current
    SideEffect {
        guard.hasUnsavedChanges = viewModel.hasUnsavedChanges()
        guard.onDiscardChanges = viewModel::showList
    }
    DisposableEffect(guard) { onDispose {
        guard.hasUnsavedChanges = false
        guard.onDiscardChanges = null
    } }
    BackHandler { guard.navigate(viewModel::showList) }
    var lockMessage by remember { mutableStateOf<String?>(null) }
    var speechStatusMessage by remember { mutableStateOf<String?>(null) }
    var deleteConfirmation by remember { mutableStateOf(false) }

    if (deleteConfirmation) {
        AppConfirmDialog(
            title = "메모를 삭제할까요?",
            message = uiState.title.ifBlank { "제목 없음" },
            confirmText = "삭제",
            destructive = true,
            onConfirm = {
                deleteConfirmation = false
                viewModel.deleteMemo()
            },
            onDismiss = { deleteConfirmation = false },
        )
    }

    AppScreen(bottomBar = {
        AppButtonRow(
            primaryText = "저장",
            onPrimaryClick = viewModel::saveMemo,
            secondaryText = "목록",
            onSecondaryClick = { guard.navigate(viewModel::showList) },
        )
    }) {
        item {
            AppHeroCard(
                title = if (uiState.selectedMemoId == null) "메모 작성" else "메모 수정",
            )
        }
        item {
            AppSectionCard {
                AppTextField(
                    value = uiState.title,
                    onValueChange = viewModel::updateTitle,
                    label = "제목",
                    singleLine = true,
                )
                AppMarkdownEditor(
                    value = body,
                    onValueChange = { value ->
                        body = value
                        viewModel.updateContent(value.text)
                    },
                    label = "내용",
                    trailingContent = {
                        AppVoiceInputButton(
                            onRecognizedText = { recognized ->
                                val text = recognized.trim()
                                if (text.isNotEmpty()) {
                                    val updated = when {
                                        body.text.isBlank() -> text
                                        body.text.endsWith("\n") -> body.text + text
                                        else -> body.text + "\n" + text
                                    }
                                    body = TextFieldValue(updated, TextRange(updated.length))
                                    viewModel.updateContent(updated)
                                }
                            },
                            onStatusMessage = { speechStatusMessage = it },
                        )
                    },
                    supportingText = speechStatusMessage,
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = uiState.isLocked, onCheckedChange = { locked ->
                        lockMessage = if (locked) memoFingerprintUnavailableReason(context) else null
                        if (lockMessage == null) viewModel.updateLocked(locked)
                    })
                    Text("잠금", color = MaterialTheme.colorScheme.onSurface)
                }
                AppSupportText("잠금 메모는 등록된 지문으로만 열 수 있습니다. 비밀번호는 사용하지 않습니다.")
                lockMessage?.let { AppStatusText(it) }
                if (uiState.selectedMemoId != null) {
                    TextButton(onClick = { deleteConfirmation = true }) {
                        Text("메모 삭제", color = MaterialTheme.colorScheme.error)
                    }
                }
                uiState.statusMessage?.let { message ->
                    AppStatusText(message)
                }
            }
        }
    }
}

@Composable
private fun MemoListCard(memoNote: MemoNoteEntity, onClick: () -> Unit, onTogglePinned: () -> Unit) {
    val preview = if (memoNote.isLocked) {
        "잠금 해제 후 내용을 볼 수 있습니다."
    } else {
        memoNote.content.lineSequence().firstOrNull().orEmpty().ifBlank { "내용 없음" }
    }
    AppListItem(
        title = memoNote.title.ifBlank { "제목 없음" },
        onClick = onClick,
        leadingContent = if (memoNote.isLocked) { { MemoLockIcon() } } else null,
        supportingContent = {
            Text(preview, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2)
            AppSupportText(memoNote.updatedAt.format(MemoDateFormat))
        },
        trailingContent = {
            if (memoNote.isPinned) {
                AppIconButton(
                    icon = R.drawable.ic_push_pin,
                    label = "상단 고정 해제",
                    onClick = onTogglePinned,
                    tint = MaterialTheme.colorScheme.primary,
                )
            } else {
                TextButton(onClick = onTogglePinned) {
                    Text("고정", color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        },
    )
    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
}

private val MemoDateFormat = DateTimeFormatter.ofPattern("M월 d일 HH:mm")

@Composable
private fun MemoLockIcon() {
    val color = MaterialTheme.colorScheme.onSurfaceVariant
    Canvas(Modifier.size(20.dp).semantics { contentDescription = "잠금 메모" }) {
        val stroke = Stroke(1.6.dp.toPx())
        drawArc(color, 180f, 180f, useCenter = false,
            topLeft = Offset(size.width * 0.29f, size.height * 0.11f),
            size = Size(size.width * 0.42f, size.height * 0.48f), style = stroke)
        drawRoundRect(color, topLeft = Offset(size.width * 0.18f, size.height * 0.36f),
            size = Size(size.width * 0.64f, size.height * 0.52f),
            cornerRadius = CornerRadius(2.dp.toPx()), style = stroke)
    }
}
