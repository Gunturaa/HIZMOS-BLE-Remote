void checksysdevices() {
  static const unsigned char image_micro_sd_bits[] U8X8_PROGMEM = {
    0xfc,0x03,0x06,0x04,0x02,0x04,0x02,0x04,0xe2,0x0c,0x12,0x09,
    0xf2,0x11,0x02,0x10,0x92,0x08,0x52,0x09,0x22,0x11,0x02,0x10,
    0xe2,0x11,0x1a,0x16,0xec,0x0d,0x00,0x00
  };
  static const unsigned char image_satellite_dish_bits[] U8X8_PROGMEM = {
    0x00,0x00,0x00,0x1e,0x0c,0x20,0x34,0x4c,0xc6,0x50,0x15,0x57,
    0x49,0x45,0x09,0x07,0x91,0x08,0x51,0x12,0x22,0x10,0xc2,0x24,
    0x04,0x23,0x0c,0x3c,0x30,0x08,0xc0,0x07
  };

  bool radio1_ok = radio1.begin(&RADIO_SPI);
  bool radio2_ok = radio2.begin(&RADIO_SPI);
  bool sd_ok     = SD.begin(SD_CS, SD_SPI);
  if (sd_ok) {
    setColor(0, 255, 0);
  }
  sdOK = sd_ok;

  u8g2.clearBuffer();
  u8g2.setFontMode(1);
  u8g2.setBitmapMode(1);

  // Header bar
  u8g2.drawBox(0, 0, 128, 10);
  u8g2.setDrawColor(0);
  u8g2.setFont(u8g2_font_5x7_tr);
  u8g2.drawStr(4, 8, "G-ZERO // HW CHECK");
  u8g2.setDrawColor(1);

  // 3 clean hardware status cards
  const int cardX[3] = {2, 45, 88};
  const char* labels[3] = {"SD", "RF1", "RF2"};
  const bool states[3] = {sd_ok, radio1_ok, radio2_ok};

  for (int i = 0; i < 3; i++) {
    int x = cardX[i];
    u8g2.drawRFrame(x, 13, 38, 49, 4);
    u8g2.setFont(u8g2_font_5x7_tr);
    u8g2.drawStr(x + (i == 0 ? 14 : 11), 22, labels[i]);

    if (i == 0) {
      u8g2.drawXBMP(x + 12, 25, 14, 16, image_micro_sd_bits);
    } else {
      u8g2.drawXBMP(x + 11, 25, 15, 16, image_satellite_dish_bits);
    }

    if (states[i]) {
      u8g2.drawRBox(x + 6, 46, 26, 11, 2);
      u8g2.setDrawColor(0);
      u8g2.drawStr(x + 14, 54, "OK");
      u8g2.setDrawColor(1);
    } else {
      u8g2.drawStr(x + 14, 54, "--");
    }
  }

  u8g2.sendBuffer();
}
