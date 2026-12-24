package com.habittracker.ui.components

import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.widget.HorizontalScrollView
import android.widget.TableLayout
import android.widget.TableRow
import android.widget.TextView
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import io.noties.markwon.AbstractMarkwonPlugin
import io.noties.markwon.Markwon
import io.noties.markwon.SoftBreakAddsNewLinePlugin
import io.noties.markwon.core.MarkwonTheme
import io.noties.markwon.ext.strikethrough.StrikethroughPlugin
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private enum class NoteFormat(val label: String, val description: String) {
    BOLD("B", "굵게"), ITALIC("I", "기울임"), STRIKE("S", "취소선"),
    INLINE_CODE("</>", "인라인 코드"), CODE_BLOCK("코드 블록", "코드 블록"),
    BULLETS("• 목록", "글머리 목록"), NUMBERED("1. 목록", "번호 목록"),
}

/** 일반 문자열 저장과 기존 첨부 토큰을 유지하기 위해 편집 원문은 변환하지 않는다. */
@Composable
fun AppMarkdownEditor(
    value: TextFieldValue,
    onValueChange: (TextFieldValue) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    trailingContent: (@Composable () -> Unit)? = null,
    supportingText: String? = null,
    previewContent: (@Composable (String) -> Unit)? = null,
) {
    var preview by rememberSaveable { mutableStateOf(false) }
    val focusRequester = remember { FocusRequester() }
    Column(modifier = modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
            TextButton(onClick = { preview = !preview }) { Text(if (preview) "편집" else "미리보기") }
        }
        if (preview) {
            if (value.text.isBlank()) {
                AppSupportText("아직 작성한 내용이 없습니다.")
            } else if (previewContent != null) {
                previewContent(value.text)
            } else {
                AppMarkdownText(value.text)
            }
        } else {
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(AppSpacing.xxs),
            ) {
                NoteFormat.entries.forEach { format ->
                    TextButton(
                        onClick = {
                            onValueChange(applyNoteFormat(value, format))
                            focusRequester.requestFocus()
                        },
                        modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp)
                            .semantics { contentDescription = format.description },
                    ) {
                        Text(
                            format.label,
                            fontWeight = if (format == NoteFormat.BOLD) FontWeight.Bold else FontWeight.Normal,
                            fontStyle = if (format == NoteFormat.ITALIC) FontStyle.Italic else FontStyle.Normal,
                            textDecoration = if (format == NoteFormat.STRIKE) TextDecoration.LineThrough else TextDecoration.None,
                            fontFamily = if (format == NoteFormat.INLINE_CODE) FontFamily.Monospace else FontFamily.Default,
                        )
                    }
                }
            }
            AppOutlinedTextField(
                value = value,
                onValueChange = onValueChange,
                modifier = Modifier.fillMaxWidth().focusRequester(focusRequester),
                label = { Text(label) },
                minLines = 10,
                trailingIcon = trailingContent,
                supportingText = supportingText?.let { message -> { Text(message) } },
            )
        }
    }
}

private fun applyNoteFormat(value: TextFieldValue, format: NoteFormat): TextFieldValue = when (format) {
    NoteFormat.BOLD -> wrapSelection(value, "**")
    NoteFormat.ITALIC -> wrapSelection(value, "*")
    NoteFormat.STRIKE -> wrapSelection(value, "~~")
    NoteFormat.INLINE_CODE -> wrapSelection(value, "`")
    NoteFormat.CODE_BLOCK -> insertCodeBlock(value)
    NoteFormat.BULLETS -> prefixLines(value, numbered = false)
    NoteFormat.NUMBERED -> prefixLines(value, numbered = true)
}

private fun wrapSelection(value: TextFieldValue, marker: String): TextFieldValue {
    val start = value.selection.min
    val end = value.selection.max
    val text = value.text
    if (start >= marker.length && end + marker.length <= text.length &&
        text.substring(start - marker.length, start) == marker && text.substring(end, end + marker.length) == marker
    ) {
        return TextFieldValue(
            text.replaceRange(start - marker.length, end + marker.length, text.substring(start, end)),
            TextRange(start - marker.length, end - marker.length),
        )
    }
    val selected = text.substring(start, end)
    if (selected.length >= 2 * marker.length && selected.startsWith(marker) && selected.endsWith(marker)) {
        val unwrapped = selected.removePrefix(marker).removeSuffix(marker)
        return TextFieldValue(text.replaceRange(start, end, unwrapped), TextRange(start, start + unwrapped.length))
    }
    val delimiter = if (marker == "`") {
        "`".repeat((Regex("`+").findAll(selected).maxOfOrNull { it.value.length } ?: 0) + 1)
    } else marker
    val padding = if (marker == "`" && (selected.startsWith('`') || selected.endsWith('`'))) " " else ""
    val replacement = delimiter + padding + selected + padding + delimiter
    val innerStart = start + delimiter.length + padding.length
    return TextFieldValue(text.replaceRange(start, end, replacement), TextRange(innerStart, innerStart + selected.length))
}

private fun insertCodeBlock(value: TextFieldValue): TextFieldValue {
    val start = value.selection.min
    val end = value.selection.max
    val selected = value.text.substring(start, end)
    val fence = "`".repeat(maxOf(3, (Regex("`+").findAll(selected).maxOfOrNull { it.value.length } ?: 0) + 1))
    val prefix = (if (start > 0 && value.text[start - 1] != '\n') "\n" else "") + fence + "\n"
    val suffix = "\n$fence" + if (end == value.text.length || value.text[end] != '\n') "\n" else ""
    val innerStart = start + prefix.length
    return TextFieldValue(value.text.replaceRange(start, end, prefix + selected + suffix), TextRange(innerStart, innerStart + selected.length))
}

private fun prefixLines(value: TextFieldValue, numbered: Boolean): TextFieldValue {
    val start = value.selection.min
    val end = value.selection.max
    val lineStart = value.text.lastIndexOf('\n', start - 1) + 1
    val lineEnd = value.text.indexOf('\n', if (end > start && value.text[end - 1] == '\n') end - 1 else end)
        .let { if (it < 0) value.text.length else it }
    val lines = value.text.substring(lineStart, lineEnd).split('\n')
    val prefix = if (numbered) Regex("^[0-9]+\\. ") else Regex("^- ")
    val remove = lines.all { prefix.containsMatchIn(it) }
    val replacement = lines.mapIndexed { index, line ->
        if (remove) line.replaceFirst(prefix, "") else if (prefix.containsMatchIn(line)) line
        else (if (numbered) "${index + 1}. " else "- ") + line
    }.joinToString("\n")
    val selection = if (start == end) TextRange((start + replacement.length - (lineEnd - lineStart)).coerceIn(lineStart, lineStart + replacement.length))
        else TextRange(lineStart, lineStart + replacement.length)
    return TextFieldValue(value.text.replaceRange(lineStart, lineEnd, replacement), selection)
}

@Composable
private fun rememberNoteMarkdown(): Markwon {
    val context = LocalContext.current
    val foreground = MaterialTheme.colorScheme.onSurface.toArgb()
    val background = MaterialTheme.colorScheme.surfaceVariant.toArgb()
    return remember(context, foreground, background) {
        Markwon.builder(context)
            .usePlugin(SoftBreakAddsNewLinePlugin.create())
            .usePlugin(StrikethroughPlugin.create())
            .usePlugin(object : AbstractMarkwonPlugin() {
                override fun configureTheme(builder: MarkwonTheme.Builder) {
                    builder.codeTextColor(foreground).codeBackgroundColor(background)
                        .codeBlockTextColor(foreground).codeBlockBackgroundColor(background)
                }
            })
            .build()
    }
}

@Composable
fun AppMarkdownText(markdown: String, modifier: Modifier = Modifier) {
    val renderer = rememberNoteMarkdown()
    val foreground = MaterialTheme.colorScheme.onSurface.toArgb()
    val fontSize = MaterialTheme.typography.bodyLarge.fontSize.value
    key(markdown, renderer) {
        val rendered by produceState<List<NotePreviewBlock>?>(null) {
            value = withContext(Dispatchers.Default) { renderNotePreview(markdown, renderer) }
        }
        if (rendered == null) {
            AppSupportText("미리보기를 준비하고 있습니다.")
        } else {
            Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(AppSpacing.sm)) {
                rendered.orEmpty().forEach { block ->
                    when (block) {
                        is NotePreviewBlock.Markdown -> AndroidView(
                            factory = { context -> TextView(context).apply { setTextIsSelectable(true) } },
                            modifier = Modifier.fillMaxWidth(),
                            update = { view ->
                                view.setTextColor(foreground)
                                view.textSize = fontSize
                                view.text = block.text
                            },
                        )
                        is NotePreviewBlock.Table -> NotePreviewTable(block.rows)
                    }
                }
            }
        }
    }
}

private sealed interface NotePreviewBlock {
    data class Markdown(val text: CharSequence) : NotePreviewBlock
    data class Table(val rows: List<List<CharSequence>>) : NotePreviewBlock
}

private val noteCodeFence = Regex("^ {0,3}(`{3,}|~{3,})(.*)$")
private val noteTableDivider = Regex(":?-{3,}:?")

/** 붙여 넣은 표는 렌더링할 때만 구분하고 저장 원문과 코드 블록은 변경하지 않는다. */
private fun renderNotePreview(markdown: String, renderer: Markwon): List<NotePreviewBlock> {
    val lines = markdown.lines()
    val blocks = mutableListOf<NotePreviewBlock>()
    var fence: String? = null
    var textStart = 0
    var index = 0

    fun appendMarkdown(end: Int) {
        val text = lines.subList(textStart, end).joinToString("\n")
        if (text.isNotBlank()) blocks += NotePreviewBlock.Markdown(renderer.toMarkdown(text))
    }

    while (index < lines.size) {
        val line = lines[index]
        val fenceMatch = noteCodeFence.matchEntire(line)
        val activeFence = fence
        if (activeFence != null) {
            if (fenceMatch != null && fenceMatch.groupValues[1].first() == activeFence.first() &&
                fenceMatch.groupValues[1].length >= activeFence.length && fenceMatch.groupValues[2].isBlank()
            ) fence = null
            index++
            continue
        }
        if (fenceMatch != null) {
            val marker = fenceMatch.groupValues[1]
            if (marker.first() != '`' || '`' !in fenceMatch.groupValues[2]) {
                fence = marker
                index++
                continue
            }
        }

        val tabHeader = tabTableCells(line)
        val pipeHeader = if (tabHeader == null) pipeTableCells(line) else null
        val divider = if (pipeHeader != null) lines.getOrNull(index + 1)?.let(::pipeTableCells) else null
        val isMarkdownTable = pipeHeader != null && divider != null && divider.size == pipeHeader.size &&
            divider.all { noteTableDivider.matches(it) }
        val header = tabHeader ?: pipeHeader?.takeIf { isMarkdownTable }
        if (header == null) {
            index++
            continue
        }
        val firstBody = index + if (isMarkdownTable) 2 else 1
        val rows = mutableListOf(header)
        var end = firstBody
        while (end < lines.size) {
            val cells = if (isMarkdownTable) pipeTableCells(lines[end]) else tabTableCells(lines[end])
            if (cells == null || cells.size != header.size) break
            rows += cells
            end++
        }
        if (!isMarkdownTable && rows.size < 2) {
            index++
            continue
        }

        appendMarkdown(index)
        blocks += NotePreviewBlock.Table(rows.map { row ->
            row.map { cell -> if (isMarkdownTable) renderer.toMarkdown(cell) else cell }
        })
        textStart = end
        index = end
    }
    // 표가 없으면 이전과 동일하게 전체 Markdown 문서를 한 번에 렌더링한다.
    if (blocks.isEmpty()) return listOf(NotePreviewBlock.Markdown(renderer.toMarkdown(markdown)))
    appendMarkdown(lines.size)
    return blocks
}

private fun tabTableCells(line: String): List<String>? {
    // 들여쓴 Markdown 코드와 한 줄짜리 탭 문자열은 표로 해석하지 않는다.
    if ('\t' !in line || line.startsWith('\t') || line.startsWith("    ") || line.trimStart().startsWith('>')) return null
    return line.split('\t').takeIf { it.size >= 2 && it.any(String::isNotBlank) }
}

private fun pipeTableCells(line: String): List<String>? {
    if ('|' !in line || line.startsWith('\t') || line.startsWith("    ") || line.trimStart().startsWith('>')) return null
    val text = line.trim()
    val cells = mutableListOf<String>()
    var start = 0
    var escaped = false
    text.forEachIndexed { index, char ->
        if (char == '|' && !escaped) {
            cells += text.substring(start, index).trim()
            start = index + 1
        }
        escaped = char == '\\' && !escaped
    }
    if (start == 0) return null
    if (text.startsWith('|')) cells.removeAt(0)
    if (start < text.length) cells += text.substring(start).trim()
    return cells.takeIf { it.size >= 2 }
}

@Composable
private fun NotePreviewTable(rows: List<List<CharSequence>>) {
    val colors = MaterialTheme.colorScheme
    val foreground = colors.onSurface.toArgb()
    val headerBackground = colors.surfaceVariant.toArgb()
    val cellBackground = colors.surface.toArgb()
    val outline = colors.outlineVariant.toArgb()
    val fontSize = MaterialTheme.typography.bodyMedium.fontSize.value
    val density = LocalDensity.current
    val horizontalPadding = with(density) { AppSpacing.compact.roundToPx() }
    val verticalPadding = with(density) { AppSpacing.xs.roundToPx() }
    val maxColumnWidth = with(density) { 280.dp.roundToPx() }

    // TableLayout은 열마다 가장 넓은 셀에 폭을 맞추므로 행별 줄바꿈에도 열 정렬이 유지된다.
    key(rows, foreground, headerBackground, cellBackground, outline, fontSize, horizontalPadding, verticalPadding, maxColumnWidth, density.fontScale) {
        AndroidView(
            modifier = Modifier.fillMaxWidth(),
            factory = { context ->
                val table = TableLayout(context)
                rows.forEachIndexed { rowIndex, values ->
                    val row = TableRow(context)
                    values.forEach { value ->
                        val cell = TextView(context).apply {
                            text = value
                            textSize = fontSize
                            setTextColor(foreground)
                            setPadding(horizontalPadding, verticalPadding, horizontalPadding, verticalPadding)
                            maxWidth = maxColumnWidth
                            gravity = Gravity.START or Gravity.CENTER_VERTICAL
                            if (rowIndex == 0) setTypeface(typeface, Typeface.BOLD)
                            setTextIsSelectable(true)
                            this.background = GradientDrawable().apply {
                                setColor(if (rowIndex == 0) headerBackground else cellBackground)
                                setStroke(1, outline)
                            }
                        }
                        row.addView(cell, TableRow.LayoutParams(WRAP_CONTENT, MATCH_PARENT))
                    }
                    table.addView(row, TableLayout.LayoutParams(WRAP_CONTENT, WRAP_CONTENT))
                }
                HorizontalScrollView(context).apply {
                    isHorizontalScrollBarEnabled = true
                    isScrollbarFadingEnabled = false
                    addView(table, WRAP_CONTENT, WRAP_CONTENT)
                }
            },
        )
    }
}
