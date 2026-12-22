package com.habittracker.ui.camera

import android.annotation.SuppressLint
import android.content.ContentValues
import android.content.Context
import android.graphics.ImageFormat
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraExtensionCharacteristics
import android.hardware.camera2.CameraExtensionSession
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureFailure
import android.hardware.camera2.CaptureRequest
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.TotalCaptureResult
import android.hardware.camera2.params.ExtensionSessionConfiguration
import android.hardware.camera2.params.MeteringRectangle
import android.hardware.camera2.params.OutputConfiguration
import android.hardware.camera2.params.SessionConfiguration
import android.media.ImageReader
import android.media.ExifInterface
import android.media.MediaScannerConnection
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.HandlerThread
import android.provider.MediaStore
import android.util.Log
import android.util.Size
import android.view.Surface
import android.view.SurfaceView
import java.io.File
import java.io.IOException
import java.io.OutputStream
import java.nio.ByteBuffer
import java.nio.channels.Channels
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale
import java.util.UUID
import java.util.concurrent.Executor
import kotlin.math.abs
import kotlin.math.roundToLong
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

internal data class CameraState(
    val preview: CameraPreview? = null,
    val readySettings: CameraSettings? = null,
    val automaticLight: CameraLight = CameraLight.AUTO,
    val automaticSubject: CameraSubject = CameraSubject.GENERAL,
    val isCapturing: Boolean = false,
    val continuousSavedCount: Int? = null,
    val error: String? = null,
    val canRetry: Boolean = true,
    val notice: PhotoNotice? = null,
)

internal class PhotoNotice(val message: String)

internal class CameraCaptureController(
    private val context: Context,
    private val readLocation: () -> PhotoLocation?,
    private val readDisplayDegrees: () -> Int?,
) {
    private val mutableState = MutableStateFlow(CameraState())
    val state = mutableState.asStateFlow()

    // 같은 스레드에서 세션·이미지를 닫아 저장 중인 JPEG 버퍼가 먼저 해제되지 않게 한다.
    private var worker: Handler? = null
    private var manager: CameraManager? = null
    private var setup: CameraSetup? = null
    private var active = false
    private var disposed = false
    private var previewSurface: Surface? = null
    private var connection: CameraConnection? = null
    private var settings = CameraSettings(CameraPreset(CameraLight.AUTO, CameraSubject.AUTO), zoom = 1f)

    fun start(initialSettings: CameraSettings) {
        val thread = HandlerThread("HabitTrackerCamera").apply { start() }
        val handler = Handler(thread.looper)
        worker = handler
        handler.post {
            settings = initialSettings
            try {
                val cameraManager = context.getSystemService(CameraManager::class.java)
                manager = cameraManager
                setup = cameraManager?.let { CameraSetup.find(it) }
                val preview = setup?.preview
                mutableState.value = if (preview == null) {
                    CameraState(error = "사용할 수 있는 후면 카메라가 없어요.", canRetry = false)
                } else {
                    CameraState(preview = preview)
                }
                reconcile()
            } catch (error: Exception) {
                reportFailure("후면 카메라 정보를 불러오지 못했어요.", error)
            }
        }
    }

    fun setActive(value: Boolean) {
        worker?.post {
            active = value
            reconcile()
        }
    }

    fun setSurface(surface: Surface?) {
        worker?.post {
            previewSurface = surface
            reconcile()
        }
    }

    fun setSettings(value: CameraSettings) {
        worker?.post {
            if (settings != value) {
                settings = value
                connection?.settingsChanged()
            }
        }
    }

    fun capture(
        expectedSettings: CameraSettings,
        displayDegrees: Int,
        continuous: Boolean = false,
    ) {
        worker?.post {
            if (active && expectedSettings == settings && mutableState.value.readySettings == settings) {
                connection?.capturePhoto(displayDegrees, continuous)
            }
        }
    }

    fun stopContinuousCapture() {
        worker?.post { connection?.stopContinuousCapture() }
    }

    fun dismissNotice(notice: PhotoNotice) {
        mutableState.update { if (it.notice === notice) it.copy(notice = null) else it }
    }

    fun dispose() {
        worker?.post {
            disposed = true
            active = false
            previewSurface = null
            reconcile()
        }
    }

    private fun reconcile() {
        val surface = previewSurface?.takeIf { active && it.isValid && mutableState.value.error == null }
        val current = connection
        if (current != null) {
            if (current.surface !== surface) current.close()
            return
        }
        val configuration = setup
        val cameraManager = manager
        val handler = worker ?: return
        if (disposed) {
            handler.looper.quitSafely()
        } else if (surface != null && configuration != null && cameraManager != null) {
            val next = CameraConnection(surface, configuration, handler)
            connection = next
            try {
                next.open(cameraManager)
            } catch (error: Exception) {
                connection = null
                reportFailure("카메라를 열지 못했어요.", error)
            }
        }
    }

    private fun reportFailure(message: String, error: Throwable) {
        Log.w("CameraCapture", message, error)
        mutableState.update {
            it.copy(error = message, readySettings = null, isCapturing = false, continuousSavedCount = null)
        }
    }

    private inner class CameraConnection(
        val surface: Surface,
        private val setup: CameraSetup,
        private val handler: Handler,
    ) : CameraDevice.StateCallback() {
        private var closed = false
        private var camera: CameraDevice? = null
        private var session: CameraCaptureSession? = null
        private var reader: ImageReader? = null
        private var ultraHdrUnavailable = false
        private var hdrSceneUnavailable = false
        private var analysisReader: ImageReader? = null
        private var sceneLight: CameraSceneLight? = null
        private val automaticLight = AutomaticCameraLight(readLocation)
        private val automaticSubject = AutomaticCameraSubject(Executor { handler.post(it) })
        private var previewSettings = settings
        private var sceneAnalysisFailed = false
        private val extensionPlans = mutableMapOf<Int, ExtensionPlan?>()
        private var extensionShot: ExtensionShot? = null
        private var previewBuilder: CaptureRequest.Builder? = null
        private var previewTag: Any? = null
        private var lastMeter: TotalCaptureResult? = null
        private val meterHistory = ArrayDeque<TotalCaptureResult>(8)
        private var photo: PendingPhoto? = null
        private var continuousCapture: ContinuousCapture? = null
        private val previewDeadline = Runnable {
            if (lastMeter == null) fail("카메라 미리보기 응답이 없어요.", IOException("Timed out waiting for preview"))
        }
        private val focusDeadline = Runnable { takeStill() }
        private val captureDeadline = Runnable {
            val shot = extensionShot
            if (shot != null) {
                shot.fallback(IOException("Extension capture timed out"), tryAlternateFormat = false)
            } else if (photo != null && (reader?.imageFormat == ImageFormat.JPEG_R || photo?.nativeSceneHdr == true)) {
                fallbackToJpeg(IOException("HDR capture timed out"))
            } else if (photo != null) {
                fail("사진 촬영 시간이 초과됐어요.", IOException("Timed out waiting for JPEG"))
            }
        }
        private val previewCallback = object : CameraCaptureSession.CaptureCallback() {
            override fun onCaptureCompleted(
                session: CameraCaptureSession,
                request: CaptureRequest,
                result: TotalCaptureResult,
            ) {
                if (closed || request.tag !== previewTag) return
                if (lastMeter == null) handler.removeCallbacks(previewDeadline)
                lastMeter = result
                if (analysisReader != null && result[CaptureResult.SENSOR_TIMESTAMP] != null) {
                    meterHistory.addLast(result)
                    if (meterHistory.size > 8) meterHistory.removeFirst()
                }
                if (photo == null && continuousCapture == null) {
                    val scene = recentScene(result)
                    val lightChanged = settings.preset.light == CameraLight.AUTO && automaticLight.update(
                        setup, result, scene, automaticSubject.outdoors, automaticSubject.indoors,
                    )
                    val subjectChanged = settings.preset.subject == CameraSubject.AUTO && automaticSubject.update(result, scene)
                    if (lightChanged || subjectChanged) {
                        val next = resolveSettings(settings)
                        // 노출이 같은 피사체 전환에서는 초점과 움직임 분석을 끊지 않는다.
                        if (!setup.hasSamePreviewExposure(next.preset, previewSettings.preset)) {
                            updatePreview()
                            return
                        }
                        previewSettings = next
                    }
                    if (lightChanged || subjectChanged || mutableState.value.readySettings != settings) {
                        mutableState.update {
                            it.copy(
                                readySettings = settings,
                                automaticLight = automaticLight.light,
                                automaticSubject = automaticSubject.subject,
                            )
                        }
                    }
                }
                val af = result[CaptureResult.CONTROL_AF_STATE]
                val pending = photo
                if (pending != null && pending.retryRegular && !pending.submitted) {
                    pending.previewFrames++
                    if (pending.previewFrames >= 3 && !result.isExposureSettling() &&
                        af != CaptureResult.CONTROL_AF_STATE_PASSIVE_SCAN
                    ) takeStill()
                    return
                }
                if (pending != null && !pending.submitted && !result.isExposureSettling() &&
                    (af == CaptureResult.CONTROL_AF_STATE_FOCUSED_LOCKED ||
                        af == CaptureResult.CONTROL_AF_STATE_NOT_FOCUSED_LOCKED)
                ) {
                    takeStill()
                }
            }
        }

        @SuppressLint("MissingPermission")
        fun open(manager: CameraManager) {
            manager.openCamera(setup.id, this, handler)
        }

        override fun onOpened(device: CameraDevice) {
            camera = device
            if (closed) {
                device.close()
                return
            }
            cameraOperation("카메라 미리보기를 시작하지 못했어요.") {
                val jpeg = openPhotoReader()
                reader = jpeg
                jpeg.setOnImageAvailableListener(::receiveImage, handler)
                val analysis = setup.analysisSize?.let { size ->
                    try {
                        ImageReader.newInstance(size.width, size.height, ImageFormat.YUV_420_888, 2)
                    } catch (error: IllegalArgumentException) {
                        Log.w("CameraCapture", "카메라 밝기 분석 화면을 준비하지 못했어요.", error)
                        null
                    }
                }
                analysisReader = analysis
                analysis?.setOnImageAvailableListener(::receiveSceneLight, handler)
                configureSession(device, jpeg, analysis)
            }
        }

        private fun openPhotoReader(): ImageReader {
            if (!ultraHdrUnavailable && Build.VERSION.SDK_INT >= 34) {
                setup.ultraHdrSize?.let { size ->
                    try {
                        return ImageReader.newInstance(size.width, size.height, ImageFormat.JPEG_R, 2)
                    } catch (error: IllegalArgumentException) {
                        Log.w("CameraCapture", "Ultra HDR 출력 초기화에 실패했어요. camera=${setup.id}", error)
                        ultraHdrUnavailable = true
                    }
                }
            }
            return ImageReader.newInstance(setup.jpegSize.width, setup.jpegSize.height, ImageFormat.JPEG, 2)
        }

        private fun configureSession(device: CameraDevice, jpeg: ImageReader, analysis: ImageReader?) {
            try {
                device.createCaptureSession(
                    SessionConfiguration(
                        SessionConfiguration.SESSION_REGULAR,
                        buildList {
                            add(OutputConfiguration(surface))
                            add(OutputConfiguration(jpeg.surface))
                            if (analysis != null) add(OutputConfiguration(analysis.surface))
                        },
                        { task -> handler.post(task) },
                        object : CameraCaptureSession.StateCallback() {
                            override fun onConfigured(configured: CameraCaptureSession) {
                                if (closed || reader !== jpeg || extensionShot != null) {
                                    configured.close()
                                    return
                                }
                                session = configured
                                updatePreview()
                            }

                            override fun onConfigureFailed(configured: CameraCaptureSession) {
                                configured.close()
                                onConfigurationFailure(device, jpeg, analysis, IOException("Capture session configuration failed"))
                            }
                        },
                    ),
                )
            } catch (error: Exception) {
                onConfigurationFailure(device, jpeg, analysis, error)
            }
        }

        private fun onConfigurationFailure(device: CameraDevice, jpeg: ImageReader, analysis: ImageReader?, error: Throwable) {
            if (closed || reader !== jpeg) return
            if (jpeg.imageFormat == ImageFormat.JPEG_R) {
                fallbackToJpeg(error)
                return
            }
            if (analysis == null) {
                fail("카메라 미리보기를 시작하지 못했어요.", error)
                return
            }
            Log.w("CameraCapture", "밝기 분석 스트림을 제외하고 카메라를 열어요.", error)
            analysisReader = null
            analysis.close()
            configureSession(device, jpeg, null)
        }

        private fun fallbackToJpeg(error: Throwable) {
            val device = camera ?: return
            val old = reader ?: return
            if (closed) return
            if (old.imageFormat == ImageFormat.JPEG_R) ultraHdrUnavailable = true
            else if (photo?.nativeSceneHdr == true) hdrSceneUnavailable = true
            else return
            Log.w("CameraCapture", "HDR 촬영을 일반 JPEG로 전환해요. camera=${setup.id}", error)
            handler.removeCallbacks(captureDeadline)
            handler.removeCallbacks(focusDeadline)
            handler.removeCallbacks(previewDeadline)
            session?.close()
            session = null
            previewBuilder = null
            previewTag = null
            lastMeter = null
            meterHistory.clear()
            sceneLight = null
            try {
                val jpeg = openPhotoReader()
                reader = jpeg
                jpeg.setOnImageAvailableListener(::receiveImage, handler)
                old.close()
                photo?.let { pending ->
                    pending.retryRegular = true
                    pending.previewFrames = 0
                    pending.submitted = false
                    pending.request = null
                    pending.extension = null
                    pending.nativeSceneHdr = false
                    pending.tone = null
                    handler.postDelayed(captureDeadline, 8_000)
                }
                configureSession(device, jpeg, analysisReader)
            } catch (failure: Exception) {
                failure.addSuppressed(error)
                fail("카메라 촬영을 다시 시작하지 못했어요.", failure)
            }
        }

        override fun onDisconnected(device: CameraDevice) {
            endConnection(device, "카메라 연결이 끊겼어요.", IOException("Camera disconnected"))
        }

        override fun onError(device: CameraDevice, error: Int) {
            val message = when (error) {
                CameraDevice.StateCallback.ERROR_CAMERA_IN_USE,
                CameraDevice.StateCallback.ERROR_MAX_CAMERAS_IN_USE -> "다른 앱이 카메라를 사용 중이에요."
                CameraDevice.StateCallback.ERROR_CAMERA_DISABLED -> "기기에서 카메라 접근이 차단되어 있어요."
                else -> "카메라를 사용할 수 없어요."
            }
            endConnection(device, message, IOException("Camera ${setup.id} device error ${error}"))
        }

        override fun onClosed(device: CameraDevice) {
            if (connection === this) {
                connection = null
                reconcile()
            }
        }

        private fun endConnection(device: CameraDevice, message: String, error: Throwable) {
            camera = device
            if (closed) device.close() else fail(message, error)
        }

        fun settingsChanged() {
            if (settings.preset.subject == CameraSubject.AUTO || settings.preset.light == CameraLight.AUTO) {
                automaticSubject.reset()
            } else automaticSubject.close()
            updatePreview()
        }

        private fun resolveSettings(selected: CameraSettings): CameraSettings {
            val preset = selected.preset
            return selected.copy(
                preset = preset.copy(
                    light = if (preset.light == CameraLight.AUTO) automaticLight.light else preset.light,
                    subject = if (preset.subject == CameraSubject.AUTO) automaticSubject.subject else preset.subject,
                ),
            )
        }

        private fun updatePreview() {
            val captureSession = session ?: return
            val device = camera ?: return
            val retry = photo?.takeIf { it.retryRegular && !it.submitted }
            if (closed || (photo != null && retry == null) || (continuousCapture != null && retry == null)) return
            cameraOperation("촬영 설정을 적용하지 못했어요.") {
                val tag = Any()
                previewSettings = retry?.settings ?: resolveSettings(settings)
                val builder = device.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW).apply {
                    addTarget(surface)
                    analysisReader?.surface?.let { addTarget(it) }
                    setTag(tag)
                    setup.applySettings(
                        this, previewSettings, still = false,
                        detectSubject = settings.preset.subject == CameraSubject.AUTO,
                        automaticWhiteBalance = (retry?.selectedPreset ?: settings.preset).light == CameraLight.AUTO,
                    )
                }
                previewTag = tag
                previewBuilder = builder
                lastMeter = null
                meterHistory.clear()
                sceneLight = null
                mutableState.update { it.copy(readySettings = null) }
                captureSession.setRepeatingRequest(builder.build(), previewCallback, handler)
                handler.removeCallbacks(previewDeadline)
                handler.postDelayed(previewDeadline, 6_000)
                if (retry != null) {
                    handler.removeCallbacks(focusDeadline)
                    handler.postDelayed(focusDeadline, 1_200)
                }
            }
        }

        private fun receiveSceneLight(source: ImageReader) {
            if (closed || source !== analysisReader) return
            try {
                val frame = source.acquireLatestImage() ?: return
                frame.use {
                    if (sceneAnalysisFailed) return
                    val previous = sceneLight
                    if (previous != null && it.timestamp - previous.timestamp < 240_000_000L) return
                    // 얼굴 좌표는 같은 촬영 프레임(가능하면 동일 타임스탬프)의 측광 결과를 사용한다.
                    val meter = meterHistory.minByOrNull { result ->
                        result[CaptureResult.SENSOR_TIMESTAMP]?.let { abs(it - frame.timestamp) } ?: Long.MAX_VALUE
                    } ?: return
                    val meterTimestamp = meter[CaptureResult.SENSOR_TIMESTAMP] ?: return
                    if (abs(it.timestamp - meterTimestamp) > 100_000_000L) return
                    val detectSubject = settings.preset.subject == CameraSubject.AUTO
                    val rotation = if (settings.preset.light == CameraLight.AUTO || detectSubject) {
                        photo?.jpegOrientation ?: setup.preview.rotationFor(readDisplayDegrees() ?: 0)
                    } else null
                    val scene = measureSceneLight(it, meter, previewSettings.preset, previous, rotation)
                    sceneLight = scene
                    if ((detectSubject || settings.preset.light == CameraLight.AUTO) &&
                        scene != null && rotation != null && photo == null && continuousCapture == null
                    ) {
                        automaticSubject.analyze(it, rotation, scene)
                    }
                }
            } catch (error: RuntimeException) {
                if (!sceneAnalysisFailed) Log.w("CameraCapture", "미리보기 밝기를 분석하지 못했어요.", error)
                sceneAnalysisFailed = true
                sceneLight = null
            }
        }

        private fun recentScene(meter: CaptureResult): CameraSceneLight? {
            val timestamp = meter[CaptureResult.SENSOR_TIMESTAMP] ?: return null
            return sceneLight?.takeIf { timestamp - it.timestamp in -150_000_000L..450_000_000L }
        }

        fun capturePhoto(displayDegrees: Int, continuous: Boolean) {
            val captureSession = session ?: return
            val builder = previewBuilder ?: return
            val meter = lastMeter ?: return
            if (closed || photo != null || continuousCapture != null) return
            val preset = previewSettings.preset
            val lockFocus = setup.afMode != CaptureRequest.CONTROL_AF_MODE_OFF &&
                (!continuous || setup.afMode == CaptureRequest.CONTROL_AF_MODE_AUTO) &&
                (preset.subject != CameraSubject.ACTION || setup.afMode == CaptureRequest.CONTROL_AF_MODE_AUTO)
            val faceRegion = if (lockFocus) setup.faceFocusRegion(preset, meter) else null
            val pending = PendingPhoto(
                previewSettings,
                settings.preset,
                setup.preview.rotationFor(displayDegrees),
                lockFocus,
                faceRegion,
                readLocation,
            )
            if (continuous) continuousCapture = ContinuousCapture()
            photo = pending
            mutableState.update {
                it.copy(isCapturing = true, continuousSavedCount = continuousCapture?.savedCount)
            }
            if (Build.VERSION.SDK_INT >= 33 && !continuous) {
                val plan = extensionFor(pending, meter)
                if (plan != null) {
                    val shot = ExtensionShot(plan, pending, captureSession.device)
                    extensionShot = shot
                    shot.start()
                    return
                }
            }
            handler.postDelayed(captureDeadline, 8_000)
            if (lockFocus) {
                cameraOperation("카메라 초점을 맞추지 못했어요.") {
                    val tag = Any()
                    previewTag = tag
                    builder.setTag(tag)
                    faceRegion?.let { setup.applyFaceFocus(builder, it) }
                    captureSession.setRepeatingRequest(builder.build(), previewCallback, handler)
                    builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CaptureRequest.CONTROL_AF_TRIGGER_START)
                    captureSession.capture(builder.build(), previewCallback, handler)
                    builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CaptureRequest.CONTROL_AF_TRIGGER_IDLE)
                    handler.postDelayed(focusDeadline, 850)
                }
            } else {
                takeStill()
            }
        }

        fun stopContinuousCapture() {
            continuousCapture?.stopRequested = true
        }

        @android.annotation.TargetApi(33)
        private fun extensionFor(pending: PendingPhoto, meter: CaptureResult): ExtensionPlan? {
            val settings = pending.settings
            val preset = settings.preset
            if (preset.subject == CameraSubject.ACTION || preset.subject == CameraSubject.FOOD) return null
            val scene = recentScene(meter) ?: return null
            val portrait = preset.prioritizesFace || meter[CaptureResult.STATISTICS_FACES]?.isNotEmpty() == true
            if (!scene.isStableForHdr(portrait) ||
                meter.isExposureSettling()) return null
            val hdr = scene.needsHdr
            // 인물이 움직이지 않는 역광에서는 HDR을 우선해 밝은 조명의 색과 얼굴을 함께 보존한다.
            val night = usesLowLightProcessing(pending, meter) &&
                (scene.lowLight || setup.needsLowLightProcessing(meter)) && scene.isSteady == true &&
                (!portrait || (scene.steadyFace == true && !hdr))
            val modes = when {
                hdr && (portrait || !night) -> listOf(CameraExtensionCharacteristics.EXTENSION_HDR)
                night && hdr -> listOf(CameraExtensionCharacteristics.EXTENSION_NIGHT, CameraExtensionCharacteristics.EXTENSION_HDR)
                night -> listOf(CameraExtensionCharacteristics.EXTENSION_NIGHT)
                else -> emptyList()
            }
            for (mode in modes) {
                if (mode !in extensionPlans) {
                    extensionPlans[mode] = try {
                        val info = manager?.getCameraExtensionCharacteristics(setup.id) ?: return null
                        findExtension(info, mode)
                    } catch (error: Exception) {
                        Log.w("CameraCapture", "카메라 확장 지원을 확인하지 못했어요. mode=$mode", error)
                        null
                    }
                }
                val plan = extensionPlans[mode] ?: continue
                if (settings.zoom != 1f && CaptureRequest.CONTROL_ZOOM_RATIO !in plan.keys) continue
                return plan
            }
            return null
        }

        private fun usesLowLightProcessing(pending: PendingPhoto, meter: CaptureResult): Boolean =
            pending.settings.preset.isLowLight ||
                (pending.selectedPreset.light == CameraLight.AUTO && setup.needsLowLightProcessing(meter))

        @android.annotation.TargetApi(33)
        private fun findExtension(info: CameraExtensionCharacteristics, mode: Int, preferUltraHdr: Boolean = true): ExtensionPlan? {
            val supported = info.supportedExtensions
            Log.d("CameraCapture", "camera=${setup.id} HDR=${CameraExtensionCharacteristics.EXTENSION_HDR in supported} " +
                "NIGHT=${CameraExtensionCharacteristics.EXTENSION_NIGHT in supported}")
            if (mode !in supported) return null
            val previews = info.getExtensionSupportedSizes(mode, SurfaceView::class.java)
            val jpeg = setup.jpegSize
            val keys = info.getAvailableCaptureRequestKeys(mode).toSet()
            if (setup.preview.size !in previews || CaptureRequest.JPEG_ORIENTATION !in keys) {
                Log.d("CameraCapture", "화각·사진 해상도·회전 설정을 유지할 수 없어 일반 촬영을 사용해요. mode=$mode")
                return null
            }
            val formats = if (preferUltraHdr && Build.VERSION.SDK_INT >= 34 && CaptureRequest.JPEG_GPS_LOCATION in keys) {
                listOf(ImageFormat.JPEG_R, ImageFormat.JPEG)
            } else listOf(ImageFormat.JPEG)
            for (format in formats) {
                val sizes = try {
                    info.getExtensionSupportedSizes(mode, format)
                } catch (error: IllegalArgumentException) {
                    Log.d("CameraCapture", "확장 촬영 출력 형식 미지원 mode=$mode format=$format", error)
                    continue
                }
                val size = sizes.filter {
                    it.width.toLong() * jpeg.height == it.height.toLong() * jpeg.width &&
                        it.width >= jpeg.width * 0.9f && it.width.toLong() * it.height <= 13_000_000L
                }.maxByOrNull { it.width } ?: continue
                val latency = try {
                    info.getEstimatedCaptureLatencyRangeMillis(mode, size, format)?.upper
                } catch (error: IllegalArgumentException) {
                    Log.d("CameraCapture", "확장 촬영 소요 시간 정보가 없어요. mode=$mode format=$format", error)
                    null
                }
                val resultKeys = info.getAvailableCaptureResultKeys(mode)
                val hasMeter = CaptureResult.CONTROL_AF_STATE in resultKeys || CaptureResult.CONTROL_AE_STATE in resultKeys
                return ExtensionPlan(mode, size, format, keys, hasMeter, (latency ?: 10_000L).coerceIn(5_000L, 30_000L) + 8_000L)
            }
            return null
        }

        private fun restoreRegularSession() {
            val shot = extensionShot ?: return
            extensionShot = null
            shot.release()
            val device = camera ?: return
            val jpeg = reader ?: return
            configureSession(device, jpeg, analysisReader)
        }

        // 확장 세션은 분석 스트림을 받을 수 없으므로 한 장을 찍는 동안에만 사용한다.
        @android.annotation.TargetApi(33)
        private inner class ExtensionShot(
            private val plan: ExtensionPlan,
            private val pending: PendingPhoto,
            private val device: CameraDevice,
        ) {
            private val executor = Executor { handler.post(it) }
            private var activeSession: CameraExtensionSession? = null
            var output: ImageReader? = null
                private set
            private val isCurrent get() = !closed && extensionShot === this && photo === pending

            fun start() {
                session = null
                previewTag = null
                previewBuilder = null
                lastMeter = null
                meterHistory.clear()
                sceneLight = null
                mutableState.update { it.copy(readySettings = null) }
                handler.postDelayed(captureDeadline, plan.timeoutMs)
                try {
                    val jpeg = ImageReader.newInstance(plan.size.width, plan.size.height, plan.format, 2)
                    output = jpeg
                    jpeg.setOnImageAvailableListener(::receiveImage, handler)
                    val callback = object : CameraExtensionSession.StateCallback() {
                        override fun onConfigured(session: CameraExtensionSession) {
                            if (!isCurrent) {
                                session.close()
                                return
                            }
                            activeSession = session
                            startPreview(session, jpeg.surface)
                        }

                        override fun onConfigureFailed(session: CameraExtensionSession) {
                            fallback(IOException("Extension configuration failed"))
                        }

                        override fun onClosed(session: CameraExtensionSession) {
                            if (session === activeSession) fallback(IOException("Extension session closed"))
                        }
                    }
                    device.createExtensionSession(
                        ExtensionSessionConfiguration(
                            plan.mode, listOf(OutputConfiguration(surface), OutputConfiguration(jpeg.surface)), executor, callback,
                        ),
                    )
                } catch (error: Exception) {
                    fallback(error)
                }
            }

            private fun request(target: Surface, still: Boolean): CaptureRequest {
                val template = if (still) CameraDevice.TEMPLATE_STILL_CAPTURE else CameraDevice.TEMPLATE_PREVIEW
                return device.createCaptureRequest(template).apply {
                    addTarget(target)
                    if (CaptureRequest.CONTROL_ZOOM_RATIO in plan.keys) {
                        set(CaptureRequest.CONTROL_ZOOM_RATIO, pending.settings.zoom)
                    }
                    if (CaptureRequest.CONTROL_AF_MODE in plan.keys) {
                        set(CaptureRequest.CONTROL_AF_MODE, setup.afMode)
                    }
                    pending.faceRegion?.let { region ->
                        if (CaptureRequest.CONTROL_AF_REGIONS in plan.keys) {
                            set(CaptureRequest.CONTROL_AF_REGIONS, arrayOf(region))
                        }
                        if (CaptureRequest.CONTROL_AE_REGIONS in plan.keys && setup.supportsAeRegions) {
                            set(CaptureRequest.CONTROL_AE_REGIONS, arrayOf(MeteringRectangle(region.rect, 400)))
                        }
                    }
                    if (still) {
                        set(CaptureRequest.JPEG_ORIENTATION, pending.jpegOrientation)
                        if (CaptureRequest.JPEG_QUALITY in plan.keys) set(CaptureRequest.JPEG_QUALITY, 98.toByte())
                        if (CaptureRequest.JPEG_GPS_LOCATION in plan.keys) {
                            pending.location?.fix?.let { set(CaptureRequest.JPEG_GPS_LOCATION, it) }
                        }
                    }
                }.build()
            }

            private fun startPreview(session: CameraExtensionSession, target: Surface) {
                try {
                    val preview = request(surface, still = false)
                    val callback = object : CameraExtensionSession.ExtensionCaptureCallback() {
                        override fun onCaptureStarted(session: CameraExtensionSession, request: CaptureRequest, timestamp: Long) {
                            if (!isCurrent || pending.submitted || request != preview) return
                            // 새 세션의 노출과 초점이 자리 잡기 전에 첫 프레임을 저장하지 않는다.
                            pending.previewFrames++
                            if (pending.previewFrames >= 5 && (!plan.hasMeter || pending.previewFrames >= 15)) submit()
                        }

                        override fun onCaptureResultAvailable(
                            session: CameraExtensionSession,
                            request: CaptureRequest,
                            result: TotalCaptureResult,
                        ) {
                            if (!isCurrent || pending.submitted || request != preview || pending.previewFrames < 5) return
                            val af = result[CaptureResult.CONTROL_AF_STATE]
                            if (!result.isExposureSettling() &&
                                af != CaptureResult.CONTROL_AF_STATE_ACTIVE_SCAN &&
                                af != CaptureResult.CONTROL_AF_STATE_PASSIVE_SCAN
                            ) submit()
                        }

                        private fun submit() {
                            if (!isCurrent || pending.submitted) return
                            pending.submitted = true
                            try {
                                pending.location = pending.readLocation()
                                val still = this@ExtensionShot.request(target, still = true)
                                pending.request = still
                                pending.extension = plan.mode
                                pending.outputFormat = plan.format
                                session.capture(still, executor, this)
                            } catch (error: Exception) {
                                fallback(error)
                            }
                        }

                        override fun onCaptureFailed(session: CameraExtensionSession, request: CaptureRequest) {
                            if (pending.submitted && request == preview) return
                            fallback(IOException("Extension capture failed"))
                        }

                        override fun onCaptureFailed(session: CameraExtensionSession, request: CaptureRequest, failure: Int) {
                            if (pending.submitted && request == preview) return
                            fallback(IOException("Extension capture failed: $failure"))
                        }
                    }
                    session.setRepeatingRequest(preview, executor, callback)
                } catch (error: Exception) {
                    fallback(error)
                }
            }

            fun fallback(error: Throwable, tryAlternateFormat: Boolean = !pending.submitted) {
                if (!isCurrent) return
                if (tryAlternateFormat && plan.format == ImageFormat.JPEG_R) {
                    val jpegPlan = try {
                        manager?.getCameraExtensionCharacteristics(setup.id)?.let {
                            findExtension(it, plan.mode, preferUltraHdr = false)
                        }
                    } catch (queryError: Exception) {
                        Log.w("CameraCapture", "일반 JPEG 확장 형식을 확인하지 못했어요.", queryError)
                        null
                    }
                    if (jpegPlan != null) {
                        Log.w("CameraCapture", "Ultra HDR 확장을 JPEG 확장으로 전환해요. mode=${plan.mode}", error)
                        handler.removeCallbacks(captureDeadline)
                        pending.submitted = false
                        pending.previewFrames = 0
                        pending.request = null
                        pending.extension = null
                        val next = ExtensionShot(jpegPlan, pending, device)
                        extensionPlans[plan.mode] = jpegPlan
                        extensionShot = next
                        release()
                        next.start()
                        return
                    }
                }
                Log.w("CameraCapture", "제조사 확장 촬영이 실패해 일반 촬영으로 전환해요. mode=${plan.mode}", error)
                extensionPlans[plan.mode] = null
                handler.removeCallbacks(captureDeadline)
                handler.postDelayed(captureDeadline, 8_000)
                pending.retryRegular = true
                pending.previewFrames = 0
                pending.submitted = false
                pending.request = null
                pending.extension = null
                restoreRegularSession()
            }

            fun release() {
                try {
                    activeSession?.close()
                } catch (error: RuntimeException) {
                    Log.w("CameraCapture", "카메라 확장 세션 종료에 실패했어요.", error)
                }
                output?.close()
            }
        }

        private fun takeStill() {
            val pending = photo ?: return
            val captureSession = session ?: return
            val device = camera ?: return
            val output = reader?.surface ?: return
            if (pending.submitted) return
            pending.submitted = true
            handler.removeCallbacks(focusDeadline)
            try {
                pending.location = pending.readLocation()
                val request = device.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE).apply {
                    addTarget(output)
                    setup.applySettings(
                        this, pending.settings, still = true, continuous = continuousCapture != null,
                        automaticWhiteBalance = pending.selectedPreset.light == CameraLight.AUTO,
                    )
                    pending.faceRegion?.let { setup.applyFaceFocus(this, it) }
                    lastMeter?.let { meter ->
                        val scene = recentScene(meter)
                        val preset = pending.settings.preset
                        val portrait = preset.prioritizesFace || meter[CaptureResult.STATISTICS_FACES]?.isNotEmpty() == true
                        pending.nativeSceneHdr = !hdrSceneUnavailable && reader?.imageFormat == ImageFormat.JPEG &&
                            continuousCapture == null && preset.subject != CameraSubject.ACTION &&
                            preset.subject != CameraSubject.FOOD && !meter.isExposureSettling() && scene?.needsHdr == true &&
                            scene.isStableForHdr(portrait) && setup.applyHdrScene(this)
                        if (!pending.nativeSceneHdr) {
                            val lowLight = usesLowLightProcessing(pending, meter)
                            val tone = scene?.toneFor(preset, pending.jpegOrientation, lowLight)
                            setup.applyMeteredStillSettings(
                                this, pending.settings, meter, scene, tone, continuousCapture != null, lowLight,
                            )
                            if (get(CaptureRequest.TONEMAP_MODE) == CaptureRequest.TONEMAP_MODE_CONTRAST_CURVE) {
                                pending.tone = tone
                            }
                        }
                    }
                    set(CaptureRequest.JPEG_ORIENTATION, pending.jpegOrientation)
                    pending.location?.fix?.let { set(CaptureRequest.JPEG_GPS_LOCATION, it) }
                }.build()
                pending.request = request
                pending.tone = pending.tone.takeIf {
                    request[CaptureRequest.TONEMAP_MODE] == CaptureRequest.TONEMAP_MODE_CONTRAST_CURVE
                }
                pending.outputFormat = reader?.imageFormat ?: ImageFormat.JPEG
                if (pending.nativeSceneHdr) {
                    handler.removeCallbacks(captureDeadline)
                    handler.postDelayed(captureDeadline, 15_000)
                }
                captureSession.capture(
                    request,
                    object : CameraCaptureSession.CaptureCallback() {
                        override fun onCaptureFailed(
                            session: CameraCaptureSession,
                            request: CaptureRequest,
                            failure: CaptureFailure,
                        ) {
                            if (photo === pending && pending.request === request && this@CameraConnection.session === session) {
                                val error = IOException("JPEG capture failed: ${failure.reason}")
                                if (reader?.imageFormat == ImageFormat.JPEG_R || pending.nativeSceneHdr) fallbackToJpeg(error)
                                else fail("사진을 촬영하지 못했어요.", error)
                            }
                        }
                    },
                    handler,
                )
            } catch (error: Exception) {
                if (reader?.imageFormat == ImageFormat.JPEG_R || pending.nativeSceneHdr) fallbackToJpeg(error)
                else fail("사진을 촬영하지 못했어요.", error)
            }
        }

        private fun receiveImage(source: ImageReader) {
            if (closed || source !== (extensionShot?.output ?: reader)) return
            val pending = photo?.takeIf { it.submitted }
            val saved = try {
                val image = source.acquireNextImage() ?: return
                image.use {
                    if (pending == null) return
                    saveJpeg(context, it.planes[0].buffer, pending, continuousCapture != null)
                }
                true
            } catch (error: Exception) {
                Log.w("CameraCapture", "JPEG를 갤러리에 저장하지 못했어요.", error)
                false
            }
            if (pending == null) return
            handler.removeCallbacks(captureDeadline)
            photo = null
            val continuous = continuousCapture
            if (!saved) {
                val message = "사진을 저장하지 못했어요. 저장 권한과 남은 공간을 확인해 주세요."
                finishCapture(pending, continuous?.withSavedPhotos(message) ?: message)
            } else if (continuous == null) {
                val message = when {
                    pending.metadataFailed -> "사진은 저장했지만 추가 촬영 정보를 기록하지 못했어요."
                    pending.isLocationMissing -> "사진을 저장했어요. 촬영 위치는 확인하지 못했어요."
                    else -> "사진을 갤러리에 저장했어요."
                }
                finishCapture(pending, message)
            } else {
                continuous.savedCount++
                if (pending.isLocationMissing) continuous.withoutLocationCount++
                mutableState.update { it.copy(continuousSavedCount = continuous.savedCount) }
                // JPEG 저장이 끝난 뒤에만 다음 장을 요청하고, 대기 중인 셔터 해제를 먼저 처리한다.
                handler.post {
                    if (closed || continuousCapture !== continuous) return@post
                    if (continuous.stopRequested) {
                        finishCapture(pending, continuous.savedMessage())
                    } else {
                        photo = pending.copy()
                        handler.postDelayed(captureDeadline, 8_000)
                        takeStill()
                    }
                }
            }
        }

        private fun finishCapture(pending: PendingPhoto, message: String) {
            continuousCapture = null
            mutableState.update {
                it.copy(
                    readySettings = null,
                    isCapturing = false,
                    continuousSavedCount = null,
                    notice = PhotoNotice(message),
                )
            }
            if (extensionShot != null) {
                restoreRegularSession()
                return
            }
            if (pending.focusLocked && !pending.retryRegular) {
                cameraOperation("카메라 초점을 초기화하지 못했어요.") {
                    val builder = checkNotNull(previewBuilder)
                    builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CaptureRequest.CONTROL_AF_TRIGGER_CANCEL)
                    session?.capture(builder.build(), null, handler)
                    builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CaptureRequest.CONTROL_AF_TRIGGER_IDLE)
                }
            }
            updatePreview()
        }

        private inline fun cameraOperation(message: String, operation: () -> Unit) {
            try {
                operation()
            } catch (error: Exception) {
                fail(message, error)
            }
        }

        private fun fail(message: String, error: Throwable) {
            reportFailure(continuousCapture?.withSavedPhotos(message) ?: message, error)
            close()
        }

        fun close() {
            if (closed) return
            closed = true
            handler.removeCallbacks(previewDeadline)
            handler.removeCallbacks(focusDeadline)
            handler.removeCallbacks(captureDeadline)
            photo = null
            continuousCapture = null
            extensionShot?.release()
            extensionShot = null
            automaticSubject.close()
            mutableState.update { it.copy(readySettings = null, isCapturing = false, continuousSavedCount = null) }
            session?.close()
            camera?.close()
            reader?.close()
            analysisReader?.close()
            // openCamera가 진행 중이면 onOpened에서 닫고 onClosed 이후에만 스레드를 정리한다.
        }
    }
}

private data class ExtensionPlan(
    val mode: Int,
    val size: Size,
    val format: Int,
    val keys: Set<CaptureRequest.Key<*>>,
    val hasMeter: Boolean,
    val timeoutMs: Long,
)

private data class PendingPhoto(
    val settings: CameraSettings,
    val selectedPreset: CameraPreset,
    val jpegOrientation: Int,
    val focusLocked: Boolean,
    val faceRegion: MeteringRectangle?,
    val readLocation: () -> PhotoLocation?,
) {
    var submitted: Boolean = false
    var retryRegular: Boolean = false
    var previewFrames: Int = 0
    var extension: Int? = null
    var nativeSceneHdr: Boolean = false
    var outputFormat: Int = ImageFormat.JPEG
    var request: CaptureRequest? = null
    var tone: CameraTone? = null
    var metadataFailed: Boolean = false
    var locationMissingFromFile: Boolean = false
    var location: PhotoLocation? = null
    val isLocationMissing: Boolean get() = locationMissingFromFile || location?.let { it.fix == null } == true
}

private class ContinuousCapture {
    var savedCount: Int = 0
    var withoutLocationCount: Int = 0
    var stopRequested: Boolean = false

    fun savedMessage(): String = if (withoutLocationCount > 0) {
        "사진 ${savedCount}장을 저장했어요. ${withoutLocationCount}장의 촬영 위치는 확인하지 못했어요."
    } else {
        "사진 ${savedCount}장을 갤러리에 저장했어요."
    }

    fun withSavedPhotos(message: String): String = if (savedCount > 0) {
        "$message 저장한 ${savedCount}장은 갤러리에서 확인할 수 있어요."
    } else {
        message
    }
}

private fun saveJpeg(context: Context, jpeg: ByteBuffer, photo: PendingPhoto, continuous: Boolean) {
    val name = "HabitTracker_${UUID.randomUUID()}.jpg"
    val preserveContainer = photo.outputFormat == ImageFormat.JPEG_R || jpeg.hasMultiPictureHeader()
    if (Build.VERSION.SDK_INT >= 29) {
        val resolver = context.contentResolver
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, name)
            put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
            put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_DCIM}/HabitTracker")
            put(MediaStore.Images.Media.IS_PENDING, 1)
        }
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
            ?: throw IOException("MediaStore insert returned no URI")
        try {
            val stream = resolver.openOutputStream(uri) ?: throw IOException("MediaStore output is unavailable")
            stream.use { writeJpeg(it, jpeg.duplicate()) }
            if (preserveContainer) {
                // EXIF를 다시 쓰면 MPF의 보조 이미지 오프셋이 바뀔 수 있어 HDR 컨테이너를 그대로 저장한다.
                if (photo.location?.fix != null) {
                    try {
                        val file = resolver.openFileDescriptor(uri, "r") ?: throw IOException("JPEG metadata unavailable")
                        file.use {
                            photo.locationMissingFromFile = !ExifInterface(it.fileDescriptor).getLatLong(FloatArray(2))
                        }
                    } catch (error: Exception) {
                        Log.w("CameraCapture", "HDR 사진의 위치 정보를 확인하지 못했어요.", error)
                        photo.locationMissingFromFile = true
                    }
                }
                Log.d("CameraCapture", "$name ${captureInfo(photo)}")
            } else if (!continuous) {
                try {
                    val file = resolver.openFileDescriptor(uri, "rw") ?: throw IOException("JPEG metadata unavailable")
                    file.use { writeCaptureInfo(ExifInterface(it.fileDescriptor), photo) }
                } catch (error: Exception) {
                    // 메타데이터 기록 도중 파일이 일부만 갱신됐을 수 있어 원본을 다시 쓴다.
                    Log.w("CameraCapture", "추가 촬영 정보 기록에 실패해 원본을 보존해요.", error)
                    photo.metadataFailed = true
                    val original = resolver.openOutputStream(uri, "wt") ?: throw IOException("JPEG restore failed", error)
                    original.use { writeJpeg(it, jpeg.duplicate()) }
                }
            }
            val published = ContentValues().apply { put(MediaStore.Images.Media.IS_PENDING, 0) }
            if (resolver.update(uri, published, null, null) != 1) throw IOException("MediaStore publish failed")
        } catch (error: Exception) {
            try {
                resolver.delete(uri, null, null)
            } catch (cleanupError: Exception) {
                error.addSuppressed(cleanupError)
            }
            throw error
        }
    } else {
        saveLegacyJpeg(context, name, jpeg, photo, continuous, preserveContainer)
    }
}

@Suppress("DEPRECATION")
private fun saveLegacyJpeg(
    context: Context,
    name: String,
    jpeg: ByteBuffer,
    photo: PendingPhoto,
    continuous: Boolean,
    preserveContainer: Boolean,
) {
    val directory = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DCIM), "HabitTracker")
    if (!directory.isDirectory && !directory.mkdirs() && !directory.isDirectory) {
        throw IOException("Could not create the HabitTracker photo directory")
    }
    val target = File(directory, name)
    val pending = File(directory, ".$name")
    try {
        pending.outputStream().use { writeJpeg(it, jpeg.duplicate()) }
        if (preserveContainer) {
            if (photo.location?.fix != null) {
                try {
                    photo.locationMissingFromFile = !ExifInterface(pending).getLatLong(FloatArray(2))
                } catch (error: Exception) {
                    Log.w("CameraCapture", "다중 이미지의 위치 정보를 확인하지 못했어요.", error)
                    photo.locationMissingFromFile = true
                }
            }
            Log.d("CameraCapture", "$name ${captureInfo(photo)}")
        } else if (!continuous) {
            try {
                writeCaptureInfo(ExifInterface(pending), photo)
            } catch (error: Exception) {
                Log.w("CameraCapture", "추가 촬영 정보 기록에 실패해 원본을 보존해요.", error)
                photo.metadataFailed = true
                pending.outputStream().use { writeJpeg(it, jpeg.duplicate()) }
            }
        }
        if (!pending.renameTo(target)) throw IOException("Could not publish the JPEG")
    } finally {
        if (pending.exists() && !pending.delete()) Log.w("CameraCapture", "임시 JPEG 정리에 실패했어요.")
    }
    MediaScannerConnection.scanFile(context, arrayOf(target.absolutePath), arrayOf("image/jpeg"), null)
}

private fun captureInfo(photo: PendingPhoto): String {
    val preset = photo.settings.preset
    val request = photo.request
    val processing = when (photo.extension) {
        CameraExtensionCharacteristics.EXTENSION_NIGHT -> "OEM_NIGHT"
        CameraExtensionCharacteristics.EXTENSION_HDR -> "OEM_HDR"
        else -> when {
            photo.nativeSceneHdr -> "CAMERA2_HDR"
            photo.retryRegular -> "CAMERA2_FALLBACK"
            else -> "CAMERA2"
        }
    }
    return buildString {
        append("HabitTracker/3 $processing ${preset.light.name} ${preset.subject.name} zoom=${photo.settings.zoom}")
        append(" selectedLight=${photo.selectedPreset.light.name} selectedSubject=${photo.selectedPreset.subject.name}")
        append(" format=${if (photo.outputFormat == ImageFormat.JPEG_R) "JPEG_R" else "JPEG"}")
        if (photo.extension == null && request != null) {
            photo.tone?.let {
                append(String.format(Locale.US, " shadows=%.3f mid=%.3f sky=%.3f green=%.3f highlights=%.3f",
                    it.shadows, it.midtones, it.cloudContrast, it.greenCorrection, it.highlightCompression))
            }
            if (request[CaptureRequest.CONTROL_AE_MODE] == CaptureRequest.CONTROL_AE_MODE_OFF) {
                append(" requestedISO=${request[CaptureRequest.SENSOR_SENSITIVITY]}")
                append(" requestedNs=${request[CaptureRequest.SENSOR_EXPOSURE_TIME]}")
            } else {
                request[CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION]?.let { append(" requestedAEsteps=$it") }
            }
        }
    }
}

private fun writeCaptureInfo(exif: ExifInterface, photo: PendingPhoto) {
    val info = captureInfo(photo)
    val original = exif.getAttribute(ExifInterface.TAG_IMAGE_DESCRIPTION)
    exif.setAttribute(ExifInterface.TAG_IMAGE_DESCRIPTION, if (original.isNullOrBlank()) info else "$original | $info")
    // 확장 모드가 위치 요청을 지원하지 않아도 사용자가 허용한 촬영 위치를 유지한다.
    val fix = photo.location?.fix
    if (fix != null && !exif.getLatLong(FloatArray(2))) {
        exif.setAttribute(ExifInterface.TAG_GPS_LATITUDE, gpsDegrees(fix.latitude))
        exif.setAttribute(ExifInterface.TAG_GPS_LATITUDE_REF, if (fix.latitude < 0) "S" else "N")
        exif.setAttribute(ExifInterface.TAG_GPS_LONGITUDE, gpsDegrees(fix.longitude))
        exif.setAttribute(ExifInterface.TAG_GPS_LONGITUDE_REF, if (fix.longitude < 0) "W" else "E")
        val time = Instant.ofEpochMilli(fix.time).atOffset(ZoneOffset.UTC)
        exif.setAttribute(ExifInterface.TAG_GPS_DATESTAMP, time.format(DateTimeFormatter.ofPattern("yyyy:MM:dd", Locale.US)))
        exif.setAttribute(ExifInterface.TAG_GPS_TIMESTAMP, time.format(DateTimeFormatter.ofPattern("HH:mm:ss", Locale.US)))
    }
    exif.saveAttributes()
}

private fun ByteBuffer.hasMultiPictureHeader(): Boolean {
    val start = position()
    val end = limit()
    fun byte(index: Int) = get(index).toInt() and 255
    if (end - start < 4 || byte(start) != 255 || byte(start + 1) != 216) return false
    var index = start + 2
    while (index + 4 <= end && byte(index) == 255) {
        val marker = byte(index + 1)
        if (marker == 218 || marker == 217) return false
        val size = byte(index + 2) * 256 + byte(index + 3)
        if (size < 2 || size > end - index - 2) return false
        if (marker == 226 && size >= 6 && byte(index + 4) == 77 && byte(index + 5) == 80 &&
            byte(index + 6) == 70 && byte(index + 7) == 0
        ) return true
        index += size + 2
    }
    return false
}

private fun gpsDegrees(value: Double): String {
    val units = (abs(value) * 36_000_000).roundToLong()
    return "${units / 36_000_000}/1,${units / 600_000 % 60}/1,${units % 600_000}/10000"
}

private fun writeJpeg(stream: OutputStream, jpeg: ByteBuffer) {
    if (!jpeg.hasRemaining()) throw IOException("The camera returned an empty JPEG")
    val channel = Channels.newChannel(stream)
    while (jpeg.hasRemaining()) channel.write(jpeg)
}
