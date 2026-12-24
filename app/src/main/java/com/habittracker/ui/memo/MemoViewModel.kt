package com.habittracker.ui.memo

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.habittracker.data.local.entity.MemoNoteEntity
import com.habittracker.data.repository.HabitRepository
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.FlowPreview
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.debounce
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

private const val memoPageSize = 10
private const val memoSearchDebounceMillis = 300L

/** 저장된 메모 조회와 편집을 구분한다. */
enum class MemoScreenMode {
    LIST,
    DETAIL,
    EDITOR,
}

private data class MemoEditorState(
    val memoId: Long?,
    val title: String,
    val content: String,
    val isLocked: Boolean,
)

private data class MemoListState(
    val memoNotes: List<MemoNoteEntity>,
    val searchQuery: String,
    val visibleLimit: Int,
)

@OptIn(ExperimentalCoroutinesApi::class, FlowPreview::class)
class MemoViewModel(
    private val repository: HabitRepository,
) : ViewModel() {
    private val selectedMemoId = MutableStateFlow<Long?>(null)
    private val title = MutableStateFlow("")
    private val content = MutableStateFlow("")
    private val isLocked = MutableStateFlow(false)
    private val statusMessage = MutableStateFlow<String?>(null)
    private val screenMode = MutableStateFlow(MemoScreenMode.LIST)
    private val searchQuery = MutableStateFlow("")
    private val visibleLimit = MutableStateFlow(memoPageSize)
    private var initialEditor = MemoEditorState(null, "", "", false)

    fun currentContent(): String = content.value

    fun hasUnsavedChanges(): Boolean = initialEditor != MemoEditorState(
        selectedMemoId.value, title.value, content.value, isLocked.value,
    )

    private val memoNotesFlow = combine(searchQuery, visibleLimit) { query, limit -> query to limit }
        .debounce(memoSearchDebounceMillis)
        .distinctUntilChanged()
        .flatMapLatest { (query, limit) ->
            if (query.isBlank()) {
                repository.observeMemoNotes(limit)
            } else {
                repository.observeMemoNotesByQuery(query, limit)
            }
        }

    private val editorState = combine(
        selectedMemoId,
        title,
        content,
        isLocked,
    ) { memoId, title, content, isLocked ->
        MemoEditorState(memoId, title, content, isLocked)
    }

    private val listState = combine(
        memoNotesFlow,
        searchQuery,
        visibleLimit,
    ) { memoNotes, query, limit ->
        MemoListState(memoNotes, query, limit)
    }

    // 작은 상태 묶음을 다시 합치면 인덱스 접근과 `as` 강제 형변환 없이 UI 상태를 만들 수 있다.
    val uiState: StateFlow<MemoUiState> = combine(
        editorState,
        listState,
        statusMessage,
        screenMode,
    ) { editor, list, message, mode ->
        MemoUiState(
            memoNotes = list.memoNotes,
            selectedMemoId = editor.memoId,
            title = editor.title,
            content = editor.content,
            isLocked = editor.isLocked,
            statusMessage = message,
            screenMode = mode,
            searchQuery = list.searchQuery,
            visibleLimit = list.visibleLimit,
            canLoadMore = list.memoNotes.size >= list.visibleLimit,
        )
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = MemoUiState(),
    )

    fun updateTitle(value: String) {
        title.value = value
    }

    fun updateContent(value: String) {
        content.value = value
    }

    fun appendRecognizedContent(value: String) {
        val recognizedText = value.trim()
        if (recognizedText.isEmpty()) return
        content.value = when {
            content.value.isBlank() -> recognizedText
            content.value.endsWith("\n") -> content.value + recognizedText
            else -> content.value + "\n" + recognizedText
        }
    }

    fun updateLocked(value: Boolean) {
        isLocked.value = value
    }

    fun updateSearchQuery(value: String) {
        searchQuery.value = value
        visibleLimit.value = memoPageSize
    }

    fun loadMoreMemoNotes() {
        val currentState = uiState.value
        if (!currentState.canLoadMore) return
        visibleLimit.value = visibleLimit.value + memoPageSize
    }

    fun showList() {
        screenMode.value = MemoScreenMode.LIST
        statusMessage.value = null
    }

    private var menuEntryInitialized = false

    fun initializeNewEntry() {
        if (menuEntryInitialized) return
        menuEntryInitialized = true
        startNewMemo()
    }

    fun startNewMemo() {
        resetEditor()
        statusMessage.value = null
        screenMode.value = MemoScreenMode.EDITOR
    }

    fun openMemo(memoNote: MemoNoteEntity) {
        if (memoNote.isLocked) return
        openMemoDetail(memoNote)
    }

    private fun openMemoDetail(memoNote: MemoNoteEntity) {
        initialEditor = MemoEditorState(memoNote.id, memoNote.title, memoNote.content, memoNote.isLocked)
        selectedMemoId.value = memoNote.id
        title.value = memoNote.title
        content.value = memoNote.content
        isLocked.value = memoNote.isLocked
        statusMessage.value = null
        screenMode.value = MemoScreenMode.DETAIL
    }

    fun editCurrentMemo() {
        if (screenMode.value != MemoScreenMode.DETAIL || selectedMemoId.value == null) return
        screenMode.value = MemoScreenMode.EDITOR
    }

    fun unlockMemoWithBiometric(memoId: Long) {
        viewModelScope.launch {
            try {
                val memoNote = repository.getMemoNote(memoId)
                if (memoNote == null || !memoNote.isLocked) {
                    statusMessage.value = "잠금 메모 $memoId 를 찾을 수 없습니다."
                } else {
                    openMemoDetail(memoNote)
                    statusMessage.value = "지문으로 잠금 메모를 열었습니다."
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                statusMessage.value = error.message ?: "잠금 메모 $memoId 를 열지 못했습니다."
            }
        }
    }

    fun toggleMemoPinned(memoNote: MemoNoteEntity) {
        viewModelScope.launch {
            runCatching {
                repository.updateMemoPinned(memoId = memoNote.id, isPinned = !memoNote.isPinned)
            }.onSuccess {
                statusMessage.value = if (memoNote.isPinned) {
                    "메모 고정을 해제했습니다."
                } else {
                    "메모를 상단에 고정했습니다."
                }
            }.onFailure { error ->
                statusMessage.value = error.message ?: "메모 고정 변경에 실패했습니다."
            }
        }
    }

    fun saveMemo() {
        viewModelScope.launch {
            val lockedSnapshot = isLocked.value
            runCatching {
                repository.saveMemoNote(
                    memoId = selectedMemoId.value,
                    title = title.value,
                    content = content.value,
                    isLocked = lockedSnapshot,
                )
            }.onSuccess {
                resetEditor()
                screenMode.value = MemoScreenMode.LIST
                statusMessage.value = if (lockedSnapshot) {
                    "잠금 메모가 저장되었습니다."
                } else {
                    "메모가 저장되었습니다."
                }
            }.onFailure { error ->
                statusMessage.value = error.message ?: "메모 저장에 실패했습니다."
            }
        }
    }

    fun deleteMemo() {
        val memoId = selectedMemoId.value ?: return
        viewModelScope.launch {
            runCatching {
                repository.deleteMemoNote(memoId)
            }.onSuccess {
                resetEditor()
                screenMode.value = MemoScreenMode.LIST
                statusMessage.value = "메모를 삭제했습니다."
            }.onFailure { error ->
                statusMessage.value = error.message ?: "메모 삭제에 실패했습니다."
            }
        }
    }

    fun clearStatusMessage() {
        statusMessage.value = null
    }

    private fun resetEditor() {
        initialEditor = MemoEditorState(null, "", "", false)
        selectedMemoId.value = null
        title.value = ""
        content.value = ""
        isLocked.value = false
    }
}

data class MemoUiState(
    val memoNotes: List<MemoNoteEntity> = emptyList(),
    val selectedMemoId: Long? = null,
    val title: String = "",
    val content: String = "",
    val isLocked: Boolean = false,
    val statusMessage: String? = null,
    val screenMode: MemoScreenMode = MemoScreenMode.LIST,
    val searchQuery: String = "",
    val visibleLimit: Int = memoPageSize,
    val canLoadMore: Boolean = false,
)
