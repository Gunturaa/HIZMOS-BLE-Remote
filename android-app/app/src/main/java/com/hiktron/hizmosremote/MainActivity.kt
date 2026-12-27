package com.hiktron.hizmosremote

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.content.ContentValues
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.Bitmap
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.view.HapticFeedbackConstants
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.ImageButton
import android.widget.ImageView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import java.io.File
import java.io.FileOutputStream

class MainActivity : Activity(), HizmosBleManager.Listener {

    companion object {
        private const val REQ_BLE_PERMS = 101
        private const val REQ_ENABLE_BT = 102
        private const val MIN_TAP_HOLD_MS = 175L
    }

    private lateinit var ble: HizmosBleManager
    private lateinit var oledView: OledScreenView
    private lateinit var btnConnect: View
    private lateinit var icBluetooth: ImageView
    private lateinit var statusDot: View
    private lateinit var btnTheme: ImageButton
    private lateinit var btnScreenshot: ImageButton
    private lateinit var btnSync: ImageButton

    private val mainHandler = Handler(Looper.getMainLooper())
    private var currentMask = 0
    private val pressTimestamps = LongArray(6)
    private val releaseRunnables = arrayOfNulls<Runnable>(6)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setContentView(R.layout.activity_main)

        ble = HizmosBleManager(this, this)
        bindViews()
    }

    override fun onConfigurationChanged(newConfig: android.content.res.Configuration) {
        super.onConfigurationChanged(newConfig)
        val wasConnected = ble.state
        setContentView(R.layout.activity_main)
        bindViews()
        onStateChanged(wasConnected)
        if (wasConnected == HizmosBleManager.State.CONNECTED) {
            ble.requestFullSync()
        }
    }

    private fun bindViews() {
        oledView = findViewById(R.id.oledView)
        btnConnect = findViewById(R.id.btnConnect)
        icBluetooth = findViewById(R.id.icBluetooth)
        statusDot = findViewById(R.id.statusDot)
        btnTheme = findViewById(R.id.btnTheme)
        btnScreenshot = findViewById(R.id.btnScreenshot)
        btnSync = findViewById(R.id.btnSync)

        btnConnect.setOnClickListener {
            it.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
            if (ble.state == HizmosBleManager.State.DISCONNECTED) {
                connectWithChecks()
            } else {
                ble.disconnect()
            }
        }

        btnTheme.setOnClickListener {
            it.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
            val theme = oledView.cycleTheme()
            btnTheme.imageTintList = ColorStateList.valueOf(theme.accentTint)
        }

        btnScreenshot.setOnClickListener {
            it.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
            saveOledScreenshot()
        }

        btnSync.setOnClickListener {
            it.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
            btnSync.animate().rotationBy(360f).setDuration(320).start()
            ble.requestFullSync()
        }

        // Long-press sync icon to flip OLED 180 degrees
        btnSync.setOnLongClickListener {
            it.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
            oledView.flip180 = !oledView.flip180
            true
        }

        bindHardwareButton(findViewById(R.id.btnUp), 0, HizmosBleManager.BTN_UP)
        bindHardwareButton(findViewById(R.id.btnDown), 1, HizmosBleManager.BTN_DOWN)
        bindHardwareButton(findViewById(R.id.btnLeft), 2, HizmosBleManager.BTN_LEFT)
        bindHardwareButton(findViewById(R.id.btnRight), 3, HizmosBleManager.BTN_RIGHT)
        bindHardwareButton(findViewById(R.id.btnSelect), 4, HizmosBleManager.BTN_SELECT)
        bindHardwareButton(findViewById(R.id.btnBack), 5, HizmosBleManager.BTN_BACK)

        onStateChanged(ble.state)
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun bindHardwareButton(view: View, index: Int, bit: Int) {
        view.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    v.isPressed = true
                    v.animate().scaleX(0.92f).scaleY(0.92f).setDuration(55).start()
                    v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
                    pressVirtualButton(index, bit)
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    v.isPressed = false
                    v.animate().scaleX(1f).scaleY(1f).setDuration(75).start()
                    releaseVirtualButton(index, bit)
                    true
                }
                else -> false
            }
        }
    }

    private fun pressVirtualButton(index: Int, bit: Int) {
        releaseRunnables[index]?.let { mainHandler.removeCallbacks(it) }
        releaseRunnables[index] = null
        pressTimestamps[index] = System.currentTimeMillis()
        if ((currentMask and bit) == 0) {
            currentMask = currentMask or bit
            ble.sendButtonMask(currentMask)
        }
    }

    private fun releaseVirtualButton(index: Int, bit: Int) {
        val elapsed = System.currentTimeMillis() - pressTimestamps[index]
        val remaining = (MIN_TAP_HOLD_MS - elapsed).coerceAtLeast(0L)
        val task = Runnable {
            currentMask = currentMask and bit.inv()
            ble.sendButtonMask(currentMask)
            releaseRunnables[index] = null
        }
        releaseRunnables[index] = task
        if (remaining > 0L) {
            mainHandler.postDelayed(task, remaining)
        } else {
            task.run()
        }
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        val mapped = mapKeyCode(keyCode) ?: return super.onKeyDown(keyCode, event)
        if (event?.repeatCount == 0) pressVirtualButton(mapped.first, mapped.second)
        return true
    }

    override fun onKeyUp(keyCode: Int, event: KeyEvent?): Boolean {
        val mapped = mapKeyCode(keyCode) ?: return super.onKeyUp(keyCode, event)
        releaseVirtualButton(mapped.first, mapped.second)
        return true
    }

    private fun mapKeyCode(keyCode: Int): Pair<Int, Int>? = when (keyCode) {
        KeyEvent.KEYCODE_DPAD_UP -> 0 to HizmosBleManager.BTN_UP
        KeyEvent.KEYCODE_DPAD_DOWN -> 1 to HizmosBleManager.BTN_DOWN
        KeyEvent.KEYCODE_DPAD_LEFT -> 2 to HizmosBleManager.BTN_LEFT
        KeyEvent.KEYCODE_DPAD_RIGHT -> 3 to HizmosBleManager.BTN_RIGHT
        KeyEvent.KEYCODE_DPAD_CENTER, KeyEvent.KEYCODE_ENTER -> 4 to HizmosBleManager.BTN_SELECT
        KeyEvent.KEYCODE_ESCAPE -> 5 to HizmosBleManager.BTN_BACK
        else -> null
    }

    private fun requiredBlePermissions(): Array<String> {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            arrayOf(
                Manifest.permission.BLUETOOTH_SCAN,
                Manifest.permission.BLUETOOTH_CONNECT
            )
        } else {
            arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
        }
    }

    private fun hasBlePermissions(): Boolean {
        return requiredBlePermissions().all {
            ContextCompat.checkSelfPermission(this, it) == PackageManager.PERMISSION_GRANTED
        }
    }

    @SuppressLint("MissingPermission")
    private fun connectWithChecks() {
        if (!hasBlePermissions()) {
            ActivityCompat.requestPermissions(this, requiredBlePermissions(), REQ_BLE_PERMS)
            return
        }
        if (!ble.isBluetoothEnabled()) {
            startActivityForResult(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE), REQ_ENABLE_BT)
            return
        }
        ble.startScanAndConnect()
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_BLE_PERMS && grantResults.isNotEmpty() &&
            grantResults.all { it == PackageManager.PERMISSION_GRANTED }
        ) {
            connectWithChecks()
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQ_ENABLE_BT && resultCode == RESULT_OK) {
            ble.startScanAndConnect()
        }
    }

    override fun onStateChanged(state: HizmosBleManager.State) {
        val dotColor: Int
        val iconColor: Int
        when (state) {
            HizmosBleManager.State.DISCONNECTED -> {
                dotColor = Color.parseColor("#5A6475")
                iconColor = Color.parseColor("#B8C2D1")
                oledView.isScanning = false
                oledView.clearScreen()
                currentMask = 0
            }
            HizmosBleManager.State.SCANNING, HizmosBleManager.State.CONNECTING -> {
                dotColor = Color.parseColor("#F59E0B")
                iconColor = Color.parseColor("#F59E0B")
                oledView.isScanning = true
            }
            HizmosBleManager.State.CONNECTED -> {
                dotColor = Color.parseColor("#22C55E")
                iconColor = Color.parseColor("#22C55E")
                oledView.isScanning = false
            }
        }
        statusDot.backgroundTintList = ColorStateList.valueOf(dotColor)
        icBluetooth.imageTintList = ColorStateList.valueOf(iconColor)
    }

    override fun onScreenPage(page: Int, data: ByteArray, offset: Int) {
        oledView.updatePage(page, data, offset)
    }

    private fun saveOledScreenshot() {
        val bmp = oledView.captureUpscaledBitmap(4)
        oledView.triggerShutterFlash()
        val filename = "HIZMOS_${System.currentTimeMillis()}.png"

        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, filename)
                    put(MediaStore.Images.Media.MIME_TYPE, "image/png")
                    put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/HIZMOS")
                }
                val uri = contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                if (uri != null) {
                    contentResolver.openOutputStream(uri)?.use { out ->
                        bmp.compress(Bitmap.CompressFormat.PNG, 100, out)
                    }
                }
            } else {
                val dir = File(getExternalFilesDir(Environment.DIRECTORY_PICTURES), "HIZMOS")
                dir.mkdirs()
                FileOutputStream(File(dir, filename)).use { out ->
                    bmp.compress(Bitmap.CompressFormat.PNG, 100, out)
                }
            }
        } catch (_: Exception) {
        } finally {
            bmp.recycle()
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        ble.disconnect()
    }
}
