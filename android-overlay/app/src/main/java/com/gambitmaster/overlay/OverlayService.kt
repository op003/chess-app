package com.gambitmaster.overlay

import android.app.Service
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.os.IBinder
import android.view.Gravity
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch

class OverlayService : Service() {
    companion object {
        const val EXTRA_PERSONALITY = "personality"
        const val EXTRA_FEN = "fen"
        const val EXTRA_ERA = "era"
        const val EXTRA_ELO = "elo"
        private const val START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    }

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var windowManager: WindowManager? = null
    private var panel: LinearLayout? = null
    private var status: TextView? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val personality = intent?.getStringExtra(EXTRA_PERSONALITY) ?: "trained"
        val fen = intent?.getStringExtra(EXTRA_FEN) ?: START_FEN
        val era = intent?.getStringExtra(EXTRA_ERA)
        val elo = intent?.getFloatExtra(EXTRA_ELO, 0f)?.takeIf { it > 0 }
        if (FenValidator.validate(fen) != null) {
            status?.text = "FEN ไม่ถูกต้อง: ${FenValidator.validate(fen)}"
            return START_NOT_STICKY
        }
        status?.text = "กำลังวิเคราะห์..."
        serviceScope.launch {
            runCatching { ApiClient().getBotMove(fen, personality, era = era, elo = elo) }
                .onSuccess { move ->
                    val eloPart = elo?.let { "  ·  Elo ${it.toInt()}" } ?: ""
                    val bookPart = if (move.isBook) "\n📚 In theory: ${move.bookName ?: "book"}" else ""
                    status?.text = "${move.san}  ·  ${move.move}\nEval: ${move.evalCp / 100.0} pawns$eloPart  ·  Depth ${move.depth}\n${move.comment}$bookPart"
                    // v0.3.1: multi-line analysis appended under the best move
                    val lineEngine = when (personality) {
                        "stockfish" -> "stockfish"
                        "maia3" -> "maia"
                        else -> null
                    }
                    if (lineEngine != null) {
                        runCatching {
                            ApiClient().getAnalysisLines(fen, lines = 3, engine = lineEngine, elo = elo)
                        }.onSuccess { lines ->
                            if (lines.isNotEmpty()) {
                                val rendered = lines.joinToString("\n") { l ->
                                    val tail = l.share?.let { " (${(it * 100).toInt()}%)" }
                                        ?: l.evalCp?.let { " (${it / 100.0})" } ?: ""
                                    "${l.multipv}. ${l.san}$tail"
                                }
                                status?.text = "${status?.text}\n———\n$rendered"
                            }
                        }
                    }
                }
                .onFailure { status?.text = "วิเคราะห์ไม่สำเร็จ: ${it.message}" }
        }
        return START_NOT_STICKY
    }

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(18, 14, 18, 14)
            setBackgroundColor(0xEE18212F.toInt())
            elevation = 12f
        }
        val heading = TextView(this).apply {
            text = "♟ Gambit Master · Analysis"
            setTextColor(Color.WHITE)
            textSize = 14f
        }
        status = TextView(this).apply {
            text = "รอข้อมูลตำแหน่ง..."
            setTextColor(Color.WHITE)
            textSize = 13f
            setPadding(0, 8, 0, 0)
        }
        root.addView(heading)
        root.addView(status)
        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply { gravity = Gravity.TOP or Gravity.END; x = 20; y = 150 }
        windowManager?.addView(root, params)
        panel = root
    }

    override fun onDestroy() {
        panel?.let { windowManager?.removeView(it) }
        panel = null
        serviceScope.cancel()
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
