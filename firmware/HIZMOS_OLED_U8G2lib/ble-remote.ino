#include <BLE2902.h>

// ===== HIZMOS BLE Remote Screen & Virtual Button Service =====
#define BLE_REMOTE_SERVICE_UUID "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define BLE_REMOTE_CTRL_UUID    "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
#define BLE_REMOTE_SCREEN_UUID  "6e400003-b5a3-f393-e0a9-e50e24dcca9e"

// Button bitmask positions (matches Android app protocol)
#define VBTN_BIT_UP     0
#define VBTN_BIT_DOWN   1
#define VBTN_BIT_LEFT   2
#define VBTN_BIT_RIGHT  3
#define VBTN_BIT_SELECT 4
#define VBTN_BIT_BACK   5

static BLEServer* bleRemoteServer = nullptr;
static BLECharacteristic* bleRemoteScreenChar = nullptr;
static BLECharacteristic* bleRemoteCtrlChar = nullptr;

static volatile bool bleRemoteConnected = false;
static volatile bool bleRemoteForceSync = false;
static volatile bool bleRemoteNeedRestartAdv = false;
static volatile uint8_t bleHeldMask = 0;
static volatile unsigned long bleTapExpireMs[6] = {0, 0, 0, 0, 0, 0};

static uint8_t bleCurrentFrame[1024] = {0};
static uint8_t blePrevFrame[1024] = {0};
static uint8_t bleFrameSeq = 0;
static unsigned long bleLastFrameSentMs = 0;
static unsigned long bleLastDisconnectMs = 0;
static unsigned long bleLastPollMs = 0;
static bool bleHasFrame = false;

class HizmosRemoteServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer* pServer) override {
    bleRemoteConnected = true;
    bleRemoteForceSync = true;
    bleRemoteNeedRestartAdv = false;
  }

  void onDisconnect(BLEServer* pServer) override {
    bleRemoteConnected = false;
    bleHeldMask = 0;
    for (int i = 0; i < 6; i++) bleTapExpireMs[i] = 0;
    bleLastDisconnectMs = millis();
    bleRemoteNeedRestartAdv = true;
  }
};

class HizmosRemoteCtrlCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* pCharacteristic) override {
    std::string value = pCharacteristic->getValue();
    if (value.empty()) return;

    uint8_t cmd = static_cast<uint8_t>(value[0]);
    if (cmd == 0x01 && value.length() >= 2) {
      bleHeldMask = static_cast<uint8_t>(value[1]) & 0x3F;
    } else if (cmd == 0x02 && value.length() >= 2) {
      uint8_t mask = static_cast<uint8_t>(value[1]) & 0x3F;
      unsigned long until = millis() + 180;
      for (int i = 0; i < 6; i++) {
        if (mask & (1 << i)) {
          bleTapExpireMs[i] = until;
        }
      }
    } else if (cmd == 0xFE) {
      bleRemoteForceSync = true;
    }
  }
};

static void bleRemotePushFrame(const uint8_t* buf, bool forceAll) {
  if (!bleRemoteConnected || bleRemoteScreenChar == nullptr) return;

  uint8_t pkt[130];
  bleFrameSeq++;
  pkt[0] = bleFrameSeq;

  int sentCount = 0;
  for (uint8_t page = 0; page < 8; page++) {
    const uint8_t* src = buf + (page * 128);
    uint8_t* prev = blePrevFrame + (page * 128);
    if (!forceAll && memcmp(src, prev, 128) == 0) {
      continue;
    }
    pkt[1] = page;
    memcpy(pkt + 2, src, 128);
    bleRemoteScreenChar->setValue(pkt, sizeof(pkt));
    bleRemoteScreenChar->notify();
    memcpy(prev, src, 128);
    sentCount++;
    if (sentCount < 8) {
      delay(2);
    }
  }
  if (sentCount > 0) {
    bleLastFrameSentMs = millis();
  }
}

void bleRemoteBegin() {
  if (!BLEDevice::getInitialized()) {
    BLEDevice::init("G-ZERO");
  }
  BLEDevice::setMTU(247);

  bleRemoteServer = BLEDevice::createServer();
  bleRemoteServer->setCallbacks(new HizmosRemoteServerCallbacks());

  BLEService* pService = bleRemoteServer->createService(BLE_REMOTE_SERVICE_UUID);

  bleRemoteScreenChar = pService->createCharacteristic(
    BLE_REMOTE_SCREEN_UUID,
    BLECharacteristic::PROPERTY_NOTIFY | BLECharacteristic::PROPERTY_READ
  );
  bleRemoteScreenChar->addDescriptor(new BLE2902());

  bleRemoteCtrlChar = pService->createCharacteristic(
    BLE_REMOTE_CTRL_UUID,
    BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR
  );
  bleRemoteCtrlChar->setCallbacks(new HizmosRemoteCtrlCallbacks());

  pService->start();

  BLEAdvertising* pAdv = BLEDevice::getAdvertising();
  pAdv->addServiceUUID(BLE_REMOTE_SERVICE_UUID);
  pAdv->setScanResponse(true);
  pAdv->setMinPreferred(0x06);
  pAdv->setMaxPreferred(0x12);
  BLEDevice::startAdvertising();
}

void bleRemotePoll() {
  unsigned long now = millis();
  if (now - bleLastPollMs < 15) return;
  bleLastPollMs = now;

  if (bleRemoteNeedRestartAdv && !bleRemoteConnected && (now - bleLastDisconnectMs > 300)) {
    bleRemoteNeedRestartAdv = false;
    BLEDevice::startAdvertising();
  }

  if (bleRemoteForceSync && bleRemoteConnected && bleHasFrame) {
    bleRemoteForceSync = false;
    bleRemotePushFrame(bleCurrentFrame, true);
  }
}

void bleRemoteOnFrame(const uint8_t* buf, size_t len) {
  if (buf == nullptr || len < 1024) return;
  memcpy(bleCurrentFrame, buf, 1024);
  bleHasFrame = true;

  if (!bleRemoteConnected) {
    bleRemotePoll();
    return;
  }

  unsigned long now = millis();
  if (bleRemoteForceSync) {
    bleRemoteForceSync = false;
    bleRemotePushFrame(bleCurrentFrame, true);
    return;
  }

  if (now - bleLastFrameSentMs >= 50) {
    bleRemotePushFrame(bleCurrentFrame, false);
  }
}

static int pinToVbtnBit(uint8_t pin) {
  switch (pin) {
    case BTN_UP:     return VBTN_BIT_UP;
    case BTN_DOWN:   return VBTN_BIT_DOWN;
    case BTN_LEFT:   return VBTN_BIT_LEFT;
    case BTN_RIGHT:  return VBTN_BIT_RIGHT;
    case BTN_SELECT: return VBTN_BIT_SELECT;
    case BTN_BACK:   return VBTN_BIT_BACK;
    default:         return -1;
  }
}

bool bleRemoteIsConnected() {
  return bleRemoteConnected;
}

int hizmosDigitalRead(uint8_t pin) {
  bleRemotePoll();
  int bit = pinToVbtnBit(pin);
  if (bit >= 0) {
    if ((bleHeldMask & (1 << bit)) != 0) {
      return LOW;
    }
    unsigned long exp = bleTapExpireMs[bit];
    if (exp != 0 && (long)(millis() - exp) < 0) {
      return LOW;
    }
  }
  return _realDigitalRead(pin);
}
