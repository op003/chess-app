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
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.OutlinedTextField
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private val api = ApiClient()
    private var calibrationPreview by mutableStateOf<Bitmap?>(null)
    private var cropVerificationMessage by mutableStateOf<String?>(null)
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
                    runOnUiThread {
                        calibrationPreview?.recycle()
                        calibrationPreview = bitmap
                    }
                }
                startForegroundService(intent)
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize()) {
                    Dashboard(
                        onLoadBots = { callback -> lifecycleScope.launch {
                            runCatching { api.getPersonalities() }
                                .onSuccess { callback(it, null) }
                                .onFailure { callback(emptyList(), it.message ?: "โหลดรายชื่อ AI ไม่สำเร็จ") }
                        } },
                        onTestMove = { bot, callback -> lifecycleScope.launch {
                            runCatching {
                                api.getBotMove(
                                    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                                    personality = bot
                                )
                            }.onSuccess { callback("${it.san} (${it.move}) — ${it.comment}", null) }
                                .onFailure { callback(null, it.message ?: "เรียก AI ไม่สำเร็จ") }
                        } },
                        onOverlay = { bot -> openOverlaySettingsOrStart(bot) },
                        onStartCapture = { requestScreenCapture() },
                        onStopCapture = { stopService(Intent(this, CaptureService::class.java)) },
                        preview = calibrationPreview,
                        onRequestPreview = { CaptureFramePipeline.previewRequested = true },
                        onSaveRegion = { region -> CaptureFramePipeline.boardRegion = region },
                        onVerifyCrop = {
                            cropVerificationMessage = "กำลังรอเฟรมถัดไป..."
                            CaptureFramePipeline.cropRequested = true
                        },
                        cropVerificationMessage = cropVerificationMessage
                    )
                }
            }
        }
    }

    private fun requestScreenCapture() {
        val manager = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        projectionLauncher.launch(manager.createScreenCaptureIntent())
    }

    private fun openOverlaySettingsOrStart(personality: String) {
        if (Settings.canDrawOverlays(this)) {
            startService(Intent(this, OverlayService::class.java).putExtra(OverlayService.EXTRA_PERSONALITY, personality))
        } else {
            startActivity(
                Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName"))
            )
        }
    }
}

@Composable
private fun Dashboard(
    onLoadBots: ((List<BotPersonality>, String?) -> Unit) -> Unit,
    onTestMove: (String, (String?, String?) -> Unit) -> Unit,
    onOverlay: (String) -> Unit,
    onStartCapture: () -> Unit,
    onStopCapture: () -> Unit,
    preview: Bitmap?,
    onRequestPreview: () -> Unit,
    onSaveRegion: (BoardRegion) -> Unit,
    onVerifyCrop: () -> Unit,
    cropVerificationMessage: String?
) {
    var bots by remember { mutableStateOf(emptyList<BotPersonality>()) }
    var selected by remember { mutableStateOf("trained") }
    var loading by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("กำลังโหลดรายชื่อ AI") }
    var error by remember { mutableStateOf<String?>(null) }
    var calibrationOpen by remember { mutableStateOf(false) }
    var calibrationSaved by remember { mutableStateOf<String?>(null) }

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
            onClick = { onTestMove(selected) { result, problem ->
                message = result ?: "ทดสอบไม่สำเร็จ"
                error = problem
            } },
            enabled = bots.isNotEmpty()
        ) { Text("ทดสอบให้ AI เดิน 1 ตา") }

        Button(modifier = Modifier.fillMaxWidth(), onClick = { onOverlay(selected) }) {
            Text("เปิดหน้าต่างลอย (Overlay)")
        }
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
        if (calibrationSaved != null) OutlinedButton(onClick = onVerifyCrop) { Text("ตรวจการตัด 64 ช่องจากเฟรมถัดไป") }
        cropVerificationMessage?.let { Text(it) }
        calibrationSaved?.let { Text("บันทึกกรอบแล้ว: $it") }
        Text(
            "การจับภาพเป็นแบบที่ผู้ใช้กดยินยอมผ่าน Android เท่านั้น รุ่นนี้ตรวจการรับเฟรมภาพ แต่ยังไม่รู้จำตัวหมากหรือสร้าง FEN อัตโนมัติ"
        )
    }
}
