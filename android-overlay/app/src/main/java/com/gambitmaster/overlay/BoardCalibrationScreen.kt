package com.gambitmaster.overlay

import android.graphics.Bitmap
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect as ComposeRect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp

/** Calibration preview. Drag diagonally across the board; coordinates are normalized to the preview image. */
@Composable
fun BoardCalibrationScreen(
    preview: Bitmap,
    onRequestNewFrame: () -> Unit,
    onSave: (BoardRegion) -> Unit,
    modifier: Modifier = Modifier
) {
    var start by remember(preview) { mutableStateOf<Offset?>(null) }
    var end by remember(preview) { mutableStateOf<Offset?>(null) }
    var flipped by remember { mutableStateOf(false) }
    var imageSize by remember(preview) { mutableStateOf(androidx.compose.ui.unit.IntSize.Zero) }
    val region = remember(start, end, flipped, imageSize) {
        if (start == null || end == null || imageSize.width <= 0 || imageSize.height <= 0) null
        else BoardRegion(
            (minOf(start!!.x, end!!.x) / imageSize.width).coerceIn(0f, 1f),
            (minOf(start!!.y, end!!.y) / imageSize.height).coerceIn(0f, 1f),
            (maxOf(start!!.x, end!!.x) / imageSize.width).coerceIn(0f, 1f),
            (maxOf(start!!.y, end!!.y) / imageSize.height).coerceIn(0f, 1f),
            flipped
        )
    }
    Column(modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Calibration — ลากจากมุมหนึ่งไปอีกมุมให้ครอบกระดาน")
        BoxWithConstraints(Modifier.fillMaxWidth().weight(1f)) {
            val boxWidth = constraints.maxWidth.toFloat()
            val boxHeight = constraints.maxHeight.toFloat()
            val scale = minOf(boxWidth / preview.width, boxHeight / preview.height)
            val shownW = preview.width * scale
            val shownH = preview.height * scale
            val offsetX = (boxWidth - shownW) / 2f
            val offsetY = (boxHeight - shownH) / 2f
            LaunchedEffect(preview) {
                imageSize = androidx.compose.ui.unit.IntSize(preview.width, preview.height)
            }
            Image(
                bitmap = preview.asImageBitmap(),
                contentDescription = "Captured screen preview",
                contentScale = ContentScale.Fit,
                modifier = Modifier.fillMaxSize()
            )
            Canvas(Modifier.fillMaxSize().pointerInput(preview) {
                detectDragGestures(
                    onDragStart = { point ->
                        start = Offset(((point.x - offsetX) / scale).coerceIn(0f, preview.width.toFloat()),
                            ((point.y - offsetY) / scale).coerceIn(0f, preview.height.toFloat()))
                        end = start
                    },
                    onDrag = { change, _ ->
                        val point = change.position
                        end = Offset(((point.x - offsetX) / scale).coerceIn(0f, preview.width.toFloat()),
                            ((point.y - offsetY) / scale).coerceIn(0f, preview.height.toFloat()))
                    }
                )
            }) {
                if (start != null && end != null) {
                    val l = minOf(start!!.x, end!!.x) * scale + offsetX
                    val t = minOf(start!!.y, end!!.y) * scale + offsetY
                    val r = maxOf(start!!.x, end!!.x) * scale + offsetX
                    val b = maxOf(start!!.y, end!!.y) * scale + offsetY
                    val board = ComposeRect(l, t, r, b)
                    drawRect(Color.Yellow, topLeft = board.topLeft, size = board.size, style = androidx.compose.ui.graphics.drawscope.Stroke(3.dp.toPx()))
                    for (i in 1..7) {
                        val x = l + board.width * i / 8f
                        val y = t + board.height * i / 8f
                        drawLine(Color.Yellow, Offset(x, t), Offset(x, b), 1.dp.toPx())
                        drawLine(Color.Yellow, Offset(l, y), Offset(r, y), 1.dp.toPx())
                    }
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { flipped = false }) { Text("White bottom") }
            OutlinedButton(onClick = { flipped = true }) { Text("Black bottom") }
            OutlinedButton(onClick = onRequestNewFrame) { Text("จับภาพใหม่") }
        }
        val validation = region?.validate()
            ?: if (region == null) "ลากกรอบกระดานก่อน"
            else if (kotlin.math.abs((region.right - region.left) * preview.width -
                    (region.bottom - region.top) * preview.height) >
                maxOf((region.right - region.left) * preview.width,
                    (region.bottom - region.top) * preview.height) * 0.04f)
                "กรอบที่เลือกไม่เป็นสี่เหลี่ยมจัตุรัสเมื่อเทียบกับขนาดเฟรม"
            else null
        if (validation != null) Text(validation, color = MaterialTheme.colorScheme.error)
        Button(
            onClick = { region?.let(onSave) },
            enabled = region != null && validation == null,
            modifier = Modifier.fillMaxWidth()
        ) { Text("บันทึก BoardRegion") }
    }
}
