package com.habittracker.ui.camera

import android.graphics.Rect
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.params.Face
import android.hardware.camera2.params.TonemapCurve
import android.media.Image
import android.os.SystemClock
import android.util.Log
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.label.ImageLabel
import com.google.mlkit.vision.label.ImageLabeler
import com.google.mlkit.vision.label.ImageLabeling
import com.google.mlkit.vision.label.defaults.ImageLabelerOptions
import java.nio.ByteBuffer
import java.util.concurrent.Executor
import kotlin.math.abs
import kotlin.math.roundToInt

internal class CameraSceneLight(
    val timestamp: Long,
    val highlightShare: Float,
    val shadowShare: Float,
    val deepShadowShare: Float,
    val faceLuma: Float?,
    private val faceBounds: Rect?,
    val steadyFace: Boolean?,
    private val lumaHistogram: IntArray,
    private val skyHistograms: Array<IntArray>,
    private val blueSky: IntArray,
    private val skyDirection: Int?,
    val rainFrames: Int,
    private val greenCast: Float,
    private val motionSamples: ByteArray,
    private val sampleColumns: Int,
    private val sampleRows: Int,
    private val motion: FrameMotion?,
) {
    private val samples = lumaHistogram.sum()
    private val median = lumaHistogram.percentile(samples, 50)
    val lowLight get() = median < 104
    val highContrast get() = shadowShare >= 0.20f && highlightShare >= 0.035f
    val brightLights get() = highlightShare >= 0.003f || lumaHistogram.percentile(samples, 99) >= 220
    val hasBacklitFace get() = faceLuma?.let { it < 105f && lumaHistogram.percentile(samples, 90) - it >= 55f } == true
    val needsHdr get() = highContrast || hasBacklitFace || (brightLights && shadowShare >= 0.35f)
    val isSteady get() = motion?.steady
    val movingSubject get() = motion?.local == true
    val sceneChanged get() = motion?.global == true

    fun isStableForHdr(portrait: Boolean): Boolean {
        if (portrait && steadyFace != true) return false
        return isSteady == true || (portrait && movingSubject && !sceneChanged)
    }

    fun hasSky(): Boolean {
        val top = skyDirection ?: return false
        val bottom = (top + 2) % 4
        val upper = maxOf(blueSky[top], skyHistograms[top].sum())
        val lower = maxOf(blueSky[bottom], skyHistograms[bottom].sum())
        return upper > samples * 0.08f && upper > lower * 1.5f
    }

    fun shootingLight(
        ev: Double,
        sun: Double?,
        artificialLight: Boolean,
        base: CameraLight,
        outdoors: Boolean,
        indoors: Boolean,
    ): CameraLight {
        val top = skyDirection
        val opposite = if (top == null) null else (top + 2) % 4
        val blue = top != null && opposite != null && blueSky[top] >= samples * 0.055f &&
            blueSky[top] > blueSky[opposite] * 1.5f
        val outdoorScene = blue || outdoors
        // 야외 간판과 장식 조명도 전원 주파수로 깜빡인다. 공간을 확인한 경우에만 실내로 판단한다.
        if (!outdoorScene && indoors && ev in 4.5..10.5 && (artificialLight || ev < 8.0)) {
            return if (base == CameraLight.NIGHT && lowLight) base else CameraLight.INDOOR
        }
        if (outdoorScene && sun != null && sun in -6.0..3.0 && ev < 11.0) return CameraLight.SUNSET
        if (outdoorScene && (sun == null || sun <= -0.833) && ev < 9.0 && (brightLights || lowLight)) {
            return CameraLight.NIGHT
        }

        if (base == CameraLight.NIGHT || (artificialLight && !outdoorScene) || (sun != null && sun < -0.833)) return base
        if (!blue && ev in 7.0..14.0 && rainFrames.countOneBits() >= 2) return CameraLight.RAIN
        if ((blue && ev >= 12.0) || (ev >= 14.0 && highContrast)) return CameraLight.SUNNY
        if (top != null && opposite != null && !blue && ev in 9.5..13.5 && highlightShare < 0.08f) {
            val sky = skyHistograms[top]
            val count = sky.sum()
            if (count >= samples * 0.12f && count > skyHistograms[opposite].sum() * 1.5f &&
                sky.percentile(count, 90) - sky.percentile(count, 10) >= 6
            ) return CameraLight.CLOUDY
        }
        return base
    }

    fun brightened(index: Int, brightness: Int): Boolean =
        index in motionSamples.indices && brightness - (motionSamples[index].toInt() and 255) >= 18

    fun faceStability(next: Rect?, time: Long, nextLuma: Float?): Boolean? {
        val before = faceBounds ?: return null
        val after = next ?: return null
        val oldLuma = faceLuma ?: return null
        val newLuma = nextLuma ?: return null
        if (time - timestamp !in 1L..600_000_000L) return null
        return abs(before.exactCenterX() - after.exactCenterX()) <= maxOf(2f, before.width() * 0.12f) &&
            abs(before.exactCenterY() - after.exactCenterY()) <= maxOf(2f, before.height() * 0.12f) &&
            abs(before.width() - after.width()) <= maxOf(2f, before.width() * 0.15f) &&
            abs(before.height() - after.height()) <= maxOf(2f, before.height() * 0.15f) &&
            abs(oldLuma - newLuma) <= 18f
    }

    val hasShadeOnFace: Boolean
        get() = faceLuma?.let { it < 110f } == true && shadowShare >= 0.22f && deepShadowShare < 0.45f

    val hasExposureHeadroom: Boolean
        get() = lumaHistogram.percentile(samples, 99) < 200

    fun compareMotion(next: ByteArray, time: Long, columns: Int, rows: Int): FrameMotion? {
        if (time - timestamp !in 1L..600_000_000L || motionSamples.size != next.size) return null
        val tiles = IntArray(16)
        var changed = 0
        for (index in next.indices) {
            val difference = (next[index].toInt() and 255) - (motionSamples[index].toInt() and 255)
            if (abs(difference) > 18) {
                changed++
                val x = (index % columns) * 4 / columns
                val y = (index / columns) * 4 / rows
                tiles[y * 4 + x]++
            }
        }
        // 화면 전반이 움직이는 팬·손떨림과 배경 일부만 움직이는 상황을 분리한다.
        val area = next.size / 16f
        val quiet = tiles.count { it < area * 0.05f }
        val active = tiles.count { it > area * 0.18f }
        val local = quiet >= 8 && active >= 2 && maxOf(tiles[5], tiles[6], tiles[9], tiles[10]) > area * 0.18f
        return FrameMotion(steady = !local && changed < next.size * 0.045f, local = local, global = quiet <= 2 && active >= 10)
    }

    fun toneFor(preset: CameraPreset, jpegOrientation: Int, lowLight: Boolean): CameraTone {
        if (lowLight || hasBacklitFace) {
            // 완전히 검은 하늘과 밝은 간판 사이에서 실제 정보가 남은 영역만 들어 올린다.
            val visible = ((shadowShare - deepShadowShare) / 0.38f).coerceIn(0f, 1f)
            val darkness = ((118f - median) / 70f).coerceIn(0f, 1f)
            val faceLimit = faceLuma?.let { ((155f - it) / 60f).coerceIn(0f, 1f) } ?: 1f
            val lift = darkness * visible * faceLimit
            val faceDarkness = faceLuma?.let { ((110f - it) / 75f).coerceIn(0f, 1f) } ?: 0f
            val backlitFace = if (hasBacklitFace) faceDarkness else faceDarkness * 0.45f
            return CameraTone(
                shadows = maxOf(0.055f * lift, 0.12f * backlitFace),
                midtones = maxOf(0.038f * lift, 0.06f * backlitFace),
                greenCorrection = greenCast,
                highlightCompression = if (brightLights) 0.035f else 0f,
            )
        }
        val shadows = shadowLift(preset)
        val shoulder = if (needsHdr && brightLights) 0.025f else 0f
        if (!preset.adjustsDaylight || skyHistograms.isEmpty() || deepShadowShare >= 0.45f) {
            return CameraTone(shadows, highlightCompression = shoulder)
        }

        val direction = jpegOrientation / 90
        if (!preset.prioritizesFace && faceLuma == null && !highContrast) {
            landscapeForegroundTone(direction)?.let { return it }
        }

        // 밝은 하늘이 화면 중앙까지 차지해도 그 아래 피사체의 밝기를 반영한다.
        val middle = (lumaHistogram.percentile(samples, 35) + median) / 2f
        val dimness = ((142f - middle) / 52f).coerceIn(0f, 1f)
        val faceLimit = faceLuma?.let { ((155f - it) / 60f).coerceIn(0f, 1f) } ?: 1f
        val midtones = 0.028f * dimness * faceLimit

        val sky = skyHistograms[direction]
        val blueShare = blueSky[direction].toFloat() / samples
        val blueContrast = if (faceLuma == null && !preset.prioritizesFace) {
            ((blueShare - 0.05f) / 0.15f).coerceIn(0f, 1f) * 0.45f
        } else 0f
        val skySamples = sky.sum()
        val coverage = ((skySamples.toFloat() / samples - 0.04f) / 0.12f).coerceIn(0f, 1f)
        val skyTone = CameraTone(shadows, midtones, blueContrast, 0.65f, highlightCompression = shoulder)
        if (coverage == 0f) return skyTone
        val low = sky.percentile(skySamples, 10)
        val high = sky.percentile(skySamples, 90)
        val spread = high - low
        // 균일한 흰 면과 이미 대비가 강한 하늘은 그대로 둔다.
        val detail = minOf((spread - 5f) / 12f, (56f - spread) / 24f).coerceIn(0f, 1f)
        val center = (((low + high) / 2f - 16f) / 219f).coerceIn(0.70f, 0.88f)
        return if (coverage * detail > blueContrast) CameraTone(shadows, midtones, coverage * detail, center, highlightCompression = shoulder)
        else skyTone
    }

    private fun landscapeForegroundTone(direction: Int): CameraTone? {
        val opposite = (direction + 2) % 4
        val skyCount = maxOf(blueSky[direction], skyHistograms[direction].sum())
        val oppositeCount = maxOf(blueSky[opposite], skyHistograms[opposite].sum())
        if (skyCount < samples * 0.12f || skyCount <= oppositeCount * 1.5f) return null

        val upper = IntArray(256)
        val foreground = IntArray(256)
        val height = if (direction % 2 == 0) sampleRows else sampleColumns
        var upperCount = 0
        var foregroundCount = 0
        for (row in 0 until sampleRows) {
            for (column in 0 until sampleColumns) {
                val y = when (direction) {
                    0 -> row
                    1 -> column
                    2 -> sampleRows - 1 - row
                    else -> sampleColumns - 1 - column
                }
                val value = motionSamples[row * sampleColumns + column].toInt() and 255
                if (y < height / 3) {
                    upper[value]++
                    upperCount++
                } else if (y >= height / 2) {
                    foreground[value]++
                    foregroundCount++
                }
            }
        }
        if (upperCount == 0 || foregroundCount == 0) return null
        val skyLower = upper.percentile(upperCount, 25)
        val groundMiddle = foreground.percentile(foregroundCount, 50)
        if (skyLower - groundMiddle < 28) return null

        // 파란 하늘의 R 채널도 영향을 덜 받도록 하늘 밝기보다 여유 있게 보정 상한을 잡는다.
        val ceiling = ((skyLower - 16f - 28f) / 219f).coerceAtMost(0.56f)
        if (ceiling < 0.42f || (groundMiddle - 16f) / 219f >= ceiling - 0.05f) return null
        val midtones = 0.075f * ((132f - groundMiddle) / 52f).coerceIn(0f, 1f)
        if (midtones < 0.015f) return null
        val groundShadow = foreground.percentile(foregroundCount, 10)
        val shadows = 0.038f * ((94f - groundShadow) / 70f).coerceIn(0f, 1f)
        return CameraTone(shadows, midtones, foregroundCeiling = ceiling)
    }

    private fun shadowLift(preset: CameraPreset): Float {
        if (preset.light == CameraLight.SUNSET || deepShadowShare >= 0.45f) return 0f
        val backlit = highlightShare >= 0.08f && shadowShare >= 0.20f
        val faceLift = faceLuma?.let { ((120f - it) / 1000f).coerceIn(0f, 0.065f) } ?: 0f
        return when {
            backlit -> maxOf(0.035f, faceLift)
            shadowShare >= 0.22f -> faceLift
            else -> 0f
        }
    }
}

internal data class FrameMotion(val steady: Boolean, val local: Boolean, val global: Boolean)

internal class AutomaticCameraSubject(private val executor: Executor) {
    var subject = CameraSubject.GENERAL
        private set
    private var candidate = CameraSubject.GENERAL
    private var candidateSince = 0L
    private var nextCheck = 0L
    private var labeler: ImageLabeler? = null
    private var busy = false
    private var generation = 0
    private var nextAnalysis = 0L
    private var labelTime = 0L
    private var recognized = CameraSubject.GENERAL
    private var outdoorLabel = false
    private var indoorLabel = false
    val outdoors get() = SystemClock.elapsedRealtime() - labelTime <= 1_600L && outdoorLabel
    val indoors get() = SystemClock.elapsedRealtime() - labelTime <= 1_600L && indoorLabel && !outdoorLabel

    fun analyze(image: Image, rotation: Int, scene: CameraSceneLight) {
        if (scene.sceneChanged) {
            generation++
            recognized = CameraSubject.GENERAL
            outdoorLabel = false
            indoorLabel = false
            return
        }
        val now = SystemClock.elapsedRealtime()
        if (busy || now < nextAnalysis || scene.movingSubject) return
        val token = generation
        nextAnalysis = now + 700L
        try {
            val client = labeler ?: ImageLabeling.getClient(ImageLabelerOptions.DEFAULT_OPTIONS).also { labeler = it }
            val input = image.labelInput(rotation)
            busy = true
            client.process(input).addOnCompleteListener(executor) { task ->
                busy = false
                if (token != generation) return@addOnCompleteListener
                if (task.isSuccessful) {
                    recognized = classify(task.result)
                    labelTime = now
                } else {
                    analysisFailed(task.exception)
                }
            }
        } catch (error: Exception) {
            busy = false
            analysisFailed(error)
        }
    }

    private fun analysisFailed(error: Exception?) {
        Log.w("CameraCapture", "장면 인식에 실패해 얼굴과 움직임 정보만 사용해요.", error)
        recognized = CameraSubject.GENERAL
        outdoorLabel = false
        indoorLabel = false
        nextAnalysis = SystemClock.elapsedRealtime() + 5_000L
    }

    private fun classify(labels: List<ImageLabel>): CameraSubject {
        var food = false
        var scenery = false
        var person = false
        var indoor = false
        for (label in labels) {
            if (label.confidence < 0.70f) continue
            when (label.text) {
                "Person", "Crowd" -> person = true
                "Food", "Cuisine", "Meal", "Supper", "Fast food", "Bento", "Pizza", "Sushi", "Cake",
                "Bread", "Fruit", "Vegetable", "Cheeseburger", "Hot dog", "Pho", "Pie", "Cookie",
                "Gelato", "Coffee", "Cappuccino" -> food = true
                "Sky", "Skyline", "Mountain", "Beach", "Forest", "Lake", "River", "Waterfall", "Canyon",
                "Glacier", "Cliff", "Sunset", "Skyscraper", "Desert", "Volcano", "Aurora", "Park", "Garden", "Road" -> scenery = true
                "Room", "Kitchen", "Bedroom", "Bathroom", "Cabinetry", "Countertop", "Sink", "Couch", "Curtain" -> indoor = true
            }
        }
        outdoorLabel = scenery
        indoorLabel = indoor
        return when {
            person && scenery -> CameraSubject.PERSON_AND_LANDSCAPE
            person -> CameraSubject.PERSON
            food -> CameraSubject.FOOD
            scenery -> CameraSubject.LANDSCAPE
            else -> CameraSubject.GENERAL
        }
    }

    fun update(meter: CaptureResult, scene: CameraSceneLight?): Boolean {
        val now = SystemClock.elapsedRealtime()
        if (now < nextCheck) return false
        if (now - nextCheck > 600L) candidate = subject
        nextCheck = now + 100L
        val model = if (now - labelTime <= 1_600L) recognized else CameraSubject.GENERAL
        val scenery = model == CameraSubject.LANDSCAPE || model == CameraSubject.PERSON_AND_LANDSCAPE ||
            scene?.hasSky() == true
        val face = primaryFace(meter)
        val crop = meter[CaptureResult.SCALER_CROP_REGION]
        val smallFace = if (face != null && crop != null && !crop.isEmpty) {
            val bounds = Rect(face.bounds)
            bounds.intersect(crop) && bounds.width().toDouble() * bounds.height() < 0.05 * crop.width() * crop.height()
        } else false
        val next = when {
            scene?.movingSubject == true && (face == null || scene.steadyFace == false) &&
                meter[CaptureResult.CONTROL_AE_STATE] != CaptureResult.CONTROL_AE_STATE_SEARCHING ->
                CameraSubject.ACTION
            face != null -> if (smallFace && scenery) CameraSubject.PERSON_AND_LANDSCAPE else CameraSubject.PERSON
            model == CameraSubject.PERSON && scenery -> CameraSubject.PERSON_AND_LANDSCAPE
            model != CameraSubject.GENERAL -> model
            scenery -> CameraSubject.LANDSCAPE
            else -> CameraSubject.GENERAL
        }
        if (next != candidate) {
            candidate = next
            candidateSince = now
        }
        val settleMs = when (next) {
            CameraSubject.ACTION -> 250L
            CameraSubject.PERSON, CameraSubject.PERSON_AND_LANDSCAPE -> 100L
            CameraSubject.GENERAL -> 500L
            else -> 300L
        }
        if (next == subject || now - candidateSince < settleMs) return false
        subject = next
        return true
    }

    fun reset() {
        generation++
        recognized = CameraSubject.GENERAL
        outdoorLabel = false
        indoorLabel = false
        subject = CameraSubject.GENERAL
        candidate = subject
        nextAnalysis = 0L
        nextCheck = 0L
    }

    fun close() {
        reset()
        labeler?.close()
        labeler = null
    }
}

// ImageReader 버퍼를 즉시 반환할 수 있도록 인식에 사용하는 저해상도 프레임만 NV21로 복사한다.
private fun Image.labelInput(rotation: Int): InputImage {
    val crop = cropRect
    val width = crop.width() / 2 * 2
    val height = crop.height() / 2 * 2
    val data = ByteArray(width * height * 3 / 2)
    for ((index, plane) in planes.withIndex()) {
        val scale = if (index == 0) 1 else 2
        val source = plane.buffer.duplicate()
        val start = source.position() + crop.top / scale * plane.rowStride + crop.left / scale * plane.pixelStride
        var destination = if (index == 0) 0 else width * height + (2 - index)
        for (row in 0 until height / scale) {
            val offset = start + row * plane.rowStride
            if (index == 0 && plane.pixelStride == 1) {
                source.position(offset)
                source.get(data, destination, width)
                destination += width
            } else {
                for (column in 0 until width / scale) {
                    data[destination] = source.get(offset + column * plane.pixelStride)
                    destination += scale
                }
            }
        }
    }
    return InputImage.fromByteArray(data, width, height, rotation, InputImage.IMAGE_FORMAT_NV21)
}

private fun IntArray.percentile(count: Int, percent: Int): Int {
    var remaining = (count * percent + 99) / 100
    for (value in indices) {
        remaining -= this[value]
        if (remaining <= 0) return value
    }
    return lastIndex
}

internal fun measureSceneLight(
    image: Image,
    meter: CaptureResult,
    preset: CameraPreset,
    previous: CameraSceneLight?,
    autoRotation: Int?,
): CameraSceneLight? {
    val crop = image.cropRect
    if (crop.isEmpty) return null
    val planes = image.planes
    val luma = planes[0]
    val buffer = luma.buffer
    val offset = buffer.position()
    val sampleSpacing = (minOf(crop.width(), crop.height()) / 48).coerceAtLeast(1)
    val face = imageFaceRegion(crop, meter)
    val night = preset.isLowLight || preset.light == CameraLight.INDOOR
    val daylight = preset.adjustsDaylight || autoRotation != null
    val skyDirection = if (daylight) autoRotation?.div(90) else null
    val vertical = if (autoRotation == 90 || autoRotation == 270) luma.pixelStride else luma.rowStride
    val horizontal = if (vertical == luma.rowStride) luma.pixelStride else luma.rowStride
    val histogram = IntArray(256)
    val sky = Array(if (daylight) 4 else 0) { IntArray(256) }
    val blueSky = IntArray(4)
    val neutral = IntArray(4)
    val tint = IntArray(4)
    val columns = (crop.width() + sampleSpacing - 1) / sampleSpacing
    val rows = (crop.height() + sampleSpacing - 1) / sampleSpacing
    val motion = ByteArray(columns * rows)
    val bandWidth = crop.width() / 3
    val bandHeight = crop.height() / 3
    var samples = 0
    var highlights = 0
    var shadows = 0
    var deepShadows = 0
    var streaks = 0
    var streakAreas = 0
    for (y in crop.top until crop.bottom step sampleSpacing) {
        val row = offset + y * luma.rowStride
        for (x in crop.left until crop.right step sampleSpacing) {
            val index = row + x * luma.pixelStride
            val brightness = buffer.get(index).toInt() and 0xff
            if (skyDirection != null && previous != null && brightness in 65..235 &&
                x >= crop.left + 2 && x < crop.right - 2 && y >= crop.top + 2 && y < crop.bottom - 2 &&
                previous.brightened(samples, brightness) && buffer.isLightStreak(index, brightness, vertical, horizontal)
            ) {
                val quadrant = (if (x < crop.centerX()) 0 else 1) + (if (y < crop.centerY()) 0 else 2)
                streakAreas = streakAreas or (1 shl quadrant)
                streaks++
            }
            motion[samples] = brightness.toByte()
            histogram[brightness]++
            samples++
            if (brightness >= 225) highlights++
            if (brightness <= 108) shadows++
            if (brightness <= 30) deepShadows++
            if (daylight && brightness in 45..224) {
                val cb = planes[1].chroma(x, y)
                val cr = planes[2].chroma(x, y)
                val cloud = brightness >= 154 && cb in 119..152 && cr in 106..136
                val blue = cb in 140..200 && cr in 75..125 && cb - cr >= 22
                // JPEG 방향은 셔터를 누를 때 정해지므로 각 방향의 위쪽 1/3을 따로 집계한다.
                if (cloud || blue) {
                    fun sampleSky(direction: Int) {
                        if (cloud) sky[direction][brightness]++
                        if (blue) blueSky[direction]++
                    }
                    if (y < crop.top + bandHeight) sampleSky(0)
                    if (x < crop.left + bandWidth) sampleSky(1)
                    if (y >= crop.bottom - bandHeight) sampleSky(2)
                    if (x >= crop.right - bandWidth) sampleSky(3)
                }
            }
            if (night && brightness in 58..192 && face?.contains(x, y) != true) {
                val cb = planes[1].chroma(x, y)
                val cr = planes[2].chroma(x, y)
                // 채도가 높은 조명이나 수목을 화이트밸런스 기준으로 삼지 않는다.
                if (cb in 111..145 && cr in 111..145 && abs(cb - cr) <= 12) {
                    val quadrant = (if (x < crop.centerX()) 0 else 1) + (if (y < crop.centerY()) 0 else 2)
                    neutral[quadrant]++
                    tint[quadrant] += 256 - cb - cr
                }
            }
        }
    }
    // 전신 인물에서는 얼굴이 작으므로 전체 화면과 별도의 간격으로 측광한다.
    val faceLuma = face?.let { bounds ->
        val stride = (minOf(bounds.width(), bounds.height()) / 10).coerceAtLeast(1)
        var sum = 0
        var count = 0
        for (y in bounds.top until bounds.bottom step stride) {
            for (x in bounds.left until bounds.right step stride) {
                sum += buffer.get(offset + y * luma.rowStride + x * luma.pixelStride).toInt() and 255
                count++
            }
        }
        if (count >= 3) sum.toFloat() / count else null
    }
    val greenAreas = neutral.indices.count { neutral[it] >= samples * 0.015f && tint[it] > 5 * neutral[it] }
    val greenCast = if (greenAreas >= 3 && meter[CaptureResult.CONTROL_AWB_STATE] == CaptureResult.CONTROL_AWB_STATE_CONVERGED) {
        ((tint.sum().toFloat() / neutral.sum() - 4f) / 12f).coerceIn(0f, 1f) * 0.028f
    } else 0f
    val movement = previous?.compareMotion(motion, image.timestamp, columns, rows)
    // 고정된 창틀이나 이동 중인 배경을 비로 오인하지 않도록 최근 네 번의 관측을 함께 본다.
    val rainFrames = if (movement?.steady == true && skyDirection != null && previous != null) {
        val observed = if (streaks >= 3 && streakAreas.countOneBits() >= 2) 1 else 0
        ((previous.rainFrames shl 1) or observed) and 0xf
    } else 0
    return CameraSceneLight(
        timestamp = image.timestamp,
        highlightShare = highlights.toFloat() / samples,
        shadowShare = shadows.toFloat() / samples,
        deepShadowShare = deepShadows.toFloat() / samples,
        faceLuma = faceLuma,
        faceBounds = face,
        steadyFace = previous?.faceStability(face, image.timestamp, faceLuma),
        lumaHistogram = histogram,
        skyHistograms = sky,
        blueSky = blueSky,
        skyDirection = skyDirection,
        rainFrames = rainFrames,
        greenCast = greenCast,
        motionSamples = motion,
        sampleColumns = columns,
        sampleRows = rows,
        motion = movement,
    )
}

private fun ByteBuffer.isLightStreak(index: Int, center: Int, vertical: Int, horizontal: Int): Boolean {
    val left = get(index - 2 * horizontal).toInt() and 255
    val right = get(index + 2 * horizontal).toInt() and 255
    val background = maxOf(left, right)
    if (center - background < 15 || abs(left - right) > 20) return false
    val above = get(index - vertical).toInt() and 255
    val below = get(index + vertical).toInt() and 255
    return minOf(above, below) - background >= 9 && abs(above - below) <= 25
}

private fun Image.Plane.chroma(x: Int, y: Int): Int {
    val data = buffer
    return data.get(data.position() + (y / 2) * rowStride + (x / 2) * pixelStride).toInt() and 0xff
}

internal fun primaryFace(meter: CaptureResult): Face? {
    val faces = meter[CaptureResult.STATISTICS_FACES].orEmpty()
    val crop = meter[CaptureResult.SCALER_CROP_REGION]?.takeUnless { it.isEmpty }
    if (crop == null) return faces.maxByOrNull { it.bounds.width().toLong() * it.bounds.height() }
    // 크기가 비슷한 얼굴 중 구도 중심에 가까운 사람을 우선해 초점과 명암 보정의 대상을 일치시킨다.
    return faces.filter { Rect.intersects(it.bounds, crop) }.maxByOrNull { face ->
        val bounds = Rect(face.bounds).apply { intersect(crop) }
        val x = (bounds.exactCenterX() - crop.exactCenterX()) / (crop.width() / 2f)
        val y = (bounds.exactCenterY() - crop.exactCenterY()) / (crop.height() / 2f)
        bounds.width().toDouble() * bounds.height() / (1.0 + x * x + y * y)
    }
}

private fun imageFaceRegion(imageCrop: Rect, meter: CaptureResult): Rect? {
    val sensorCrop = meter[CaptureResult.SCALER_CROP_REGION]?.takeUnless { it.isEmpty } ?: return null
    val face = primaryFace(meter)?.bounds ?: return null
    val outputAspect = imageCrop.width().toFloat() / imageCrop.height()
    val width = minOf(sensorCrop.width().toFloat(), sensorCrop.height() * outputAspect)
    val height = width / outputAspect
    val left = sensorCrop.exactCenterX() - width / 2
    val top = sensorCrop.exactCenterY() - height / 2
    val bounds = Rect(
        imageCrop.left + ((face.left - left) / width * imageCrop.width()).roundToInt(),
        imageCrop.top + ((face.top - top) / height * imageCrop.height()).roundToInt(),
        imageCrop.left + ((face.right - left) / width * imageCrop.width()).roundToInt(),
        imageCrop.top + ((face.bottom - top) / height * imageCrop.height()).roundToInt(),
    )
    // 얼굴 주변의 머리카락과 배경이 피사체 밝기에 섞이는 범위를 줄인다.
    bounds.inset(bounds.width() / 5, bounds.height() / 5)
    return bounds.takeIf { it.intersect(imageCrop) }
}

internal data class CameraTone(
    val shadows: Float,
    val midtones: Float = 0f,
    val cloudContrast: Float = 0f,
    val cloudCenter: Float = 0f,
    val greenCorrection: Float = 0f,
    val highlightCompression: Float = 0f,
    val foregroundCeiling: Float? = null,
) {
    val hasAdjustment: Boolean
        get() = shadows >= 0.015f || midtones >= 0.012f || cloudContrast >= 0.25f ||
            greenCorrection >= 0.008f || highlightCompression >= 0.015f

    fun adjust(output: Float, color: Int): Float {
        val shadow = (output / 0.74f).coerceIn(0f, 1f)
        val fade = 1f - shadow
        val shadowLift = shadows * 6.75f * shadow * fade * fade
        val mid = ((output - 0.42f) / 0.28f).coerceIn(-1f, 1f)
        val midFade = 1f - mid * mid
        val midLift = midtones * midFade * midFade
        // 구름의 밝기 중심을 기준으로 명암을 양쪽으로 조금씩 벌리고 흰색 끝점은 고정한다.
        val high = ((output - cloudCenter) / minOf(0.18f, 1f - cloudCenter)).coerceIn(-1f, 1f)
        val highFade = 1f - high * high
        val contrast = cloudContrast * 0.05f * high * highFade * highFade
        val tint = if (color == TonemapCurve.CHANNEL_GREEN) -0.4f else 0.6f
        val balance = greenCorrection * tint * 4f * output * (1f - output)
        val shoulder = ((output - 0.65f) / 0.35f).coerceIn(0f, 1f)
        val foregroundWeight = foregroundCeiling?.let { ceiling ->
            val t = ((ceiling - output) / 0.14f).coerceIn(0f, 1f)
            t * t * (3f - 2f * t)
        } ?: 1f
        return (output + maxOf(shadowLift, midLift) * foregroundWeight + contrast + balance -
            highlightCompression * shoulder * shoulder).coerceIn(0f, 1f)
    }
}

internal fun TonemapCurve.adjustTones(tone: CameraTone, pointCount: Int): TonemapCurve {
    fun channel(color: Int): FloatArray {
        val original = FloatArray(getPointCount(color) * 2)
        copyColorCurve(color, original, 0)
        // 기기 곡선의 제어점이 충분하면 암부에 촘촘히 배치된 입력 위치도 보존한다.
        if (original.size / 2 in 16..pointCount) {
            for (index in 1 until original.size step 2) original[index] = tone.adjust(original[index], color)
            return original
        }
        var next = 2
        val corrected = FloatArray(pointCount * 2)
        for (point in 0 until pointCount) {
            val input = point.toFloat() / (pointCount - 1)
            while (next < original.size - 2 && original[next] < input) next += 2
            val segmentWidth = original[next] - original[next - 2]
            val fraction = if (segmentWidth > 0f) ((input - original[next - 2]) / segmentWidth).coerceIn(0f, 1f) else 0f
            val output = original[next - 1] + fraction * (original[next + 1] - original[next - 1])
            corrected[point * 2] = input
            corrected[point * 2 + 1] = tone.adjust(output, color)
        }
        return corrected
    }
    return TonemapCurve(
        channel(TonemapCurve.CHANNEL_RED),
        channel(TonemapCurve.CHANNEL_GREEN),
        channel(TonemapCurve.CHANNEL_BLUE),
    )
}
