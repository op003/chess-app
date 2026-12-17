package com.gambitmaster.overlay

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.util.DisplayMetrics
import android.view.WindowManager

/**
 * User-consented screen capture foundation.
 * Frames are currently sampled locally and immediately closed; no screenshot is uploaded.
 */
class CaptureService : Service() {
    companion object {
        const val ACTION_START = "com.gambitmaster.overlay.CAPTURE_START"
        const val ACTION_STOP = "com.gambitmaster.overlay.CAPTURE_STOP"
        const val EXTRA_RESULT_CODE = "result_code"
        const val EXTRA_RESULT_DATA = "result_data"
        private const val CHANNEL_ID = "screen_capture"
        private const val NOTIFICATION_ID = 42
    }

    private var projection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null
    private var captureThread: HandlerThread? = null
    private var captureHandler: Handler? = null
    @Volatile private var isStopping = false
    @Volatile private var lastProcessedMs = 0L

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopCapture()
            stopSelf()
            return START_NOT_STICKY
        }
        if (intent?.action != ACTION_START) return START_NOT_STICKY

        val resultCode = intent.getIntExtra(EXTRA_RESULT_CODE, 0)
        val resultData = if (Build.VERSION.SDK_INT >= 33) {
            intent.getParcelableExtra(EXTRA_RESULT_DATA, Intent::class.java)
        } else {
            @Suppress("DEPRECATION")
            intent.getParcelableExtra(EXTRA_RESULT_DATA)
        } ?: run {
            stopSelf()
            return START_NOT_STICKY
        }

        createNotificationChannel()
        val notification = buildNotification()
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }

        try {
            val manager = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            projection = manager.getMediaProjection(resultCode, resultData)
            startProjectionCapture()
        } catch (error: Exception) {
            stopCapture()
            stopSelf()
        }
        return START_NOT_STICKY
    }

    private fun startProjectionCapture() {
        val metrics = DisplayMetrics()
        @Suppress("DEPRECATION")
        (getSystemService(WINDOW_SERVICE) as WindowManager).defaultDisplay.getRealMetrics(metrics)
        val width = metrics.widthPixels.coerceAtLeast(1)
        val height = metrics.heightPixels.coerceAtLeast(1)
        val density = metrics.densityDpi

        // v0.2 fix: the pixel-copy pipeline ran on the MAIN thread (null handler) and froze
        // the UI on every frame. Frames now flow through a dedicated background thread.
        val thread = HandlerThread("GMCaptureFrames").apply { start() }
        captureThread = thread
        captureHandler = Handler(thread.looper)

        imageReader = ImageReader.newInstance(width, height, android.graphics.PixelFormat.RGBA_8888, 2)
        imageReader?.setOnImageAvailableListener({ reader ->
            // Consume and close the newest frame to keep the pipeline alive without retaining
            // private screen content. Throttled to ~5 fps unless a preview/crop/recognize pass
            // is explicitly requested.
            val image = reader.acquireLatestImage() ?: return@setOnImageAvailableListener
            try {
                val now = System.currentTimeMillis()
                val requested = CaptureFramePipeline.previewRequested ||
                    CaptureFramePipeline.cropRequested ||
                    CaptureFramePipeline.teachRequested ||
                    CaptureFramePipeline.recognizeRequested
                if (requested || now - lastProcessedMs >= 200) {
                    lastProcessedMs = now
                    CaptureFramePipeline.process(image)
                }
            } catch (_: Exception) {
                // A bad calibration/frame must not terminate screen capture.
            } finally {
                image.close()
            }
        }, captureHandler)

        // Android 14+ requires a callback to be registered before createVirtualDisplay().
        projection?.registerCallback(object : MediaProjection.Callback() {
            override fun onStop() {
                stopCapture()
                stopSelf()
            }
        }, null)

        virtualDisplay = projection?.createVirtualDisplay(
            "GambitMasterScreenCapture",
            width,
            height,
            density,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            imageReader?.surface,
            null,
            null
        )
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Gambit Master screen capture",
                NotificationManager.IMPORTANCE_LOW
            )
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun buildNotification(): Notification {
        val builder = if (Build.VERSION.SDK_INT >= 26) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        return builder
            .setContentTitle("Gambit Master")
            .setContentText("กำลังจับภาพหน้าจอที่คุณอนุญาต — แตะหยุดจากแอปเพื่อยุติ")
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setOngoing(true)
            .build()
    }

    /**
     * Idempotent teardown. Detach the frame listener first, release the VirtualDisplay
     * (the ImageReader surface consumer) next, then close ImageReader, and stop projection last.
     */
    @Synchronized
    private fun stopCapture() {
        if (isStopping) return
        isStopping = true

        val reader = imageReader
        imageReader = null
        try {
            reader?.setOnImageAvailableListener(null, null)
        } catch (_: Exception) {
            // The reader may already have been abandoned by the platform.
        }

        val display = virtualDisplay
        virtualDisplay = null
        try {
            display?.release()
        } catch (_: Exception) {
            // Continue teardown even if the display was already released.
        }

        try {
            reader?.close()
        } catch (_: Exception) {
            // Continue teardown.
        }

        val activeProjection = projection
        projection = null
        try {
            activeProjection?.stop()
        } catch (_: Exception) {
            // Projection may already have been stopped by Android.
        }

        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE)
        else @Suppress("DEPRECATION") stopForeground(true)

        captureHandler = null
        captureThread?.quitSafely()
        captureThread = null
    }

    override fun onDestroy() {
        stopCapture()
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
