// Serial image receiver for the Waveshare ESP32-S3-ePaper-1.54G
// (200x200, black/white/yellow/red).
//
// Protocol (USB CDC serial, any baud):
//   host -> "EPD4" + 10000 bytes framebuffer
//   dev  -> "OK\n" once all bytes arrived, "DONE\n" after the refresh (~20 s)
//   dev  -> "ERR timeout (got/10000 bytes)\n" if the payload stalls for >2 s
//   dev  -> "READY\n" at boot
//
// Framebuffer: 200 rows top to bottom, 50 bytes per row, 4 px per byte,
// leftmost pixel in the top two bits. Pixel values: 0 black, 1 white,
// 2 yellow, 3 red.
//
// The panel is put to deep sleep after each refresh; e-paper keeps the image
// without power. The init sequence is Waveshare's (examples/08_E_paper_test/EPD_1in54g.cpp).

#include <Arduino.h>
#include <SPI.h>

constexpr int PIN_EPD_PWR  = 6;   // e-paper power rail, active LOW
constexpr int PIN_EPD_BUSY = 8;   // LOW while the controller is busy
constexpr int PIN_EPD_RST  = 9;
constexpr int PIN_EPD_DC   = 10;
constexpr int PIN_EPD_CS   = 11;
constexpr int PIN_EPD_SCK  = 12;
constexpr int PIN_EPD_MOSI = 13;

constexpr int W = 200, H = 200;
constexpr size_t FB_BYTES = W / 4 * H;   // 10000

static const char MAGIC[] = "EPD4";
static uint8_t fb[FB_BYTES];

static const SPISettings spiSettings(4000000, MSBFIRST, SPI_MODE0);

// ---- Panel driver ----

static void epdCommand(uint8_t c) {
  SPI.beginTransaction(spiSettings);
  digitalWrite(PIN_EPD_DC, LOW);
  digitalWrite(PIN_EPD_CS, LOW);
  SPI.transfer(c);
  digitalWrite(PIN_EPD_CS, HIGH);
  SPI.endTransaction();
}

static void epdData(const uint8_t *d, size_t n) {
  SPI.beginTransaction(spiSettings);
  digitalWrite(PIN_EPD_DC, HIGH);
  digitalWrite(PIN_EPD_CS, LOW);
  for (size_t i = 0; i < n; i++) SPI.transfer(d[i]);
  digitalWrite(PIN_EPD_CS, HIGH);
  SPI.endTransaction();
}

static void epdCmd(uint8_t c, std::initializer_list<uint8_t> data = {}) {
  epdCommand(c);
  if (data.size()) epdData(data.begin(), data.size());
}

static void epdWaitIdle() {
  delay(10);
  uint32_t t0 = millis();
  while (digitalRead(PIN_EPD_BUSY) == LOW) {
    if (millis() - t0 > 60000) { Serial.println("WARN busy timeout"); return; }
    delay(5);
  }
}

static void epdInit() {
  digitalWrite(PIN_EPD_RST, HIGH); delay(20);
  digitalWrite(PIN_EPD_RST, LOW);  delay(2);
  digitalWrite(PIN_EPD_RST, HIGH); delay(20);
  epdWaitIdle();

  epdCmd(0x4D, {0x78});
  epdCmd(0x00, {0x0F, 0x29});                                // PSR
  epdCmd(0x06, {0x0D, 0x12, 0x30, 0x20, 0x19, 0x2A, 0x22});  // booster
  epdCmd(0x50, {0x37});                                      // CDI
  epdCmd(0x61, {W >> 8, W & 0xFF, H >> 8, H & 0xFF});        // resolution
  epdCmd(0xE9, {0x01});
  epdCmd(0x30, {0x08});
  epdCmd(0x04);                                              // power on
  epdWaitIdle();
}

static void epdShow(const uint8_t *buf) {
  epdInit();
  epdCommand(0x10);
  epdData(buf, FB_BYTES);
  epdCmd(0x12, {0x00});   // refresh
  epdWaitIdle();
  epdCmd(0x02, {0x00});   // power off
  epdWaitIdle();
  epdCmd(0x07, {0xA5});   // deep sleep (needs a reset to wake)
}

// ---- Serial receive ----

// Reads exactly n bytes; returns the count read (< n if no byte arrived for 2 s).
static size_t readExact(uint8_t *dst, size_t n) {
  size_t got = 0;
  uint32_t last = millis();
  while (got < n) {
    int avail = Serial.available();
    if (avail > 0) {
      got += Serial.readBytes(dst + got, min((size_t)avail, n - got));
      last = millis();
    } else if (millis() - last > 2000) {
      return got;
    } else {
      delay(1);
    }
  }
  return got;
}

void setup() {
  // Must hold a whole frame: the default 256 B buffer drops bytes when the host
  // sends the 10 KB frame in one go.
  Serial.setRxBufferSize(FB_BYTES + 1024);
  Serial.begin(115200);

  pinMode(PIN_EPD_PWR, OUTPUT);
  digitalWrite(PIN_EPD_PWR, LOW);   // rail on
  pinMode(PIN_EPD_BUSY, INPUT);
  pinMode(PIN_EPD_RST, OUTPUT);
  pinMode(PIN_EPD_DC, OUTPUT);
  pinMode(PIN_EPD_CS, OUTPUT);
  digitalWrite(PIN_EPD_CS, HIGH);
  SPI.begin(PIN_EPD_SCK, -1, PIN_EPD_MOSI, PIN_EPD_CS);

  // Leave whatever image is on the panel untouched at boot.
  Serial.println("READY");
}

void loop() {
  // Scan the incoming stream for the magic header.
  static size_t matched = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == MAGIC[matched]) matched++;
    else matched = (c == MAGIC[0]) ? 1 : 0;
    if (matched < 4) continue;
    matched = 0;

    size_t got = readExact(fb, FB_BYTES);
    if (got < FB_BYTES) { Serial.printf("ERR timeout (%u/%u bytes)\n", (unsigned)got, (unsigned)FB_BYTES); return; }
    Serial.println("OK");
    Serial.flush();
    epdShow(fb);
    Serial.println("DONE");
  }
  delay(5);
}
