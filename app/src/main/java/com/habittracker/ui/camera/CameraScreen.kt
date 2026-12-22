package com.habittracker.ui.camera

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.view.OrientationEventListener
import android.view.Surface
import android.view.SurfaceHolder
import android.view.SurfaceView
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.LocalIndication
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.gestures.rememberTransformableState
import androidx.compose.foundation.gestures.transformable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.PressInteraction
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.paneTitle
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LifecycleResumeEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.R
import com.habittracker.ui.components.AppActionNotice
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppPrimaryButton
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSpacing
import java.util.Locale
import kotlin.math.roundToInt
import kotlinx.coroutines.flow.collect

@Composable
internal fun CameraScreen() {
    val context = LocalContext.current
    val cameraLocation = remember(context.applicationContext) { CameraLocation(context.applicationContext) }
    var cameraGranted by remember { mutableStateOf(context.hasPermission(Manifest.permission.CAMERA)) }
    var storageGranted by remember { mutableStateOf(context.canSavePhotos()) }
    var locationGranted by remember { mutableStateOf(cameraLocation.hasPermission()) }
    var permissionRequested by rememberSaveable { mutableStateOf(false) }
    var storageDenied by rememberSaveable { mutableStateOf(false) }
    var locationPermissionRequested by rememberSaveable { mutableStateOf(false) }
    val cameraPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        permissionRequested = true
        cameraGranted = it
    }
    val storagePermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        storageGranted = it
        storageDenied = !it
    }
    val locationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
        locationPermissionRequested = true
        locationGranted = cameraLocation.hasPermission()
    }
    LifecycleResumeEffect(context) {
        cameraGranted = context.hasPermission(Manifest.permission.CAMERA)
        storageGranted = context.canSavePhotos()
        locationGranted = cameraLocation.hasPermission()
        onPauseOrDispose {}
    }

    if (!cameraGranted) {
        AppScreen(modifier = Modifier.semantics { paneTitle = "카메라" }) {
            item { Text("사진을 찍으려면 카메라 접근 권한이 필요해요.") }
            item {
                AppPrimaryButton(
                    text = "카메라 권한 허용",
                    onClick = { cameraPermission.launch(Manifest.permission.CAMERA) },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            if (permissionRequested) {
                item { AppSecondaryButton(text = "앱 설정 열기", onClick = { context.openAppSettings() }) }
            }
        }
        return
    }

    var light by rememberSaveable { mutableStateOf(CameraLight.AUTO) }
    var subject by rememberSaveable { mutableStateOf(CameraSubject.AUTO) }
    var zoom by rememberSaveable { mutableFloatStateOf(1f) }
    var retry by remember { mutableIntStateOf(0) }
    key(retry) {
        CameraViewfinder(
            light = light,
            onLightChange = { light = it },
            subject = subject,
            onSubjectChange = { subject = it },
            zoom = zoom,
            onAdjustZoom = { adjust, range -> zoom = adjust(zoom).coerceIn(range) },
            cameraLocation = cameraLocation,
            locationGranted = locationGranted,
            locationPermissionLabel = if (locationPermissionRequested) "위치 권한 설정" else "사진 위치 저장 켜기",
            onRequestLocation = {
                if (locationPermissionRequested) {
                    context.openAppSettings()
                } else {
                    locationPermission.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION))
                }
            },
            storageGranted = storageGranted,
            storageDenied = storageDenied,
            onRequestStorage = { storagePermission.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE) },
            onRetry = { retry++ },
        )
    }
}

@Composable
private fun CameraViewfinder(
    light: CameraLight,
    onLightChange: (CameraLight) -> Unit,
    subject: CameraSubject,
    onSubjectChange: (CameraSubject) -> Unit,
    zoom: Float,
    onAdjustZoom: ((Float) -> Float, ClosedFloatingPointRange<Float>) -> Unit,
    cameraLocation: CameraLocation,
    locationGranted: Boolean,
    locationPermissionLabel: String,
    onRequestLocation: () -> Unit,
    storageGranted: Boolean,
    storageDenied: Boolean,
    onRequestStorage: () -> Unit,
    onRetry: () -> Unit,
) {
    val context = LocalContext.current
    val view = LocalView.current
    val orientation = remember(context) { CameraOrientation(context) }
    val controller = remember(context.applicationContext, cameraLocation, orientation) {
        CameraCaptureController(context.applicationContext, cameraLocation::snapshot, orientation::displayDegrees)
    }
    val state by controller.state.collectAsStateWithLifecycle()
    val preview = state.preview
    val currentZoom = preview?.zoomRange?.let { range ->
        if (zoom <= range.start || zoom >= range.endInclusive) {
            zoom.coerceIn(range)
        } else {
            ((zoom * 10).roundToInt() / 10f).coerceIn(range)
        }
    } ?: 1f
    val settings = CameraSettings(CameraPreset(light, subject), currentZoom)

    DisposableEffect(controller) {
        controller.start(settings)
        onDispose { controller.dispose() }
    }
    LifecycleResumeEffect(controller, orientation) {
        if (orientation.canDetectOrientation()) orientation.enable()
        controller.setActive(true)
        onPauseOrDispose {
            orientation.disable()
            controller.setActive(false)
        }
    }
    LifecycleResumeEffect(cameraLocation, locationGranted) {
        if (locationGranted) cameraLocation.start()
        onPauseOrDispose { cameraLocation.stop() }
    }
    LaunchedEffect(controller, settings) { controller.setSettings(settings) }
    state.notice?.let { notice ->
        key(notice) { AppActionNotice(notice.message) { controller.dismissNotice(notice) } }
    }

    val error = state.error
    AppScreen(
        modifier = Modifier.semantics { paneTitle = "카메라" },
        bottomBar = if (preview != null && error == null) {
            {
                Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        CameraChoice(
                            title = "빛·날씨",
                            options = CameraLight.entries,
                            current = light,
                            label = {
                                if (it == CameraLight.AUTO && state.automaticLight != CameraLight.AUTO) {
                                    "자동 · ${state.automaticLight.label}"
                                } else it.label
                            },
                            onSelect = onLightChange,
                            modifier = Modifier.weight(1f),
                        )
                        CameraShutter(
                            state = state,
                            isReady = state.readySettings == settings,
                            storageGranted = storageGranted,
                            onCapture = { continuous ->
                                if (!storageGranted) {
                                    onRequestStorage()
                                } else {
                                    controller.capture(
                                        settings,
                                        orientation.displayDegrees ?: view.display.rotationDegrees(),
                                        continuous,
                                    )
                                }
                            },
                            onStopContinuous = controller::stopContinuousCapture,
                        )
                        CameraChoice(
                            title = if (subject == CameraSubject.AUTO) "피사체 · ${state.automaticSubject.label}" else "피사체",
                            options = CameraSubject.entries,
                            current = subject,
                            label = { it.label },
                            onSelect = onSubjectChange,
                            modifier = Modifier.weight(1f),
                        )
                    }
                    if (!locationGranted) {
                        TextButton(onClick = onRequestLocation) { Text(locationPermissionLabel) }
                    }
                }
            }
        } else {
            null
        },
    ) {
        item {
            Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                when {
                    error != null -> {
                        AppEmptyCard(error)
                        if (state.canRetry) AppSecondaryButton(text = "다시 열기", onClick = onRetry)
                    }
                    preview == null -> AppLoadingCard("후면 카메라를 준비하고 있어요.")
                    else -> {
                        CameraPreviewSurface(
                            preview = preview,
                            controller = controller,
                            displayDegrees = view.display.rotationDegrees(),
                            zoom = currentZoom,
                            onAdjustZoom = { onAdjustZoom(it, preview.zoomRange) },
                        )
                        if (!storageGranted && storageDenied) {
                            Text("사진을 갤러리에 저장하려면 저장 권한이 필요해요.", style = MaterialTheme.typography.bodyMedium)
                            AppSecondaryButton(text = "앱 설정 열기", onClick = { context.openAppSettings() })
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun CameraShutter(
    state: CameraState,
    isReady: Boolean,
    storageGranted: Boolean,
    onCapture: (Boolean) -> Unit,
    onStopContinuous: () -> Unit,
) {
    val interactionSource = remember { MutableInteractionSource() }
    val stopContinuous by rememberUpdatedState(onStopContinuous)
    LaunchedEffect(interactionSource) {
        interactionSource.interactions.collect { press ->
            if (press is PressInteraction.Release || press is PressInteraction.Cancel) stopContinuous()
        }
    }
    val count = state.continuousSavedCount
    val enabled = count != null || (isReady && !state.isCapturing)
    val label = when {
        count != null -> "연속 촬영 중, 저장한 사진 ${count}장"
        state.isCapturing -> "촬영 중"
        !storageGranted -> "사진 저장 권한 허용"
        !isReady -> "카메라 준비 중"
        else -> "사진 찍기"
    }
    val colors = MaterialTheme.colorScheme
    val background = if (enabled) colors.primary else colors.surfaceVariant
    val foreground = if (enabled) colors.onPrimary else colors.onSurfaceVariant
    Box(
        modifier = Modifier.size(60.dp)
            .clip(CircleShape)
            .background(background)
            .semantics { contentDescription = label }
            .combinedClickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                enabled = enabled,
                role = Role.Button,
                onClickLabel = if (count == null) label else "연속 촬영 중지",
                onLongClickLabel = "연속 촬영 시작",
                onLongClick = { if (count == null) onCapture(true) },
                onClick = { if (count == null) onCapture(false) else onStopContinuous() },
            ),
        contentAlignment = Alignment.Center,
    ) {
        when {
            count != null -> Text(
                count.toString(),
                modifier = Modifier.clearAndSetSemantics {},
                color = foreground,
                style = MaterialTheme.typography.titleMedium,
            )
            state.isCapturing -> CircularProgressIndicator(
                modifier = Modifier.size(22.dp),
                color = foreground,
                strokeWidth = 2.dp,
            )
            else -> Icon(
                painterResource(R.drawable.ic_category_camera),
                contentDescription = null,
                modifier = Modifier.size(32.dp),
                tint = foreground,
            )
        }
    }
}

@Composable
private fun <T> CameraChoice(
    title: String,
    options: List<T>,
    current: T,
    label: (T) -> String,
    onSelect: (T) -> Unit,
    modifier: Modifier = Modifier,
) {
    var expanded by remember { mutableStateOf(false) }
    Box(modifier) {
        Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(title, style = MaterialTheme.typography.labelSmall)
            AppSecondaryButton(
                text = "${label(current)} ▾",
                onClick = { expanded = true },
                modifier = Modifier.fillMaxWidth(),
                compact = true,
            )
        }
        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            options.forEach { option ->
                DropdownMenuItem(
                    text = {
                        Text(
                            label(option),
                            color = if (option == current) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                        )
                    },
                    onClick = {
                        expanded = false
                        onSelect(option)
                    },
                    modifier = Modifier.semantics { selected = option == current },
                )
            }
        }
    }
}

@Composable
private fun CameraPreviewSurface(
    preview: CameraPreview,
    controller: CameraCaptureController,
    displayDegrees: Int,
    zoom: Float,
    onAdjustZoom: ((Float) -> Float) -> Unit,
) {
    val screenHeight = LocalConfiguration.current.screenHeightDp.dp
    val ratio = if (preview.rotationFor(displayDegrees) % 180 == 0) {
        preview.size.width.toFloat() / preview.size.height
    } else {
        preview.size.height.toFloat() / preview.size.width
    }
    val adjustZoom by rememberUpdatedState(onAdjustZoom)
    val minZoom = preview.zoomRange.start
    val maxZoom = preview.zoomRange.endInclusive
    val canZoom = minZoom < maxZoom
    val transform = rememberTransformableState { factor, _, _ ->
        if (factor != 1f) adjustZoom { it * factor }
    }
    BoxWithConstraints(modifier = Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
        val height = (screenHeight * 0.60f).coerceIn(120.dp, 560.dp)
        Box(
            modifier = Modifier.width(minOf(maxWidth, height * ratio))
                .aspectRatio(ratio)
                .background(MaterialTheme.colorScheme.surfaceVariant)
                .transformable(state = transform, canPan = { false }, enabled = canZoom),
        ) {
            AndroidView(
                modifier = Modifier.matchParentSize().semantics { contentDescription = "후면 카메라 미리보기" },
                factory = { context ->
                    SurfaceView(context).apply {
                        holder.setFixedSize(preview.size.width, preview.size.height)
                        holder.addCallback(object : SurfaceHolder.Callback {
                            override fun surfaceCreated(holder: SurfaceHolder) = Unit

                            override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
                                if (width == preview.size.width && height == preview.size.height) {
                                    controller.setSurface(holder.surface)
                                }
                            }

                            override fun surfaceDestroyed(holder: SurfaceHolder) {
                                controller.setSurface(null)
                            }
                        })
                    }
                },
                onRelease = { controller.setSurface(null) },
                update = {},
            )
            if (canZoom) {
                Row(
                    modifier = Modifier.align(Alignment.BottomCenter)
                        .padding(AppSpacing.xs)
                        .background(MaterialTheme.colorScheme.surface, MaterialTheme.shapes.extraLarge),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconButton(
                        onClick = { adjustZoom { if (it > 1f) maxOf(1f, it - 0.5f) else it - 0.5f } },
                        enabled = zoom > minZoom,
                    ) {
                        Text("−", Modifier.clearAndSetSemantics { contentDescription = "줌 줄이기" })
                    }
                    val label = if (zoom % 1f == 0f) "${zoom.toInt()}×" else String.format(Locale.getDefault(), "%.1f×", zoom)
                    Text(label, style = MaterialTheme.typography.labelLarge)
                    IconButton(
                        onClick = { adjustZoom { if (it < 1f) minOf(1f, it + 0.5f) else it + 0.5f } },
                        enabled = zoom < maxZoom,
                    ) {
                        Text("+", Modifier.clearAndSetSemantics { contentDescription = "줌 늘리기" })
                    }
                }
            }
        }
    }
}

private fun Context.hasPermission(permission: String): Boolean =
    ContextCompat.checkSelfPermission(this, permission) == PackageManager.PERMISSION_GRANTED

private fun Context.canSavePhotos(): Boolean =
    Build.VERSION.SDK_INT >= 29 || hasPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE)

private fun Context.openAppSettings() {
    startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))
}

private fun android.view.Display?.rotationDegrees(): Int = when (this?.rotation) {
    Surface.ROTATION_90 -> 90
    Surface.ROTATION_180 -> 180
    Surface.ROTATION_270 -> 270
    else -> 0
}

private class CameraOrientation(context: Context) : OrientationEventListener(context) {
    @Volatile
    var displayDegrees: Int? = null
        private set

    override fun onOrientationChanged(orientation: Int) {
        if (orientation == ORIENTATION_UNKNOWN) return
        val clockwise = (orientation + 45) / 90 * 90
        displayDegrees = (360 - clockwise) % 360
    }
}
