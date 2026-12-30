/*
 * Audio spectrum analyser - ESP32 + SSD1306 OLED (128x64, I2C)
 *
 * STATUS: written and reviewed against the host-side Python model in
 * ../src, but NOT yet validated on real hardware. Pin choices and the
 * sampling loop still need a bench test with an actual mic module.
 *
 * Wiring (planned):
 *   MAX4466 mic module OUT -> GPIO34 (ADC1, input only)
 *   MAX4466 VCC -> 3V3, GND -> GND
 *   SSD1306 SDA -> GPIO21, SCL -> GPIO22, VCC -> 3V3, GND -> GND
 *
 * Libraries needed (Arduino Library Manager):
 *   Adafruit SSD1306, Adafruit GFX Library
 * The FFT below is a small radix-2 implementation ported from the
 * Python version instead of pulling in arduinoFFT, mostly so I can
 * explain every line of it in a viva.
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_W 128
#define SCREEN_H 64
#define MIC_PIN 34
#define SAMPLES 512            // must stay a power of two
#define SAMPLE_RATE 8000       // Hz, Nyquist 4 kHz is enough for bars
#define NUM_BANDS 16
#define F_MIN 50.0f
#define F_MAX 4000.0f

Adafruit_SSD1306 display(SCREEN_W, SCREEN_H, &Wire, -1);

float vReal[SAMPLES];
float vImag[SAMPLES];
float bandLevel[NUM_BANDS] = {0};
float peakHold[NUM_BANDS] = {0};

// Iterative Cooley-Tukey FFT, same structure as src/fft.py.
void fft(float *real, float *imag, int n) {
  // bit-reversal permutation
  for (int i = 1, j = 0; i < n; i++) {
    int bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      float tr = real[i]; real[i] = real[j]; real[j] = tr;
      float ti = imag[i]; imag[i] = imag[j]; imag[j] = ti;
    }
  }
  for (int size = 2; size <= n; size <<= 1) {
    float angle = -2.0f * PI / size;
    float wStepR = cos(angle), wStepI = sin(angle);
    int half = size / 2;
    for (int start = 0; start < n; start += size) {
      float wR = 1.0f, wI = 0.0f;
      for (int k = 0; k < half; k++) {
        int a = start + k, b = start + k + half;
        float oddR = real[b] * wR - imag[b] * wI;
        float oddI = real[b] * wI + imag[b] * wR;
        real[b] = real[a] - oddR;
        imag[b] = imag[a] - oddI;
        real[a] += oddR;
        imag[a] += oddI;
        float nextR = wR * wStepR - wI * wStepI;
        wI = wR * wStepI + wI * wStepR;
        wR = nextR;
      }
    }
  }
}

void sampleAudio() {
  // Busy-wait sampling is crude; a timer ISR or I2S mic is the proper
  // fix. For 8 kHz and a display toy this should be close enough,
  // but the real sample rate needs measuring on hardware.
  unsigned long periodUs = 1000000UL / SAMPLE_RATE;
  unsigned long next = micros();
  long sum = 0;
  for (int i = 0; i < SAMPLES; i++) {
    while ((long)(micros() - next) < 0) { /* wait */ }
    next += periodUs;
    int raw = analogRead(MIC_PIN);   // 12-bit, 0..4095
    vReal[i] = raw;
    vImag[i] = 0;
    sum += raw;
  }
  float mean = (float)sum / SAMPLES;  // remove ADC DC bias
  for (int i = 0; i < SAMPLES; i++) {
    // Hann window, same as the host model
    float w = 0.5f - 0.5f * cos(2.0f * PI * i / (SAMPLES - 1));
    vReal[i] = (vReal[i] - mean) * w;
  }
}

void computeBands() {
  float ratio = pow(F_MAX / F_MIN, 1.0f / NUM_BANDS);
  float binWidth = (float)SAMPLE_RATE / SAMPLES;
  for (int b = 0; b < NUM_BANDS; b++) {
    float lo = F_MIN * pow(ratio, b);
    float hi = F_MIN * pow(ratio, b + 1);
    int start = max(1, (int)(lo / binWidth));
    int end = min(SAMPLES / 2, (int)ceil(hi / binWidth));
    float peak = 0;
    for (int i = start; i < end; i++) {
      float mag = sqrt(vReal[i] * vReal[i] + vImag[i] * vImag[i]);
      if (mag > peak) peak = mag;
    }
    // fast attack, slow decay; peak marker falls even slower
    if (peak >= bandLevel[b]) bandLevel[b] = peak;
    else bandLevel[b] = max(peak, bandLevel[b] * 0.82f);
    peakHold[b] = max(bandLevel[b], peakHold[b] * 0.94f);
  }
}

void drawBars() {
  display.clearDisplay();
  float loudest = 1.0f;
  for (int b = 0; b < NUM_BANDS; b++)
    if (peakHold[b] > loudest) loudest = peakHold[b];
  int barW = SCREEN_W / NUM_BANDS;
  for (int b = 0; b < NUM_BANDS; b++) {
    int h = (int)(bandLevel[b] / loudest * (SCREEN_H - 4));
    int x = b * barW;
    display.fillRect(x + 1, SCREEN_H - h, barW - 2, h, SSD1306_WHITE);
    int peakY = SCREEN_H - 1 - (int)(peakHold[b] / loudest * (SCREEN_H - 5));
    display.drawFastHLine(x + 1, peakY, barW - 2, SSD1306_WHITE);
  }
  display.display();
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("SSD1306 not found at 0x3C - check wiring");
    while (true) delay(1000);
  }
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("spectrum analyser");
  display.display();
}

void loop() {
  sampleAudio();
  fft(vReal, vImag, SAMPLES);
  computeBands();
  drawBars();
}
