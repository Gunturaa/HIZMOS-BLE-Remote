# HIZMOS BLE Remote (ESP32-S3 Firmware + Android App)

Custom version of **HIZMOS** (open-source ESP32-S3 multi-tool based on [youssef-hikal/HIZMOS](https://github.com/youssef-hikal/HIZMOS)) extended with **real-time Bluetooth BLE OLED screen streaming & Android remote control**.

## Structure

- `firmware/HIZMOS_OLED_U8G2lib/` — ESP32-S3 Arduino firmware (OLED 1.3" SH1106 I2C) with custom **G-ZERO by Guntura** UI and built-in BLE Remote service (`ble-remote.ino`)
- `firmware/HIZMOS-PCB-C.zip` & `firmware/InteractiveBOM_HIZMOS.html` — Original PCB & interactive BOM files
- `android-app/` — Native Kotlin Android companion app (**G-ZERO**), icon-first handheld controller UI (portrait & landscape)
- `3d-case/` — Parametric Build123d 3D perfboard (70×90 mm) assembly & 3D-printable enclosure (`.STEP` + `.STL`: top case, bottom case, 6 tactile button caps) supporting 2× nRF24 PA+LNA SMA, 2× CC1101 SMA, ESP32-S3, OLED 1.3", MicroSD, IR TX/RX, LiPo battery, TP4056 USB-C charger, and power switch

## Features Added

### ESP32-S3 Firmware (`ble-remote.ino`)
- Broadcasts BLE device **`HIZMOS`** automatically on boot
- Hooks `u8g2.sendBuffer()` and streams only changed 128-byte OLED pages (8 strips for 128x64 monochrome) over BLE Notify
- Hooks all 6 buttons (`UP`, `DOWN`, `LEFT`, `RIGHT`, `SELECT`, `BACK`) so physical buttons and Android virtual buttons work simultaneously

### Android App (`HizmosRemote`)
- Icon-driven hardware controller UI (minimal text)
- Pixel-perfect `128x64` OLED viewport with 4 phosphor color themes (Flipper Orange, Pure White, Matrix Green, Ice Cyan)
- Tactile 5-way D-Pad + Back button with press-and-hold support and haptic feedback
- 4x (`512x256`) PNG screenshot capture directly to `Pictures/HIZMOS/`
- Full screen resync tap & 180-degree screen flip on long-press

## BLE GATT Protocol

- **Service UUID:** `6e400001-b5a3-f393-e0a9-e50e24dcca9e`
- **Control (Write / Write NR):** `6e400002-b5a3-f393-e0a9-e50e24dcca9e`
  - `0x01 <bitmask>` — Set held buttons (`bit 0=UP, 1=DOWN, 2=LEFT, 3=RIGHT, 4=SELECT, 5=BACK`)
  - `0x02 <bitmask>` — Timed tap pulse (180 ms)
  - `0xFE` — Request full 8-page screen resync
- **Screen Stream (Notify / Read):** `6e400003-b5a3-f393-e0a9-e50e24dcca9e`
  - 130 bytes per packet: `[frameSeq, pageIndex (0..7), 128 bytes U8g2 page data]`

## Quick Install (Pre-built Release)

Download ready-to-use files from the **[Releases](https://github.com/Gunturaa/HIZMOS-BLE-Remote/releases)** page:
1. Install **`HizmosRemote-v1.0.apk`** on Android (Android 8.0+).
2. Flash ESP32-S3 (N16R8) using [esptool.spacehuhn.com](https://esptool.spacehuhn.com/):
   - `0x0000` -> `HIZMOS_OLED_U8G2lib.ino.bootloader.bin`
   - `0x8000` -> `HIZMOS_OLED_U8G2lib.ino.partitions.bin`
   - `0x10000` -> `HIZMOS_OLED_U8G2lib.ino.bin`

## Build from Source

### Firmware (Arduino IDE / CLI)
- **Board Package:** `esp32` by Espressif Systems **v2.0.17**
- **Board:** `ESP32S3 Dev Module`
- **Partition Scheme:** `Huge APP (3MB No OTA/1MB SPIFFS)`
- **Flash Size:** `16MB (128Mb)`, **PSRAM:** `OPI PSRAM`, **USB Mode:** `USB-OTG (TinyUSB)`
- **Libraries:** `U8g2`, `RF24`, `Adafruit NeoPixel`, `IRremote@4.4.1`, `ESP32-BLE-Mouse`

### Android App
```bash
cd android-app
gradle assembleDebug
```
Output APK: `android-app/app/build/outputs/apk/debug/app-debug.apk`

## License & Credits

Original HIZMOS project by **Youssef Hikal / Hiktron** under the MIT License (see `LICENSE`).
