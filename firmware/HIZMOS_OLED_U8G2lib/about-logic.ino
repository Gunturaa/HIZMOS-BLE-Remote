// G-ZERO About Screen
const char* lines[] = {
  "G-ZERO OS v1.0",
  "by Guntura",
  "ESP32-S3 + BLE",
  "Android Remote",
  "github/Gunturaa",
  "Base: HIZMOS MIT",
};

const int totalLines = sizeof(lines) / sizeof(lines[0]);
const int visibleLines = 3;
int topLine = 0;

void drawScrollBar() {
  int barHeight = 50;
  int handleHeight = barHeight * visibleLines / totalLines;
  if (handleHeight < 6) handleHeight = 6;

  int handleY = 12 + (barHeight - handleHeight) * topLine / (totalLines - visibleLines);

  u8g2.drawVLine(125, 12, barHeight);
  u8g2.drawBox(124, handleY, 3, handleHeight);
}

void about() {
  if (digitalRead(BTN_DOWN) == LOW) {
    if (topLine < totalLines - visibleLines) topLine++;
    delay(200);
  }

  if (digitalRead(BTN_UP) == LOW) {
    if (topLine > 0) topLine--;
    delay(200);
  }

  u8g2.clearBuffer();

  // Header bar
  u8g2.drawBox(0, 0, 128, 10);
  u8g2.setDrawColor(0);
  u8g2.setFont(u8g2_font_5x7_tr);
  u8g2.drawStr(4, 8, "G-ZERO // ABOUT");
  u8g2.setDrawColor(1);

  u8g2.drawRFrame(0, 12, 121, 50, 4);
  u8g2.setFont(u8g2_font_6x12_tf);

  for (int i = 0; i < visibleLines; i++) {
    int index = topLine + i;
    if (index < totalLines) {
      u8g2.setCursor(8, 26 + i * 15);
      u8g2.print(lines[index]);
    }
  }

  drawScrollBar();
  u8g2.sendBuffer();
}
