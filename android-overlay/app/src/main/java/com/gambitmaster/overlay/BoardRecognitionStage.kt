package com.gambitmaster.overlay

import android.content.Context
import android.graphics.Bitmap
import android.media.Image

/**
 * Builds the 12 piece templates from a capture of a REAL start position on the user's
 * own screen (app v0.2 "teach mode"). This matches the user's exact board theme, piece
 * style, and screen DPI — no bundled artwork is required.
 *
 * Standard start position ranks (independent of board orientation):
 *   rank 8 = black back rank rnbqkbnr · rank 7 = black pawns
 *   rank 2 = white pawns · rank 1 = white back rank
 * [BoardSquare.row] is already orientation-aware (row 0 = rank 8 normally, rank 1 when
 * the calibrated board is flipped), so rank = 8 - row, or row + 1 when flipped.
 */
object TeachTemplatesStage {
    const val REQUIRED_TEMPLATES = 12

    private val BACK_RANK = mapOf(
        0 to 'r', 1 to 'n', 2 to 'b', 3 to 'q', 4 to 'k', 5 to 'b', 6 to 'n', 7 to 'r'
    )

    /** Saves template PNGs into filesDir/pieces. Returns how many of the 12 were captured. */
    fun buildFromCrops(context: Context, crops: List<Pair<BoardSquare, Bitmap>>, flipped: Boolean): Int {
        val dir = java.io.File(context.filesDir, "pieces")
        dir.mkdirs()
        var saved = 0
        crops.forEach { (square, bitmap) ->
            val rank = if (flipped) square.row + 1 else 8 - square.row
            val piece: Char? = when (rank) {
                8 -> BACK_RANK[square.column]
                7 -> 'p'
                2 -> 'p'
                1 -> BACK_RANK[square.column]
                else -> null
            }
            if (piece == null) return@forEach
            val color = if (rank == 1 || rank == 2) 'w' else 'b'
            try {
                val scaled = Bitmap.createScaledBitmap(
                    bitmap, PieceClassifier.TEMPLATE_PX * 2, PieceClassifier.TEMPLATE_PX * 2, true
                )
                java.io.File(dir, "$color$piece.png").outputStream().use { stream ->
                    scaled.compress(Bitmap.CompressFormat.PNG, 100, stream)
                }
                if (scaled !== bitmap) scaled.recycle()
                saved++
            } catch (_: Exception) {
                // A single failed template must not abort the teach pass.
            }
        }
        return saved
    }
}

/**
 * Full recognition pass: crop all 64 squares of the calibrated region and classify each
 * one into a FEN placement string (ranks 8..1, '/'-separated, digits for empties).
 * Side to move / castling / en passant are NOT inferable from a single image — the user
 * confirms those in the main screen before calling /api/bot/move.
 */
object BoardRecognitionStage {
    data class RecognizedBoard(val placement: String, val matches: Int)

    /** Full pass from a raw capture frame (crops internally). */
    fun recognize(image: Image, region: BoardRegion): RecognizedBoard? {
        if (!PieceClassifier.isReady()) return null
        val crops = BoardFrameCropper.crop(image, region)
        try {
            return recognizeFromCrops(crops)
        } finally {
            crops.forEach { (_, bitmap) -> if (!bitmap.isRecycled) bitmap.recycle() }
        }
    }

    /** Recognition from already-cropped squares; caller keeps ownership of the bitmaps. */
    fun recognizeFromCrops(crops: List<Pair<BoardSquare, Bitmap>>): RecognizedBoard? {
        if (!PieceClassifier.isReady() || crops.size != 64) return null
        var matches = 0
        val ranks = (0 until 8).map { row -> placementForRank(crops, row).also { (_, m) -> matches += m } }
        return RecognizedBoard(ranks.joinToString("/"), matches)
    }

    /** One rank string + how many squares got a piece classification. */
    private fun placementForRank(crops: List<Pair<BoardSquare, Bitmap>>, row: Int): Pair<String, Int> {
        var empty = 0
        var pieces = 0
        val sb = StringBuilder()
        for (col in 0 until 8) {
            val crop = crops.firstOrNull { it.first.row == row && it.first.column == col }
            val piece = crop?.let { PieceClassifier.classify(it.second) }
            if (piece == null) {
                empty++
            } else {
                pieces++
                if (empty > 0) { sb.append(empty); empty = 0 }
                sb.append(piece)
            }
        }
        if (empty > 0) sb.append(empty)
        return sb.toString() to pieces
    }
}
