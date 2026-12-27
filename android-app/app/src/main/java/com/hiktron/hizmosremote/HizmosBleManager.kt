package com.hiktron.hizmosremote

import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCallback
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothProfile
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanFilter
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.ParcelUuid
import java.util.UUID

class HizmosBleManager(
    private val context: Context,
    private val listener: Listener
) {
    enum class State { DISCONNECTED, SCANNING, CONNECTING, CONNECTED }

    interface Listener {
        fun onStateChanged(state: State)
        fun onScreenPage(page: Int, data: ByteArray, offset: Int)
    }

    companion object {
        val SERVICE_UUID: UUID = UUID.fromString("6e400001-b5a3-f393-e0a9-e50e24dcca9e")
        val CTRL_UUID: UUID = UUID.fromString("6e400002-b5a3-f393-e0a9-e50e24dcca9e")
        val SCREEN_UUID: UUID = UUID.fromString("6e400003-b5a3-f393-e0a9-e50e24dcca9e")
        val CCCD_UUID: UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")

        const val BTN_UP = 1 shl 0
        const val BTN_DOWN = 1 shl 1
        const val BTN_LEFT = 1 shl 2
        const val BTN_RIGHT = 1 shl 3
        const val BTN_SELECT = 1 shl 4
        const val BTN_BACK = 1 shl 5
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    private val btManager = context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
    private val btAdapter: BluetoothAdapter? get() = btManager.adapter

    private var gatt: BluetoothGatt? = null
    private var ctrlChar: BluetoothGattCharacteristic? = null
    private var screenChar: BluetoothGattCharacteristic? = null
    private var isScanning = false

    @Volatile
    var state: State = State.DISCONNECTED
        private set

    private val stopScanRunnable = Runnable {
        if (isScanning) {
            stopScan()
            if (state == State.SCANNING) {
                updateState(State.DISCONNECTED)
            }
        }
    }

    private val scanCallback = object : ScanCallback() {
        @SuppressLint("MissingPermission")
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            val device = result.device ?: return
            val name = device.name ?: result.scanRecord?.deviceName ?: ""
            val hasService = result.scanRecord?.serviceUuids?.any { it.uuid == SERVICE_UUID } == true
            if (hasService || name.equals("G-ZERO", ignoreCase = true) || name.equals("HIZMOS", ignoreCase = true)) {
                stopScan()
                connectToDevice(device)
            }
        }

        override fun onScanFailed(errorCode: Int) {
            isScanning = false
            updateState(State.DISCONNECTED)
        }
    }

    private val gattCallback = object : BluetoothGattCallback() {
        @SuppressLint("MissingPermission")
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
            if (status == BluetoothGatt.GATT_SUCCESS && newState == BluetoothProfile.STATE_CONNECTED) {
                if (!g.requestMtu(247)) {
                    g.discoverServices()
                }
            } else {
                cleanupGatt()
                updateState(State.DISCONNECTED)
            }
        }

        @SuppressLint("MissingPermission")
        override fun onMtuChanged(g: BluetoothGatt, mtu: Int, status: Int) {
            g.discoverServices()
        }

        @SuppressLint("MissingPermission")
        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
            if (status != BluetoothGatt.GATT_SUCCESS) {
                disconnect()
                return
            }
            val service = g.getService(SERVICE_UUID)
            if (service == null) {
                disconnect()
                return
            }
            ctrlChar = service.getCharacteristic(CTRL_UUID)
            screenChar = service.getCharacteristic(SCREEN_UUID)
            val sChar = screenChar
            if (ctrlChar == null || sChar == null) {
                disconnect()
                return
            }

            g.setCharacteristicNotification(sChar, true)
            val cccd = sChar.getDescriptor(CCCD_UUID)
            if (cccd != null) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    g.writeDescriptor(cccd, BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE)
                } else {
                    @Suppress("DEPRECATION")
                    cccd.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                    @Suppress("DEPRECATION")
                    g.writeDescriptor(cccd)
                }
            } else {
                updateState(State.CONNECTED)
                requestFullSync()
            }
        }

        override fun onDescriptorWrite(g: BluetoothGatt, descriptor: BluetoothGattDescriptor, status: Int) {
            if (descriptor.uuid == CCCD_UUID) {
                updateState(State.CONNECTED)
                mainHandler.postDelayed({ requestFullSync() }, 120)
            }
        }

        override fun onCharacteristicChanged(
            g: BluetoothGatt,
            characteristic: BluetoothGattCharacteristic,
            value: ByteArray
        ) {
            if (characteristic.uuid == SCREEN_UUID) {
                handleScreenPacket(value)
            }
        }

        @Deprecated("Deprecated in API 33")
        @Suppress("DEPRECATION")
        override fun onCharacteristicChanged(
            g: BluetoothGatt,
            characteristic: BluetoothGattCharacteristic
        ) {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU && characteristic.uuid == SCREEN_UUID) {
                val value = characteristic.value ?: return
                handleScreenPacket(value)
            }
        }
    }

    private fun handleScreenPacket(packet: ByteArray) {
        if (packet.size >= 130) {
            val page = packet[1].toInt() and 0xFF
            if (page in 0..7) {
                listener.onScreenPage(page, packet, 2)
            }
        }
    }

    fun isBluetoothEnabled(): Boolean = btAdapter?.isEnabled == true

    @SuppressLint("MissingPermission")
    fun startScanAndConnect() {
        val scanner = btAdapter?.bluetoothLeScanner
        if (scanner == null || !isBluetoothEnabled()) {
            updateState(State.DISCONNECTED)
            return
        }
        disconnect()
        updateState(State.SCANNING)
        isScanning = true

        val filters = listOf(
            ScanFilter.Builder().setServiceUuid(ParcelUuid(SERVICE_UUID)).build(),
            ScanFilter.Builder().setDeviceName("G-ZERO").build(),
            ScanFilter.Builder().setDeviceName("HIZMOS").build()
        )
        val settings = ScanSettings.Builder()
            .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)
            .build()

        try {
            scanner.startScan(filters, settings, scanCallback)
            mainHandler.removeCallbacks(stopScanRunnable)
            mainHandler.postDelayed(stopScanRunnable, 12_000)
        } catch (_: Exception) {
            isScanning = false
            updateState(State.DISCONNECTED)
        }
    }

    @SuppressLint("MissingPermission")
    private fun stopScan() {
        mainHandler.removeCallbacks(stopScanRunnable)
        if (!isScanning) return
        isScanning = false
        try {
            btAdapter?.bluetoothLeScanner?.stopScan(scanCallback)
        } catch (_: Exception) {
        }
    }

    @SuppressLint("MissingPermission")
    private fun connectToDevice(device: BluetoothDevice) {
        updateState(State.CONNECTING)
        gatt = device.connectGatt(context, false, gattCallback, BluetoothDevice.TRANSPORT_LE)
    }

    @SuppressLint("MissingPermission")
    fun disconnect() {
        stopScan()
        cleanupGatt()
        updateState(State.DISCONNECTED)
    }

    @SuppressLint("MissingPermission")
    private fun cleanupGatt() {
        val g = gatt
        gatt = null
        ctrlChar = null
        screenChar = null
        try {
            g?.disconnect()
            g?.close()
        } catch (_: Exception) {
        }
    }

    fun sendButtonMask(mask: Int) {
        writeControl(byteArrayOf(0x01, (mask and 0x3F).toByte()))
    }

    fun requestFullSync() {
        writeControl(byteArrayOf(0xFE.toByte()))
    }

    @SuppressLint("MissingPermission")
    private fun writeControl(payload: ByteArray) {
        val g = gatt ?: return
        val ch = ctrlChar ?: return
        if (state != State.CONNECTED) return

        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                g.writeCharacteristic(ch, payload, BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE)
            } else {
                @Suppress("DEPRECATION")
                ch.writeType = BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE
                @Suppress("DEPRECATION")
                ch.value = payload
                @Suppress("DEPRECATION")
                g.writeCharacteristic(ch)
            }
        } catch (_: Exception) {
        }
    }

    private fun updateState(newState: State) {
        state = newState
        mainHandler.post { listener.onStateChanged(newState) }
    }
}
