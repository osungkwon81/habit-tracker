package com.habittracker.ui.camera

import android.graphics.ImageFormat
import android.graphics.Rect
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraExtensionCharacteristics
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureRequest
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.params.MeteringRectangle
import android.os.Build
import android.os.SystemClock
import android.util.Size
import android.util.Log
import android.view.SurfaceHolder
import android.view.SurfaceView
import kotlin.math.abs
import kotlin.math.log2
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.roundToLong

internal enum class CameraLight(val label: String, val exposureEv: Double) {
    AUTO("자동", 0.0),
    DAY("낮", 0.0),
    NIGHT("야간", -1.0 / 3.0),
    SUNNY("맑음", -0.33),
    CLOUDY("흐림", 0.33),
    RAIN("비", -0.33),
    SNOW("눈", 0.33),
    FOG("안개", 0.33),
    INDOOR("실내", 0.0),
    SUNSET("일몰", -1.0 / 3.0),
}

internal class AutomaticCameraLight(private val readLocation: () -> PhotoLocation?) {
    var light = CameraLight.AUTO
        private set
    private var nextReading = 0L
    private var nextSunCheck = 0L
    private var elevation: Double? = null
    private var pendingLight: CameraLight? = null
    private var changeAfter = 0L

    fun update(
        setup: CameraSetup,
        meter: CaptureResult,
        scene: CameraSceneLight?,
        outdoors: Boolean,
        indoors: Boolean,
    ): Boolean {
        val now = SystemClock.elapsedRealtime()
        if (now < nextReading) return false
        if (now - nextReading > 1_000L) pendingLight = null
        nextReading = now + 250L
        if (now >= nextSunCheck) {
            elevation = readLocation()?.fix?.let { solarElevation(it.latitude, it.longitude) }
            nextSunCheck = now + 5_000L
        }
        val sun = elevation
        val searching = meter.isExposureSettling()
        if (searching && light != CameraLight.AUTO) {
            pendingLight = null
            return false
        }
        val ev = if (searching) null else setup.sceneExposureValue(meter)
        // 일출·일몰(-0.833°)과 시민박명 끝(-6°) 사이에서 야간 전환 기준을 서서히 바꾼다.
        val twilight = if (sun == null) 0.5 else ((-0.833 - sun) / (6.0 - 0.833)).coerceIn(0.0, 1.0)
        val threshold = 4.0 + 3.0 * twilight
        val base = when {
            ev != null && light != CameraLight.AUTO && light != CameraLight.NIGHT && ev >= threshold - 0.6 -> CameraLight.DAY
            ev != null && light == CameraLight.NIGHT && ev <= threshold + 0.6 -> CameraLight.NIGHT
            ev != null -> if (ev < threshold) CameraLight.NIGHT else CameraLight.DAY
            sun != null && sun >= -0.833 -> CameraLight.DAY
            sun != null && sun <= -6.0 -> CameraLight.NIGHT
            scene != null && !searching -> if (scene.lowLight) CameraLight.NIGHT else CameraLight.DAY
            sun != null -> if (twilight > 0.5) CameraLight.NIGHT else CameraLight.DAY
            else -> light
        }
        val candidate = if (ev != null && scene != null) {
            val flicker = meter[CaptureResult.STATISTICS_SCENE_FLICKER]
            val artificialLight = flicker == CaptureResult.STATISTICS_SCENE_FLICKER_50HZ ||
                flicker == CaptureResult.STATISTICS_SCENE_FLICKER_60HZ
            scene.shootingLight(ev, sun, artificialLight, base, outdoors, indoors)
        } else base
        if (candidate == light) {
            pendingLight = null
            return false
        }
        // 서로 다른 후보가 번갈아 나타난 시간을 같은 날씨의 관측 시간으로 합산하지 않는다.
        if (light != CameraLight.AUTO) {
            if (pendingLight != candidate) {
                pendingLight = candidate
                changeAfter = now + 750L
            }
            if (now < changeAfter) return false
        }
        light = candidate
        pendingLight = null
        return true
    }
}

internal enum class CameraSubject(val label: String) {
    AUTO("자동"),
    GENERAL("일반"),
    PERSON_AND_LANDSCAPE("인물 + 풍경"),
    PERSON("인물"),
    LANDSCAPE("풍경"),
    FOOD("음식"),
    ACTION("움직임"),
}

internal data class CameraPreset(val light: CameraLight, val subject: CameraSubject) {
    val prioritizesFace = subject == CameraSubject.PERSON || subject == CameraSubject.PERSON_AND_LANDSCAPE
    val detectsFace get() = prioritizesFace || subject == CameraSubject.GENERAL
    val isLowLight get() = light == CameraLight.NIGHT || light == CameraLight.SUNSET
    val adjustsDaylight: Boolean
        get() = (light == CameraLight.DAY || light == CameraLight.CLOUDY || light == CameraLight.SUNNY) &&
            (subject == CameraSubject.GENERAL || subject == CameraSubject.LANDSCAPE ||
                subject == CameraSubject.PERSON_AND_LANDSCAPE)

    val exposureEv: Double
        get() = when {
            isLowLight && subject == CameraSubject.PERSON -> 0.0
            light == CameraLight.DAY && subject == CameraSubject.LANDSCAPE -> -0.33
            light == CameraLight.INDOOR && subject == CameraSubject.FOOD -> 0.33
            else -> light.exposureEv
        }

    val softenEdges: Boolean get() = isLowLight || prioritizesFace

    fun shutterTargetNs(timeAtPreferredIso: Double, faceDetected: Boolean, moving: Boolean): Long? = when {
        subject == CameraSubject.ACTION -> when {
            timeAtPreferredIso <= 1_000_000 -> 1_000_000
            timeAtPreferredIso <= 2_000_000 -> 2_000_000
            else -> 4_000_000
        }
        prioritizesFace || (subject == CameraSubject.GENERAL && faceDetected) ->
            if (moving) timeAtPreferredIso.roundToLong().coerceIn(4_000_000L, 8_333_333L)
            else if (isLowLight) 16_666_666L
            else timeAtPreferredIso.roundToLong().coerceIn(8_000_000L, 16_666_666L)
        isLowLight && moving -> 16_666_666
        isLowLight -> 33_333_333
        else -> null
    }
}

internal data class CameraSettings(val preset: CameraPreset, val zoom: Float)

internal fun CaptureResult.isExposureSettling(): Boolean =
    when (get(CaptureResult.CONTROL_AE_STATE)) {
        CaptureResult.CONTROL_AE_STATE_SEARCHING, CaptureResult.CONTROL_AE_STATE_PRECAPTURE -> true
        else -> false
    }

internal data class CameraPreview(
    val size: Size,
    val sensorOrientation: Int,
    val zoomRange: ClosedFloatingPointRange<Float>,
) {
    fun rotationFor(displayDegrees: Int): Int = (sensorOrientation - displayDegrees + 360) % 360
}

internal class CameraSetup private constructor(
    val id: String,
    previewSize: Size,
    sensorOrientation: Int,
    val jpegSize: Size,
    val ultraHdrSize: Size?,
    sceneAnalysisSize: Size?,
    private val characteristics: CameraCharacteristics,
) {
    private val requestKeys = characteristics.availableCaptureRequestKeys.orEmpty().toSet()
    private val toneCurvePoints = (characteristics[CameraCharacteristics.TONEMAP_MAX_CURVE_POINTS] ?: 0).coerceAtMost(64)
    private val canAdjustTones = toneCurvePoints >= 3 &&
        CaptureRequest.TONEMAP_MODE in requestKeys && CaptureRequest.TONEMAP_CURVE in requestKeys &&
        characteristics[CameraCharacteristics.TONEMAP_AVAILABLE_TONE_MAP_MODES]
            ?.contains(CaptureRequest.TONEMAP_MODE_CONTRAST_CURVE) == true
    private val zoomRange = if (Build.VERSION.SDK_INT >= 30 && CaptureRequest.CONTROL_ZOOM_RATIO in requestKeys) {
        characteristics[CameraCharacteristics.CONTROL_ZOOM_RATIO_RANGE]?.takeIf { it.contains(1f) }
    } else {
        null
    }
    private val activeArray = characteristics[CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE]
        ?.takeIf { CaptureRequest.SCALER_CROP_REGION in requestKeys && !it.isEmpty }
    private val maxDigitalZoom = if (activeArray != null) {
        characteristics[CameraCharacteristics.SCALER_AVAILABLE_MAX_DIGITAL_ZOOM] ?: 1f
    } else {
        1f
    }
    val preview = CameraPreview(
        previewSize,
        sensorOrientation,
        (zoomRange?.lower ?: 1f)..(zoomRange?.upper ?: maxDigitalZoom).coerceAtLeast(1f),
    )
    private val compensationRange = characteristics[CameraCharacteristics.CONTROL_AE_COMPENSATION_RANGE]
    private val compensationStep = characteristics[CameraCharacteristics.CONTROL_AE_COMPENSATION_STEP]?.toDouble()
    private val fixedAperture = characteristics[CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES]?.singleOrNull()
    private val shadeCompensationStep = compensationStep?.takeIf { it > 0.0 && it <= 1.0 / 3.0 }
    val analysisSize = sceneAnalysisSize
    private val exposureRange = characteristics[CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE]
    private val isoRange = characteristics[CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE]
    private val preferredIso = minOf(characteristics[CameraCharacteristics.SENSOR_MAX_ANALOG_SENSITIVITY] ?: 1600, 1600)
    private val manualSensor = characteristics[CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES]
        ?.contains(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_SENSOR) == true
    private val awbLock = characteristics[CameraCharacteristics.CONTROL_AWB_LOCK_AVAILABLE] == true
    private val edgeModes = characteristics[CameraCharacteristics.EDGE_AVAILABLE_EDGE_MODES]
    private val noiseModes = characteristics[CameraCharacteristics.NOISE_REDUCTION_AVAILABLE_NOISE_REDUCTION_MODES]
    private val toneModes = characteristics[CameraCharacteristics.TONEMAP_AVAILABLE_TONE_MAP_MODES]
    private val aberrationModes = characteristics[CameraCharacteristics.COLOR_CORRECTION_AVAILABLE_ABERRATION_MODES]
    private val opticalStabilization = characteristics[CameraCharacteristics.LENS_INFO_AVAILABLE_OPTICAL_STABILIZATION]
    private val awbModes = characteristics[CameraCharacteristics.CONTROL_AWB_AVAILABLE_MODES] ?: intArrayOf()
    private val autoAntibanding = CaptureRequest.CONTROL_AE_ANTIBANDING_MODE in requestKeys &&
        characteristics[CameraCharacteristics.CONTROL_AE_AVAILABLE_ANTIBANDING_MODES]
            ?.contains(CaptureRequest.CONTROL_AE_ANTIBANDING_MODE_AUTO) == true
    private val afModes = characteristics[CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES] ?: intArrayOf()
    private val faceDetectMode = characteristics[CameraCharacteristics.STATISTICS_INFO_AVAILABLE_FACE_DETECT_MODES]
        ?.filter { it != CaptureRequest.STATISTICS_FACE_DETECT_MODE_OFF }
        ?.minOrNull()
    private val supportsFaceFocus = (characteristics[CameraCharacteristics.CONTROL_MAX_REGIONS_AF] ?: 0) > 0 &&
        CaptureRequest.CONTROL_AF_MODE_AUTO in afModes && faceDetectMode != null
    val supportsAeRegions = CaptureRequest.CONTROL_AE_REGIONS in requestKeys &&
        (characteristics[CameraCharacteristics.CONTROL_MAX_REGIONS_AE] ?: 0) > 0
    private val supportsHdrScene = CaptureRequest.CONTROL_SCENE_MODE in requestKeys &&
        characteristics[CameraCharacteristics.CONTROL_AVAILABLE_SCENE_MODES]
            ?.contains(CaptureRequest.CONTROL_SCENE_MODE_HDR) == true
    val afMode = when {
        CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE in afModes -> CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE
        CaptureRequest.CONTROL_AF_MODE_AUTO in afModes -> CaptureRequest.CONTROL_AF_MODE_AUTO
        else -> CaptureRequest.CONTROL_AF_MODE_OFF
    }

    fun sceneExposureValue(meter: CaptureResult): Double? {
        val aperture = (meter[CaptureResult.LENS_APERTURE] ?: fixedAperture)?.toDouble()?.takeIf { it.isFinite() && it > 0 } ?: return null
        val timeNs = meter[CaptureResult.SENSOR_EXPOSURE_TIME]?.takeIf { it > 0 } ?: return null
        val iso = meter[CaptureResult.SENSOR_SENSITIVITY]?.takeIf { it > 0 } ?: return null
        val boost = meter[CaptureResult.CONTROL_POST_RAW_SENSITIVITY_BOOST]?.takeIf { it > 0 } ?: 100
        // 미리보기의 자동 밝기 보정과 모드별 노출 보정이 판정에 다시 반영되지 않게 EV100으로 환산한다.
        val compensation = (meter[CaptureResult.CONTROL_AE_EXPOSURE_COMPENSATION] ?: 0) * (compensationStep ?: 0.0)
        val effectiveIso = iso.toDouble() * boost / 100.0
        return log2(aperture * aperture * 1_000_000_000.0 / timeNs * 100.0 / effectiveIso) + compensation
    }

    fun needsLowLightProcessing(meter: CaptureResult): Boolean {
        if (meter.isExposureSettling()) return false
        val ev = sceneExposureValue(meter)
        val iso = meter[CaptureResult.SENSOR_SENSITIVITY] ?: 0
        val exposureNs = meter[CaptureResult.SENSOR_EXPOSURE_TIME] ?: 0L
        // 자동 노출이 미리보기를 이미 밝게 만들어도 낮은 광량과 높은 감도를 반영한다.
        return (ev != null && ev <= 5.5) || (iso >= 800 && exposureNs >= 16_666_666L)
    }

    private fun exposureCompensation(preset: CameraPreset): Int? {
        val step = compensationStep?.takeIf { it > 0 } ?: return null
        return compensationRange?.clamp((preset.exposureEv / step).roundToInt())
    }

    fun hasSamePreviewExposure(first: CameraPreset, second: CameraPreset): Boolean =
        exposureCompensation(first) == exposureCompensation(second)

    fun applySettings(
        builder: CaptureRequest.Builder,
        settings: CameraSettings,
        still: Boolean,
        continuous: Boolean = false,
        detectSubject: Boolean = false,
        automaticWhiteBalance: Boolean,
    ) {
        val preset = settings.preset
        builder.set(CaptureRequest.CONTROL_MODE, CaptureRequest.CONTROL_MODE_AUTO)
        builder.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON)
        if (autoAntibanding) {
            builder.set(CaptureRequest.CONTROL_AE_ANTIBANDING_MODE, CaptureRequest.CONTROL_AE_ANTIBANDING_MODE_AUTO)
        }
        val whiteBalance = if (automaticWhiteBalance) CaptureRequest.CONTROL_AWB_MODE_AUTO else when (preset.light) {
            CameraLight.SUNNY -> CaptureRequest.CONTROL_AWB_MODE_DAYLIGHT
            CameraLight.CLOUDY -> CaptureRequest.CONTROL_AWB_MODE_CLOUDY_DAYLIGHT
            else -> CaptureRequest.CONTROL_AWB_MODE_AUTO
        }
        builder.set(
            CaptureRequest.CONTROL_AWB_MODE,
            if (whiteBalance in awbModes) whiteBalance else CaptureRequest.CONTROL_AWB_MODE_AUTO,
        )
        builder.set(CaptureRequest.CONTROL_AF_MODE, afMode)
        builder.set(CaptureRequest.FLASH_MODE, CaptureRequest.FLASH_MODE_OFF)
        if (!still && (preset.detectsFace || detectSubject) && faceDetectMode != null &&
            CaptureRequest.STATISTICS_FACE_DETECT_MODE in requestKeys
        ) {
            builder.set(CaptureRequest.STATISTICS_FACE_DETECT_MODE, faceDetectMode)
        }
        exposureCompensation(preset)?.let {
            builder.set(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION, it)
        }
        applyZoom(builder, settings.zoom)
        if (opticalStabilization?.contains(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE_ON) == true) {
            builder.set(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE, CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE_ON)
        }
        if (still) applyStillProcessing(builder, preset, continuous)
    }

    private fun applyStillProcessing(builder: CaptureRequest.Builder, preset: CameraPreset, continuous: Boolean) {
        builder.set(CaptureRequest.JPEG_QUALITY, 98.toByte())
        if (!continuous && CaptureRequest.TONEMAP_MODE in requestKeys &&
            toneModes?.contains(CaptureRequest.TONEMAP_MODE_HIGH_QUALITY) == true
        ) {
            builder.set(CaptureRequest.TONEMAP_MODE, CaptureRequest.TONEMAP_MODE_HIGH_QUALITY)
        }
        if (preset.softenEdges && edgeModes?.contains(CaptureRequest.EDGE_MODE_OFF) == true) {
            builder.set(CaptureRequest.EDGE_MODE, CaptureRequest.EDGE_MODE_OFF)
        }
        val noiseMode = if (!continuous && noiseModes?.contains(CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY) == true) {
            CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY
        } else {
            CaptureRequest.NOISE_REDUCTION_MODE_FAST
        }
        if (noiseModes?.contains(noiseMode) == true) builder.set(CaptureRequest.NOISE_REDUCTION_MODE, noiseMode)
        if (!continuous && CaptureRequest.HOT_PIXEL_MODE in requestKeys &&
            characteristics[CameraCharacteristics.HOT_PIXEL_AVAILABLE_HOT_PIXEL_MODES]
                ?.contains(CaptureRequest.HOT_PIXEL_MODE_HIGH_QUALITY) == true
        ) {
            builder.set(CaptureRequest.HOT_PIXEL_MODE, CaptureRequest.HOT_PIXEL_MODE_HIGH_QUALITY)
        }
        val aberrationMode = if (continuous) {
            CaptureRequest.COLOR_CORRECTION_ABERRATION_MODE_FAST
        } else {
            CaptureRequest.COLOR_CORRECTION_ABERRATION_MODE_HIGH_QUALITY
        }
        if (aberrationModes?.contains(aberrationMode) == true) {
            builder.set(CaptureRequest.COLOR_CORRECTION_ABERRATION_MODE, aberrationMode)
        }
        if (continuous && CaptureRequest.CONTROL_ENABLE_ZSL in requestKeys) {
            builder.set(CaptureRequest.CONTROL_ENABLE_ZSL, false)
        }
    }

    private fun applyZoom(builder: CaptureRequest.Builder, zoom: Float) {
        val ratio = zoom.coerceIn(preview.zoomRange)
        if (Build.VERSION.SDK_INT >= 30 && zoomRange != null) {
            builder.set(CaptureRequest.CONTROL_ZOOM_RATIO, ratio)
        } else if (activeArray != null && ratio > 1f) {
            val width = (activeArray.width() / ratio).roundToInt().coerceAtLeast(1)
            val height = (activeArray.height() / ratio).roundToInt().coerceAtLeast(1)
            val left = activeArray.left + (activeArray.width() - width) / 2
            val top = activeArray.top + (activeArray.height() - height) / 2
            builder.set(CaptureRequest.SCALER_CROP_REGION, Rect(left, top, left + width, top + height))
        }
    }

    fun faceFocusRegion(preset: CameraPreset, meter: CaptureResult): MeteringRectangle? {
        if (!preset.detectsFace || !supportsFaceFocus) return null
        val face = primaryFace(meter) ?: return null
        val bounds = Rect(face.bounds)
        val crop = meter[CaptureResult.SCALER_CROP_REGION]
        if ((crop != null && !bounds.intersect(crop)) || bounds.isEmpty) return null
        return MeteringRectangle(bounds, MeteringRectangle.METERING_WEIGHT_MAX)
    }

    fun applyFaceFocus(builder: CaptureRequest.Builder, region: MeteringRectangle) {
        builder.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_AUTO)
        builder.set(CaptureRequest.CONTROL_AF_REGIONS, arrayOf(region))
    }

    fun applyHdrScene(builder: CaptureRequest.Builder): Boolean {
        if (!supportsHdrScene) return false
        builder.set(CaptureRequest.CONTROL_MODE, CaptureRequest.CONTROL_MODE_USE_SCENE_MODE)
        builder.set(CaptureRequest.CONTROL_SCENE_MODE, CaptureRequest.CONTROL_SCENE_MODE_HDR)
        if (CaptureRequest.CONTROL_ENABLE_ZSL in requestKeys) builder.set(CaptureRequest.CONTROL_ENABLE_ZSL, false)
        return true
    }

    fun applyMeteredStillSettings(
        builder: CaptureRequest.Builder,
        settings: CameraSettings,
        meter: CaptureResult,
        sceneLight: CameraSceneLight?,
        tone: CameraTone?,
        continuous: Boolean,
        lowLight: Boolean,
    ) {
        val preset = settings.preset
        if (meter.isExposureSettling()) return
        val sceneToneApplied = applySceneTone(builder, meter, tone)
        val faceDetected = meter[CaptureResult.STATISTICS_FACES]?.isNotEmpty() == true
        val nightScene = lowLight && !faceDetected &&
            (preset.subject == CameraSubject.GENERAL || preset.subject == CameraSubject.LANDSCAPE)
        val darkPortrait = (preset.prioritizesFace || faceDetected) &&
            (lowLight || sceneLight?.hasBacklitFace == true)
        val extraExposureEv = when {
            // 풍경 보정의 밝기 구간을 벗어난 하늘까지 노출이 올라가지 않게 한다.
            tone?.foregroundCeiling != null -> 0.0
            sceneLight != null && sceneLight.needsHdr && sceneLight.brightLights &&
                (sceneToneApplied || lowLight || sceneLight.hasBacklitFace) ->
                adjustExposure(builder, minOf(preset.exposureEv, if (sceneToneApplied) -2.0 / 3.0 else -1.0 / 3.0))
            nightScene && sceneLight != null && sceneLight.lowLight && sceneLight.hasExposureHeadroom ->
                adjustExposure(builder, 0.0)
            sceneToneApplied -> 0.0
            else -> applyExposureLift(builder, preset, meter, sceneLight, tone)
        }
        // 혼합 조명에서는 미리보기가 맞춘 색을 촬영 순간에도 유지한다.
        val keepNightBalance = lowLight &&
            (preset.subject == CameraSubject.PERSON_AND_LANDSCAPE || (sceneToneApplied && (tone?.greenCorrection ?: 0f) > 0f))
        if ((keepNightBalance || preset.subject == CameraSubject.FOOD) &&
            meter[CaptureResult.CONTROL_AWB_STATE] == CaptureResult.CONTROL_AWB_STATE_CONVERGED
        ) {
            lockAutoWhiteBalance(builder, meter)
        }
        val times = exposureRange ?: return
        val sensitivities = isoRange ?: return
        if (!manualSensor ||
            CaptureRequest.SENSOR_EXPOSURE_TIME !in requestKeys ||
            CaptureRequest.SENSOR_SENSITIVITY !in requestKeys
        ) return
        val meteredTime = meter[CaptureResult.SENSOR_EXPOSURE_TIME]?.takeIf { it > 0 } ?: return
        val meteredIso = meter[CaptureResult.SENSOR_SENSITIVITY]?.takeIf { it > 0 } ?: return
        val exposure = meteredTime.toDouble() * meteredIso * 2.0.pow(extraExposureEv)
        val stableNight = nightScene && !continuous && sceneLight?.isSteady == true &&
            (sceneLight.lowLight || needsLowLightProcessing(meter)) && settings.zoom <= 1.5f &&
            builder.get(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE) == CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE_ON
        val steadyPortrait = darkPortrait && sceneLight?.steadyFace == true &&
            sceneLight.movingSubject && !sceneLight.sceneChanged
        val faceMoving = (preset.prioritizesFace || faceDetected) && sceneLight?.steadyFace == false
        val moving = faceMoving || (sceneLight?.isSteady != true && !steadyPortrait) || settings.zoom > 2f
        val stablePortrait = darkPortrait && !continuous && !moving && sceneLight?.steadyFace == true && settings.zoom <= 1.5f &&
            builder.get(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE) == CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE_ON
        val shutterTarget = if (stableNight) {
            // 손떨림 보정이 작동하는 정지 장면에서만 감도를 낮출 여유를 둔다.
            (exposure / minOf(preferredIso, 800)).roundToLong().coerceIn(33_333_333L, 66_666_666L)
        } else if (stablePortrait) {
            16_666_666L
        } else preset.shutterTargetNs(exposure / preferredIso, faceDetected, moving)
            ?: if (lowLight) (if (moving) 16_666_666L else 33_333_333L) else return
        val extendShutter = stableNight && sceneLight?.brightLights == false &&
            meteredIso > 800 && meteredTime >= 16_666_666L && shutterTarget > meteredTime
        // 강한 조명이 클리핑될 수 있는 장면에서는 노출 시간을 늘리지 않는다.
        val extendPortrait = stablePortrait && sceneLight?.brightLights == false &&
            meteredIso >= 200 && meteredTime >= 8_000_000L && shutterTarget > meteredTime
        val extend = extendShutter || extendPortrait
        if (meteredTime <= shutterTarget && !extend && extraExposureEv == 0.0) return
        // 최소한의 밝기를 확보할 여유가 없으면 셔터를 조금 더 열어 저조도 디테일을 남긴다.
        val minimumTime = (exposure / sensitivities.upper).roundToLong()
        val targetTime = maxOf(if (extend) shutterTarget else minOf(shutterTarget, meteredTime), minimumTime)

        // 전원 주파수가 감지되면 밝기 줄무늬를 줄일 수 있는 노출 시간을 사용한다.
        val halfCycle = when (meter[CaptureResult.STATISTICS_SCENE_FLICKER]) {
            CaptureResult.STATISTICS_SCENE_FLICKER_50HZ -> 10_000_000L
            CaptureResult.STATISTICS_SCENE_FLICKER_60HZ -> 8_333_333L
            else -> null
        }
        val target = if (halfCycle != null && targetTime >= halfCycle) {
            val multiple = maxOf(targetTime / halfCycle, (minimumTime + halfCycle - 1) / halfCycle, 1L)
            multiple * halfCycle
        } else {
            targetTime
        }
        val time = times.clamp(target)
        if (time >= meteredTime && !extend && extraExposureEv == 0.0) return
        builder.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_OFF)
        builder.set(CaptureRequest.SENSOR_EXPOSURE_TIME, time)
        builder.set(CaptureRequest.SENSOR_SENSITIVITY, sensitivities.clamp((exposure / time).roundToInt()))
        // 셔터를 바꿀 때도 자동 측광이 JPEG에 사용한 추가 감도를 유지한다.
        if (CaptureRequest.CONTROL_POST_RAW_SENSITIVITY_BOOST in requestKeys) {
            meter[CaptureResult.CONTROL_POST_RAW_SENSITIVITY_BOOST]?.let {
                builder.set(CaptureRequest.CONTROL_POST_RAW_SENSITIVITY_BOOST, it)
            }
        }
        lockAutoWhiteBalance(builder, meter)
    }

    private fun lockAutoWhiteBalance(builder: CaptureRequest.Builder, meter: CaptureResult) {
        val state = meter[CaptureResult.CONTROL_AWB_STATE]
        if (awbLock && builder.get(CaptureRequest.CONTROL_AWB_MODE) == CaptureRequest.CONTROL_AWB_MODE_AUTO &&
            (state == CaptureResult.CONTROL_AWB_STATE_CONVERGED || state == CaptureResult.CONTROL_AWB_STATE_LOCKED)
        ) {
            builder.set(CaptureRequest.CONTROL_AWB_LOCK, true)
        }
    }

    private fun adjustExposure(builder: CaptureRequest.Builder, target: Double): Double {
        val step = compensationStep?.takeIf { it > 0.0 } ?: return 0.0
        val range = compensationRange ?: return 0.0
        val before = builder.get(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION) ?: return 0.0
        val after = range.clamp((target / step).roundToInt())
        if (after == before) return 0.0
        builder.set(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION, after)
        if (CaptureRequest.CONTROL_ENABLE_ZSL in requestKeys) builder.set(CaptureRequest.CONTROL_ENABLE_ZSL, false)
        return (after - before) * step
    }

    private fun applySceneTone(
        builder: CaptureRequest.Builder,
        meter: CaptureResult,
        tone: CameraTone?,
    ): Boolean {
        if (!canAdjustTones || tone == null || !tone.hasAdjustment) return false
        val nativeCurve = meter[CaptureResult.TONEMAP_CURVE] ?: return false
        builder.set(CaptureRequest.TONEMAP_MODE, CaptureRequest.TONEMAP_MODE_CONTRAST_CURVE)
        builder.set(CaptureRequest.TONEMAP_CURVE, nativeCurve.adjustTones(tone, toneCurvePoints))
        if (CaptureRequest.CONTROL_ENABLE_ZSL in requestKeys) builder.set(CaptureRequest.CONTROL_ENABLE_ZSL, false)
        return true
    }

    private fun applyExposureLift(
        builder: CaptureRequest.Builder,
        preset: CameraPreset,
        meter: CaptureResult,
        sceneLight: CameraSceneLight?,
        tone: CameraTone?,
    ): Double {
        val light = sceneLight ?: return 0.0
        // 곡선을 쓸 수 없으면 하늘까지 밝아지므로 밝은 부분에 여유가 있을 때만 노출을 올린다.
        val dimDaylight = tone != null && tone.midtones >= 0.020f && tone.cloudContrast == 0f &&
            preset.exposureEv <= 0.0 && light.hasExposureHeadroom
        if ((!light.hasShadeOnFace && !dimDaylight) || light.highlightShare >= 0.025f ||
            preset.light == CameraLight.NIGHT || preset.light == CameraLight.SUNSET ||
            meter.isExposureSettling()
        ) return 0.0
        val step = shadeCompensationStep ?: return 0.0
        val range = compensationRange ?: return 0.0
        val before = builder.get(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION) ?: return 0.0
        val stepsToAdd = ((1.0 / 3.0) / step).toInt()
        val after = range.clamp(before + stepsToAdd)
        if (after <= before) return 0.0
        builder.set(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION, after)
        if (CaptureRequest.CONTROL_ENABLE_ZSL in requestKeys) builder.set(CaptureRequest.CONTROL_ENABLE_ZSL, false)
        return (after - before) * step
    }

    companion object {
        fun find(manager: CameraManager): CameraSetup? {
            var firstRearCamera: CameraSetup? = null
            for (id in manager.cameraIdList) {
                val info = manager.getCameraCharacteristics(id)
                if (info[CameraCharacteristics.LENS_FACING] != CameraCharacteristics.LENS_FACING_BACK) continue
                val streams = info[CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP] ?: continue
                val previewSizes = streams.getOutputSizes(SurfaceHolder::class.java).orEmpty()
                    .filter { it.width <= 1920 && it.height <= 1080 }
                val jpegSizes = streams.getOutputSizes(ImageFormat.JPEG).orEmpty()
                val sensorOrientation = info[CameraCharacteristics.SENSOR_ORIENTATION] ?: continue
                val matchingJpegSizes = jpegSizes.filter { jpeg -> previewSizes.any { matchesRatio(it, jpeg) } }
                val sizes = matchingJpegSizes.ifEmpty { jpegSizes.toList() }
                val standardSizes = sizes.filter { it.width * 3 == it.height * 4 }
                    .ifEmpty { sizes }
                val jpeg = standardSizes.filter { area(it) <= 13_000_000 }.maxByOrNull(::area)
                    ?: standardSizes.minByOrNull(::area) ?: continue
                val matchingPreviews = previewSizes.filter { matchesRatio(it, jpeg) }
                val preview = preferredPreview(manager, id, matchingPreviews)
                    ?: previewSizes.minByOrNull { abs(ratio(it) - ratio(jpeg)) } ?: continue
                val ultraHdr = if (Build.VERSION.SDK_INT >= 34 && ImageFormat.JPEG_R in streams.outputFormats &&
                    CaptureRequest.JPEG_GPS_LOCATION in info.availableCaptureRequestKeys.orEmpty()
                ) {
                    streams.getOutputSizes(ImageFormat.JPEG_R).orEmpty()
                        .filter { matchesRatio(it, jpeg) && area(it) in (area(jpeg) * 81 / 100)..13_000_000L }
                        .maxByOrNull(::area)
                } else null
                val analysis = streams.getOutputSizes(ImageFormat.YUV_420_888).orEmpty()
                    .filter { it.width <= 640 && it.height <= 480 && matchesRatio(it, preview) }
                    .minByOrNull { abs(area(it) - 76_800L) }
                val setup = CameraSetup(id, preview, sensorOrientation, jpeg, ultraHdr, analysis, info)
                if (setup.preview.zoomRange.start < 1f) return setup
                if (firstRearCamera == null) firstRearCamera = setup
            }
            return firstRearCamera
        }

        private fun preferredPreview(manager: CameraManager, id: String, sizes: List<Size>): Size? {
            val largest = sizes.maxByOrNull(::area) ?: return null
            if (Build.VERSION.SDK_INT < 34) return largest
            return try {
                val extensions = manager.getCameraExtensionCharacteristics(id)
                val supported = extensions.supportedExtensions.filter {
                    it == CameraExtensionCharacteristics.EXTENSION_HDR || it == CameraExtensionCharacteristics.EXTENSION_NIGHT
                }.map { extensions.getExtensionSupportedSizes(it, SurfaceView::class.java).toSet() }
                sizes.filter { it.width >= 640 && it.height >= 480 }
                    .maxWithOrNull(compareBy<Size> { size -> supported.count { size in it } }.thenBy { area(it) })
                    ?: largest
            } catch (error: Exception) {
                Log.w("CameraCapture", "확장 촬영 미리보기 해상도를 확인하지 못했어요. camera=$id", error)
                largest
            }
        }

        private fun area(size: Size): Long = size.width.toLong() * size.height

        private fun ratio(size: Size): Double = size.width.toDouble() / size.height

        private fun matchesRatio(first: Size, second: Size): Boolean = abs(ratio(first) - ratio(second)) < 0.01
    }
}
