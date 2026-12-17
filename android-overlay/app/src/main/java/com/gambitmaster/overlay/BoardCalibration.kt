package com.gambitmaster.overlay

import android.graphics.Bitmap
import android.graphics.Rect
import android.media.Image
import java.nio.ByteBuffer

/** Normalized board bounds relative to the captured frame (0.0..1.0). */
data class BoardRegion(
    val left: Float,
    val top: Float,
    val right: Float,
    val bottom: Float,
    val flipped: Boolean = false
) {
    fun validate(): String? {
        if (listOf(left, top, right, bottom).any { !it.isFinite() || it !in 0f..1f })
            return "พิกัดต้องอยู่ระหว่าง 0 ถึง 1"
        if (right <= left || bottom <= top) return "กรอบกระดานมีขนาดไม่ถูกต้อง"
        return null
    }
}

/** Pixel coordinates for one square, in screen order (top-left to bottom-right). */
data class BoardSquare(val row: Int, val column: Int, val bounds: Rect) {
    val algebraic: String
        get() = "${'a' + column}${8 - row}"
}

object BoardCalibration {
    fun squares(region: BoardRegion, frameWidth: Int, frameHeight: Int): List<BoardSquare> {
        require(region.validate() == null) { region.validate() ?: "Invalid board region" }
        require(frameWidth > 0 && frameHeight > 0)
        val left = (region.left * frameWidth).toInt()
        val top = (region.top * frameHeight).toInt()
        val right = (region.right * frameWidth).toInt()
        val bottom = (region.bottom * frameHeight).toInt()
        val pixelWidth = right - left
        val pixelHeight = bottom - top
        if (kotlin.math.abs(pixelWidth - pixelHeight) > maxOf(pixelWidth, pixelHeight) * 0.04f)
            throw IllegalArgumentException("กรอบกระดานต้องเป็นสี่เหลี่ยมจัตุรัสในพิกเซลจริง")
        val cellW = (right - left).toFloat() / 8f
        val cellH = (bottom - top).toFloat() / 8f
        return (0 until 8).flatMap { screenRow ->
            (0 until 8).map { screenCol ->
                val row = if (region.flipped) 7 - screenRow else screenRow
                val col = if (region.flipped) 7 - screenCol else screenCol
                val x0 = left + (screenCol * cellW).toInt()
                val y0 = top + (screenRow * cellH).toInt()
                val x1 = left + ((screenCol + 1) * cellW).toInt()
                val y1 = top + ((screenRow + 1) * cellH).toInt()
                BoardSquare(row, col, Rect(x0, y0, x1, y1))
            }
        }.sortedWith(compareBy<BoardSquare> { it.row }.thenBy { it.column })
    }
}

/**
 * Crops all 64 squares from an RGBA_8888 Image. Caller owns and MUST close Image
 * after this method returns; returned Bitmaps are independent copies.
 */
object BoardFrameCropper {
    fun crop(image: Image, region: BoardRegion): List<Pair<BoardSquare, Bitmap>> {
        require(region.validate() == null) { region.validate() ?: "Invalid board region" }
        val plane = image.planes.first()
        val buffer: ByteBuffer = plane.buffer
        val pixelStride = plane.pixelStride
        val rowStride = plane.rowStride
        val squares = BoardCalibration.squares(region, image.width, image.height)
        return squares.map { square ->
            val rect = square.bounds
            val bitmap = Bitmap.createBitmap(rect.width(), rect.height(), Bitmap.Config.ARGB_8888)
            val pixels = IntArray(rect.width() * rect.height())
            for (y in rect.top until rect.bottom) {
                for (x in rect.left until rect.right) {
                    val offset = y * rowStride + x * pixelStride
                    val red = buffer.get(offset).toInt() and 0xff
                    val green = buffer.get(offset + 1).toInt() and 0xff
                    val blue = buffer.get(offset + 2).toInt() and 0xff
                    val alpha = buffer.get(offset + 3).toInt() and 0xff
                    pixels[(y - rect.top) * rect.width() + (x - rect.left)] =
                        (alpha shl 24) or (red shl 16) or (green shl 8) or blue
                }
            }
            bitmap.setPixels(pixels, 0, rect.width(), 0, 0, rect.width(), rect.height())
            square to bitmap
        }
    }
}

/**
 * In-process frame handoff. Consumer must finish synchronously and release every Bitmap
 * before returning. ImageReader Image is always closed by CaptureService after callback.
 */
object CaptureFramePipeline {
    @Volatile var boardRegion: BoardRegion? = null
    @Volatile var consumer: ((List<Pair<BoardSquare, Bitmap>>) -> Unit)? = null
    @Volatile var previewConsumer: ((Bitmap) -> Unit)? = null
    @Volatile var previewRequested: Boolean = false
    @Volatile var cropRequested: Boolean = false
    @Volatile var teachRequested: Boolean = false
    @Volatile var teachConsumer: ((List<Pair<BoardSquare, Bitmap>>) -> Unit)? = null
    @Volatile var recognizeRequested: Boolean = false
    @Volatile var recognizeConsumer: ((BoardRecognitionStage.RecognizedBoard) -> Unit)? = null

    fun process(image: Image) {
        if (previewRequested) {
            previewRequested = false
            previewConsumer?.let { callback ->
                val preview = copyFrame(image)
                callback(preview) // Receiver owns and must recycle this preview Bitmap.
            }
        }
        if (!cropRequested && !teachRequested && !recognizeRequested) return
        val region = boardRegion ?: return
        val crops = BoardFrameCropper.crop(image, region)
        try {
            if (cropRequested) {
                cropRequested = false
                consumer?.invoke(crops)
            }
            if (teachRequested) {
                teachRequested = false
                teachConsumer?.invoke(crops)
            }
            if (recognizeRequested) {
                recognizeRequested = false
                val result = BoardRecognitionStage.recognizeFromCrops(crops)
                if (result != null) recognizeConsumer?.invoke(result)
            }
        } finally {
            crops.forEach { (_, bitmap) -> if (!bitmap.isRecycled) bitmap.recycle() }
        }
    }

    private fun copyFrame(image: Image): Bitmap {
        val plane = image.planes.first()
        val buffer = plane.buffer
        val pixels = IntArray(image.width * image.height)
        for (y in 0 until image.height) for (x in 0 until image.width) {
            val offset = y * plane.rowStride + x * plane.pixelStride
            val r = buffer.get(offset).toInt() and 0xff
            val g = buffer.get(offset + 1).toInt() and 0xff
            val b = buffer.get(offset + 2).toInt() and 0xff
            val a = buffer.get(offset + 3).toInt() and 0xff
            pixels[y * image.width + x] = (a shl 24) or (r shl 16) or (g shl 8) or b
        }
        return Bitmap.createBitmap(image.width, image.height, Bitmap.Config.ARGB_8888).apply {
            setPixels(pixels, 0, image.width, 0, 0, image.width, image.height)
        }
    }
}
