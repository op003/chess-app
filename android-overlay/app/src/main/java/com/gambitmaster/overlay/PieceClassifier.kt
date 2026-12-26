package com.gambitmaster.overlay

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory

/**
 * Deterministic template-matching piece classifier (app v0.2).
 *
 * Templates are 12 PNGs named wp/wn/wb/wr/wq/wk and bp/bn/bb/br/bq/bk, loaded from
 * filesDir/pieces first (created by TeachTemplatesStage from the user's own screen —
 * exact theme/DPI match), falling back to bundled assets/pieces.
 *
 * Matching: square crop -> downscale to TEMPLATE_PX -> composite over mid-gray ->
 * grayscale -> brightness/contrast normalize -> normalized cross-correlation against
 * every template. Empty squares (uniform board color) are rejected by a variance gate.
 */
object PieceClassifier {
    const val TEMPLATE_PX = 48
    private const val MATCH_THRESHOLD = 0.55f
    private const val EMPTY_STD_THRESHOLD = 12f

    class Template(val fenChar: Char, val gray: FloatArray)

    @Volatile private var templates: List<Template> = emptyList()

    fun isReady(): Boolean = templates.isNotEmpty()

    fun templateCount(): Int = templates.size

    /** Returns the number of templates loaded (12 = full set). Call on a worker thread. */
    fun loadTemplates(context: Context): Int {
        val loaded = mutableListOf<Template>()
        val seen = mutableSetOf<String>()
        // filesDir templates (taught from the user's own screen) win over bundled assets.
        val dir = java.io.File(context.filesDir, "pieces")
        if (dir.isDirectory) dir.listFiles { f -> f.name.endsWith(".png") }?.forEach { f ->
            val key = f.nameWithoutExtension
            val bmp = BitmapFactory.decodeFile(f.absolutePath) ?: return@forEach
            addTemplate(loaded, seen, key, bmp)
        }
        try {
            val assets = context.assets.list("pieces") ?: emptyArray()
            for (name in assets.filter { it.endsWith(".png") }) {
                val key = name.removeSuffix(".png")
                if (key in seen) continue
                val bmp = context.assets.open("pieces/$name").use { BitmapFactory.decodeStream(it) } ?: continue
                addTemplate(loaded, seen, key, bmp)
            }
        } catch (_: Exception) {
            // No bundled templates — taught templates alone are enough.
        }
        templates = loaded
        return loaded.size
    }

    private fun addTemplate(loaded: MutableList<Template>, seen: MutableSet<String>, key: String, bmp: Bitmap) {
        val fenChar = templateKeyToFenChar(key) ?: run { bmp.recycle(); return }
        val gray = toNormalizedGray(bmp)
        bmp.recycle()
        loaded.add(Template(fenChar, gray))
        seen.add(key)
    }

    /** "wp" -> 'P', "bk" -> 'k'. Null for unknown keys. */
    fun templateKeyToFenChar(key: String): Char? {
        if (key.length != 2) return null
        val color = key[0]
        val piece = key[1]
        if (color !in "wb" || piece !in "pnbrqk") return null
        return if (color == 'w') piece.uppercaseChar() else piece
    }

    /** FEN piece char ('P'..'K' white, 'p'..'k' black) or null when empty/unrecognized. */
    fun classify(square: Bitmap): Char? = classifyWithScore(square).first

    /**
     * v0.4.0: classify + the raw NCC confidence (0f when the empty-square gate
     * rejects the square or nothing crosses MATCH_THRESHOLD). Powers the
     * per-square confidence grid / manual fix UI.
     */
    fun classifyWithScore(square: Bitmap): Pair<Char?, Float> {
        val current = templates
        if (current.isEmpty()) return null to 0f
        val gray = toNormalizedGray(square)
        // Empty-square gate: a bare board square is almost uniform in brightness.
        var mean = 0f
        for (v in gray) mean += v
        mean /= gray.size
        var variance = 0f
        for (v in gray) variance += (v - mean) * (v - mean)
        val std = kotlin.math.sqrt(variance / gray.size)
        if (std < EMPTY_STD_THRESHOLD) return null to 0f

        var best = MATCH_THRESHOLD
        var bestChar: Char? = null
        for (template in current) {
            var dot = 0f
            for (i in gray.indices) dot += gray[i] * template.gray[i]
            if (dot > best) { best = dot; bestChar = template.fenChar }
        }
        return bestChar to if (bestChar != null) best else 0f
    }

    /**
     * Downscale to TEMPLATE_PX, composite alpha over mid-gray (template corners are
     * transparent), grayscale, then normalize to mean 0 / std 1. NCC-ready vector.
     */
    private fun toNormalizedGray(bitmap: Bitmap): FloatArray {
        val scaled = if (bitmap.width == TEMPLATE_PX && bitmap.height == TEMPLATE_PX) bitmap
        else Bitmap.createScaledBitmap(bitmap, TEMPLATE_PX, TEMPLATE_PX, true)
        val pixels = IntArray(TEMPLATE_PX * TEMPLATE_PX)
        scaled.getPixels(pixels, 0, TEMPLATE_PX, 0, 0, TEMPLATE_PX, TEMPLATE_PX)
        val gray = FloatArray(pixels.size)
        var sum = 0f
        for (i in pixels.indices) {
            val p = pixels[i]
            val alpha = (p ushr 24) and 0xff
            val r = (p shr 16) and 0xff
            val g = (p shr 8) and 0xff
            val b = p and 0xff
            // composite over 128 gray so transparent corners contribute a neutral constant
            val cr = (r * alpha + 128 * (255 - alpha)) / 255
            val cg = (g * alpha + 128 * (255 - alpha)) / 255
            val cb = (b * alpha + 128 * (255 - alpha)) / 255
            val lum = 0.299f * cr + 0.587f * cg + 0.114f * cb
            gray[i] = lum
            sum += lum
        }
        if (scaled !== bitmap) scaled.recycle()
        var mean = sum / gray.size
        var variance = 0f
        for (v in gray) variance += (v - mean) * (v - mean)
        val std = kotlin.math.sqrt(variance / gray.size).coerceAtLeast(1e-4f)
        for (i in gray.indices) gray[i] = (gray[i] - mean) / std
        return gray
    }
}
