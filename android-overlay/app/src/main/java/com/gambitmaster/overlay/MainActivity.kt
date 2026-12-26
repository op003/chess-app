package com.gambitmaster.overlay

import android.graphics.Bitmap
import android.content.Intent
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

private const val INITIAL_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

// v0.3.0: persisted state — selections survive app restarts and drive the
// one-shot overlay auto-resume after the user grants the overlay permission.
private const val PREFS_FILE = "gambit_master_prefs"
private const val KEY_BOT = "selected_bot"
private const val KEY_ERA_IDX = "era_index"
private const val KEY_ERA_VALUE = "era_value"
private const val KEY_ELO_MAIA = "elo_maia"
private const val KEY_ELO_SF = "elo_sf"
private const val KEY_ELO_VALUE = "elo_value"
private const val KEY_FEN = "last_fen"
private const val KEY_PENDING_OVERLAY = "pending_overlay_request"

class MainActivity : ComponentActivity() {
    private val api = ApiClient()
    private var calibrationPreview by mutableStateOf<Bitmap?>(null)
    private var cropVerificationMessage by mutableStateOf<String?>(null)
    private var templatesReady by mutableStateOf(false)
    private var recognizedPlacement by mutableStateOf<String?>(null)
    private var recognitionMessage by mutableStateOf<String?>(null)
    private val projectionLauncher =
        registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
            if (result.resultCode == RESULT_OK && result.data != null) {
                val intent = Intent(this, CaptureService::class.java).apply {
                    action = CaptureService.ACTION_START
                    putExtra(CaptureService.EXTRA_RESULT_CODE, result.resultCode)
                    putExtra(CaptureService.EXTRA_RESULT_DATA, result.data)
                }
                CaptureFramePipeline.consumer = { squares ->
                    val valid = squares.size == 64 && squares.all { (_, bitmap) -> bitmap.width > 0 && bitmap.height > 0 }
                    runOnUiThread {
                        cropVerificationMessage = if (valid) "ตัดภาพสำเร็จ 64/64 ช่อง" else "ผลการตัดภาพไม่ครบ: ${squares.size}/64"
                    }
                }
                CaptureFramePipeline.previewConsumer = { bitmap ->
                    // v0.2 fix: never recycle the previous preview here — Compose may still
                    // be drawing it on this frame; the old bitmap is simply replaced and GC'd.
                    runOnUiThread { calibrationPreview = bitmap }
                }
                CaptureFramePipeline.teachConsumer = { crops ->
                    val saved = TeachTemplatesStage.buildFromCrops(
                        applicationContext, crops,
                        CaptureFramePipeline.boardRegion?.flipped == true
                    )
                    runOnUiThread {
                        templatesReady = saved >= TeachTemplatesStage.REQUIRED_TEMPLATES
                        recognitionMessage = if (templatesReady)
                            "สร้างเทมเพลตหมากสำเร็จ ($saved) — กด 'อ่านกระดานอัตโนมัติ' ได้เลย"
                        else
                            "สร้างเทมเพลตได้ $saved/12 — ต้องจับภาพขณะกระดานอยู่ตำแหน่งเริ่มต้นพอดี"
                    }
                }
                CaptureFramePipeline.recognizeConsumer = { result ->
                    runOnUiThread {
                        recognizedPlacement = result.placement
                        recognitionMessage = "อ่านกระดานได้ ${result.matches}/64 ตัวหมาก — เลือกฝั่งที่ถึงตาเดินแล้วกดวิเคราะห์"
                    }
                }
                startForegroundService(intent)
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences(PREFS_FILE, MODE_PRIVATE)
        lifecycleScope.launch(Dispatchers.IO) {
            val count = PieceClassifier.loadTemplates(applicationContext)
            runOnUiThread {
                templatesReady = count >= TeachTemplatesStage.REQUIRED_TEMPLATES
                if (count > 0) recognitionMessage = "โหลดเทมเพลตหมาก $count ตัวจากเครื่องนี้แล้ว"
            }
        }
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize()) {
                    Dashboard(
                        initialBot = prefs.getString(KEY_BOT, "trained") ?: "trained",
                        initialFen = prefs.getString(KEY_FEN, INITIAL_FEN) ?: INITIAL_FEN,
                        initialEraIdx = prefs.getString(KEY_ERA_IDX, "3")?.toIntOrNull()?.coerceIn(0, 3) ?: 3,
                        initialEloMaia = prefs.getString(KEY_ELO_MAIA, "1000")?.toIntOrNull() ?: 1000,
                        initialEloSf = prefs.getString(KEY_ELO_SF, "2000")?.toIntOrNull() ?: 2000,
                        persist = { key, value -> prefs.edit().putString(key, value).apply() },
                        onLoadBots = { callback -> lifecycleScope.launch {
                            runCatching { api.getPersonalities() }
                                .onSuccess { callback(it, null) }
                                .onFailure { callback(emptyList(), it.message ?: "โหลดรายชื่อ AI ไม่สำเร็จ") }
                        } },
                        onTestMove = { bot, fen, era, elo, callback -> lifecycleScope.launch {
                            runCatching { api.getBotMove(fen = fen, personality = bot, era = era, elo = elo) }
                                .onSuccess { callback("${it.san} (${it.move}) — ${it.comment}", null) }
                                .onFailure { callback(null, it.message ?: "เรียก AI ไม่สำเร็จ") }
                        } },
                        onOverlay = { bot, fen, era, elo -> openOverlaySettingsOrStart(bot, fen, era, elo) },
                        onStartCapture = { requestScreenCapture() },
                        onStopCapture = { stopService(Intent(this, CaptureService::class.java)) },
                        preview = calibrationPreview,
                        onRequestPreview = { CaptureFramePipeline.previewRequested = true },
                        onSaveRegion = { region -> CaptureFramePipeline.boardRegion = region },
                        onVerifyCrop = {
                            cropVerificationMessage = "กำลังรอเฟรมถัดไป..."
                            CaptureFramePipeline.cropRequested = true
                        },
                        cropVerificationMessage = cropVerificationMessage,
                        templatesReady = templatesReady,
                        recognizedPlacement = recognizedPlacement,
                        recognitionMessage = recognitionMessage,
                        onTeachTemplates = {
                            CaptureFramePipeline.teachRequested = true
                            recognitionMessage = "กำลังรอเฟรมถัดไปเพื่อสร้างเทมเพลต (กระดานต้องอยู่ตำแหน่งเริ่มต้น)..."
                        },
                        onRecognize = {
                            CaptureFramePipeline.recognizeRequested = true
                            recognitionMessage = "กำลังอ่านกระดานจากเฟรมถัดไป..."
                        }
                    )
                }
            }
        }
    }

    private fun requestScreenCapture() {
        val manager = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        projectionLauncher.launch(manager.createScreenCaptureIntent())
    }

    private fun openOverlaySettingsOrStart(personality: String, fen: String, era: String?, elo: Float?) {
        val intent = Intent(this, OverlayService::class.java)
            .putExtra(OverlayService.EXTRA_PERSONALITY, personality)
            .putExtra(OverlayService.EXTRA_FEN, fen)
        if (era != null) intent.putExtra(OverlayService.EXTRA_ERA, era)
        if (elo != null) intent.putExtra(OverlayService.EXTRA_ELO, elo)
        if (Settings.canDrawOverlays(this)) {
            startService(intent)
        } else {
            // v0.3.0: remember the request — the next onResume with the permission
            // granted fires this exact intent once (auto-resume, no second tap).
            getSharedPreferences(PREFS_FILE, MODE_PRIVATE)
                .edit().putBoolean(KEY_PENDING_OVERLAY, true).apply()
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
        }
    }

    override fun onResume() {
        super.onResume()
        val prefs = getSharedPreferences(PREFS_FILE, MODE_PRIVATE)
        if (Settings.canDrawOverlays(this) && prefs.getBoolean(KEY_PENDING_OVERLAY, false)) {
            // One-shot guard: clear the flag BEFORE firing so rotation/recreate
            // (onResume runs again) cannot repeat the auto-start.
            prefs.edit().putBoolean(KEY_PENDING_OVERLAY, false).apply()
            val intent = Intent(this, OverlayService::class.java)
                .putExtra(OverlayService.EXTRA_PERSONALITY, prefs.getString(KEY_BOT, "trained") ?: "trained")
                .putExtra(OverlayService.EXTRA_FEN, prefs.getString(KEY_FEN, INITIAL_FEN) ?: INITIAL_FEN)
            prefs.getString(KEY_ERA_VALUE, null)?.takeIf { it.isNotBlank() }?.let {
                intent.putExtra(OverlayService.EXTRA_ERA, it)
            }
            prefs.getString(KEY_ELO_VALUE, null)?.toFloatOrNull()?.let {
                intent.putExtra(OverlayService.EXTRA_ELO, it)
            }
            startService(intent)
        }
    }

    override fun onDestroy() {
        calibrationPreview?.let { if (!it.isRecycled) it.recycle() }
        calibrationPreview = null
        super.onDestroy()
    }
}

@Composable
private fun Dashboard(
    initialBot: String,
    initialFen: String,
    initialEraIdx: Int,
    initialEloMaia: Int,
    initialEloSf: Int,
    persist: (String, String) -> Unit,
    onLoadBots: ((List<BotPersonality>, String?) -> Unit) -> Unit,
    onTestMove: (String, String, String?, Float?, (String?, String?) -> Unit) -> Unit,
    onOverlay: (String, String, String?, Float?) -> Unit,
    onStartCapture: () -> Unit,
    onStopCapture: () -> Unit,
    preview: Bitmap?,
    onRequestPreview: () -> Unit,
    onSaveRegion: (BoardRegion) -> Unit,
    onVerifyCrop: () -> Unit,
    cropVerificationMessage: String?,
    templatesReady: Boolean,
    recognizedPlacement: String?,
    recognitionMessage: String?,
    onTeachTemplates: () -> Unit,
    onRecognize: () -> Unit
) {
    var bots by remember { mutableStateOf(emptyList<BotPersonality>()) }
    var selected by remember { mutableStateOf(initialBot) }
    var fen by remember { mutableStateOf(initialFen) }
    var loading by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("กำลังโหลดรายชื่อ AI") }
    var error by remember { mutableStateOf<String?>(null) }
    var calibrationOpen by remember { mutableStateOf(false) }
    var continuousAnalysis by remember { mutableStateOf(false) }
    var continuousStatus by remember { mutableStateOf("โหมดต่อเนื่องปิดอยู่") }
    val eras = listOf("prodigy", "grandmaster", "champion", "world")
    var eraIdx by remember { mutableStateOf(initialEraIdx) } // world 1972 default
    // v0.3.0: Elo dials — backend already clamps (Maia 500-2600, SF 1320-2850)
    var eloMaia by remember { mutableStateOf(initialEloMaia) }
    var eloSf by remember { mutableStateOf(initialEloSf) }

    // Persist selections so restarts restore them and the one-shot overlay
    // auto-resume can fire the FULL button intent (personality/fen/era/elo).
    LaunchedEffect(selected, eraIdx, eloMaia, eloSf) {
        persist(KEY_BOT, selected)
        persist(KEY_ERA_IDX, eraIdx.toString())
        persist(KEY_ERA_VALUE, if (selected == "fischer") eras[eraIdx] else "")
        persist(KEY_ELO_MAIA, eloMaia.toString())
        persist(KEY_ELO_SF, eloSf.toString())
        persist(KEY_ELO_VALUE, when (selected) {
            "maia3" -> eloMaia.toString()
            "stockfish" -> eloSf.toString()
            else -> ""
        })
    }
    LaunchedEffect(fen) { persist(KEY_FEN, fen) }

    val currentElo: Float? = when (selected) {
        "maia3" -> eloMaia.toFloat()
        "stockfish" -> eloSf.toFloat()
        else -> null
    }
    val latestPlacement by rememberUpdatedState(recognizedPlacement)
    val latestFen by rememberUpdatedState(fen)
    val latestBot by rememberUpdatedState(selected)
    val latestEra by rememberUpdatedState(if (selected == "fischer") eras[eraIdx] else null)
    val latestElo by rememberUpdatedState(currentElo)
    val latestOnRecognize by rememberUpdatedState(onRecognize)
    val latestOnOverlay by rememberUpdatedState(onOverlay)
    var calibrationSaved by remember { mutableStateOf<String?>(null) }
    val fenError = remember(fen) { FenValidator.validate(fen) }

    LaunchedEffect(recognizedPlacement) {
        recognizedPlacement?.let { fen = "$it w - - 0 1" }
    }

    LaunchedEffect(continuousAnalysis) {
        if (!continuousAnalysis) return@LaunchedEffect
        var previousPlacement: String? = null
        var unchangedPasses = 0
        continuousStatus = "กำลังวิเคราะห์ต่อเนื่อง ทุกประมาณ 2 วินาที"
        while (continuousAnalysis) {
            latestOnRecognize()
            kotlinx.coroutines.delay(1_400)
            val placement = latestPlacement
            if (placement.isNullOrBlank()) {
                continuousStatus = "ยังอ่านกระดานไม่ได้ — ตรวจภาพ/เทมเพลต/กรอบกระดาน"
            } else if (placement == previousPlacement) {
                unchangedPasses++
                continuousStatus = "ตำแหน่งไม่เปลี่ยน ($unchangedPasses/2)"
                if (unchangedPasses >= 2) {
                    continuousAnalysis = false
                    continuousStatus = "หยุดอัตโนมัติ: กระดานไม่เปลี่ยน 2 รอบ"
                    break
                }
            } else {
                unchangedPasses = 0
                previousPlacement = placement
                val fields = latestFen.trim().split(Regex("\\s+"))
                if (fields.size == 6) {
                    val nextFen = (listOf(placement) + fields.drop(1)).joinToString(" ")
                    if (FenValidator.validate(nextFen) == null) {
                        continuousStatus = "พบตำแหน่งใหม่ — ส่งให้ AI วิเคราะห์"
                        latestOnOverlay(latestBot, nextFen, latestEra, latestElo)
                    } else {
                        continuousStatus = "FEN ที่อ่านได้ไม่ผ่านการตรวจ: ${FenValidator.validate(nextFen)}"
                    }
                } else {
                    continuousStatus = "กรุณากรอก FEN 6 ช่องและยืนยันตาเดิน/สิทธิ์เข้าป้อมก่อน"
                }
            }
            kotlinx.coroutines.delay(600)
        }
    }

    LaunchedEffect(Unit) {
        loading = true
        onLoadBots { list, problem ->
            bots = list
            error = problem
            message = if (problem == null) "พบ AI ${list.size} รูปแบบ" else problem
            loading = false
        }
    }

    if (calibrationOpen && preview != null) {
        Column(Modifier.fillMaxSize()) {
            BoardCalibrationScreen(
                preview = preview,
                onRequestNewFrame = onRequestPreview,
                onSave = { region ->
                    onSaveRegion(region)
                    calibrationSaved = region.toString()
                    calibrationOpen = false
                },
                modifier = Modifier.weight(1f)
            )
            OutlinedButton(onClick = { calibrationOpen = false }) { Text("กลับหน้าแรก") }
        }
        return
    }

    Column(
        modifier = Modifier.fillMaxSize().padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text("♟ Gambit Master", style = MaterialTheme.typography.headlineMedium)
        Text("Android companion · Railway Backend")
        Text(message)
        if (loading) CircularProgressIndicator()
        if (error != null) Text("ข้อผิดพลาด: $error", color = MaterialTheme.colorScheme.error)

        LazyColumn(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(bots) { bot ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Row(modifier = Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        RadioButton(selected = selected == bot.id, onClick = { selected = bot.id })
                        Column(modifier = Modifier.weight(1f)) {
                            Text(bot.name, style = MaterialTheme.typography.titleMedium)
                            Text(bot.description, style = MaterialTheme.typography.bodySmall)
                            Text("ID: ${bot.id} · Depth ${bot.defaultDepth}")
                        }
                    }
                }
            }
        }

        if (selected == "fischer") {
            Text("Era ของ Bobby Fischer:", style = MaterialTheme.typography.titleSmall)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                eras.forEachIndexed { index, era ->
                    FilterChip(
                        selected = eraIdx == index,
                        onClick = { eraIdx = index },
                        label = { Text(era) }
                    )
                }
            }
        }

        // v0.3.0: Elo dials (backend clamps: Maia 500-2600, SF 1320-2850)
        if (selected == "maia3" || selected == "stockfish") {
            val (eloLabel, eloRange, eloValue) = if (selected == "maia3")
                Triple("Elo ของ Maia-3 (มนุษย์)", 500f..2600f, eloMaia)
            else Triple("Elo ของ Stockfish 17", 1320f..2850f, eloSf)
            Text("$eloLabel: ${"%,d".format(eloValue)}", style = MaterialTheme.typography.titleSmall)
            Slider(
                value = eloValue.toFloat(),
                onValueChange = { v ->
                    if (selected == "maia3") eloMaia = v.toInt() else eloSf = v.toInt()
                },
                valueRange = eloRange,
                steps = if (selected == "maia3") 41 else 29
            )
        }

        Text("ตำแหน่งกระดาน (FEN)", style = MaterialTheme.typography.titleMedium)
        OutlinedTextField(
            value = fen,
            onValueChange = { fen = it },
            modifier = Modifier.fillMaxWidth(),
            minLines = 2,
            maxLines = 4,
            label = { Text("วาง FEN จากกระดานหรือเครื่องมือวิเคราะห์") },
            isError = fenError != null,
            supportingText = { Text(fenError ?: "ตรวจรูปแบบ FEN ผ่านแล้ว · ตรวจความถูกต้องของเกมอีกครั้งก่อนวิเคราะห์") }
        )

        OutlinedButton(
            modifier = Modifier.fillMaxWidth(),
            onClick = { loading = true; onLoadBots { list, problem ->
                bots = list; error = problem
                message = if (problem == null) "พบ AI ${list.size} รูปแบบ" else problem
                loading = false
            } }
        ) { Text("โหลดรายชื่อ AI ใหม่") }

        Button(
            modifier = Modifier.fillMaxWidth(),
            onClick = { onTestMove(selected, fen, if (selected == "fischer") eras[eraIdx] else null, currentElo) { result, problem ->
                message = result ?: "ทดสอบไม่สำเร็จ"
                error = problem
            } },
            enabled = bots.isNotEmpty() && fenError == null
        ) { Text("วิเคราะห์ / ทดสอบ AI") }

        Button(
            modifier = Modifier.fillMaxWidth(),
            onClick = { onOverlay(selected, fen, if (selected == "fischer") eras[eraIdx] else null, currentElo) },
            enabled = bots.isNotEmpty() && fenError == null
        ) { Text("เปิดหน้าต่างลอยด้วยตำแหน่งนี้") }

        OutlinedButton(modifier = Modifier.fillMaxWidth(), onClick = onStartCapture) {
            Text("เริ่มจับภาพหน้าจอ (ต้องอนุญาตก่อน)")
        }
        OutlinedButton(modifier = Modifier.fillMaxWidth(), onClick = onStopCapture) {
            Text("หยุดจับภาพหน้าจอ")
        }
        OutlinedButton(
            modifier = Modifier.fillMaxWidth(),
            onClick = { onRequestPreview(); calibrationOpen = true }
        ) { Text("เปิด Calibration / ขอภาพตัวอย่าง") }
        if (preview == null) Text("กดขอภาพตัวอย่าง แล้วรอเฟรมจากการจับภาพหน้าจอ")
        if (calibrationSaved != null) OutlinedButton(onClick = onVerifyCrop) {
            Text("ตรวจการตัด 64 ช่องจากเฟรมถัดไป")
        }
        cropVerificationMessage?.let { Text(it) }
        calibrationSaved?.let { Text("บันทึกกรอบแล้ว: $it") }

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(
                onClick = { continuousAnalysis = true },
                enabled = templatesReady && calibrationSaved != null && !continuousAnalysis && fenError == null
            ) { Text("เริ่มวิเคราะห์ต่อเนื่อง") }
            OutlinedButton(onClick = { continuousAnalysis = false; continuousStatus = "หยุดโดยผู้ใช้" }, enabled = continuousAnalysis) {
                Text("หยุด")
            }
        }
        Text(continuousStatus, style = MaterialTheme.typography.bodySmall)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = onTeachTemplates, enabled = !templatesReady) {
                Text(if (templatesReady) "เทมเพลตพร้อม ✓" else "สร้างเทมเพลต (ตำแหน่งเริ่มต้น)")
            }
            Button(onClick = onRecognize, enabled = templatesReady) { Text("อ่านกระดานอัตโนมัติ") }
        }
        recognitionMessage?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
        Text(
            "หมายเหตุ v0.3: แอปจำ bot/FEN/era/Elo ที่เลือกไว้ทั้งหมด · ขอสิทธิหน้าต่างลอยแล้วกลับเข้าแอป ระบบจะเปิด overlay ให้เองหนึ่งครั้ง · Elo slider ใช้ได้กับ Maia-3 (500-2600) และ Stockfish (1320-2850) · จับภาพตำแหน่งเริ่มต้น 1 ครั้งเพื่อ 'สร้างเทมเพลต' แล้ว 'อ่านกระดานอัตโนมัติ' จะเดาหมากจากภาพ (ฝั่งเดิน/ป้อม/en passant ต้องยืนยันเอง) · ห้ามใช้คำแนะนำจาก AI ในการแข่งขันสดที่ห้ามใช้เครื่องช่วย"
        )
    }
}
