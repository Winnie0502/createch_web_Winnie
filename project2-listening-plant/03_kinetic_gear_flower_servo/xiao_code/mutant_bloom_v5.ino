// Mutant Bloom v5 - Seeed XIAO listens to the claps itself
// Story: bottle in -> flower twists (no projection) -> audience claps -> flower stops -> projection.
//
// Wiring:
//   D2  bottle switch (copper foil -> GND)
//   D3  servo signal (orange). Servo red -> 5V, brown -> GND
//   A0  sound sensor analog OUT (AO). Sensor VCC -> 3V3, GND -> GND
//
// Serial 9600 -> TouchDesigner, one message per line:
//   dose / stop / show / clean   story events
//   L0 ... L9                    applause level, sent every 50 ms (use it to drive the red cells)
//
// Gears 2x: servo +-24 deg = petals +-48 deg. Petals touch at +-60 deg, keep MAX_AMP <= 25.
// ESP32 XIAO: use #include <ESP32Servo.h> instead of <Servo.h>.
#include <Servo.h>

const int BOTTLE_PIN = D2, SERVO_PIN = D3, MIC_PIN = A0, CENTER = 90;
const float MAX_AMP = 24.0;               // twist size (servo degrees)
const unsigned long START_DELAY = 1500;   // ms after the bottle before twisting
const int CLAP_LEVEL = 4;                 // level (0-9) that counts as clapping
const unsigned long CLAP_HOLD = 600;      // clapping must last this long (ms)
const int MIC_RANGE = 300;                // mic peak-to-peak that maps to level 9
                                          // level always 9? make it bigger. never moves? make it smaller.

enum State { IDLE, TWIST, STOPPING, SHOW };
State st = IDLE;
Servo s;
unsigned long t0 = 0, clapStart = 0, lastSend = 0;
float level = 0, amp = 0, phase = 0, angle = CENTER;

void setState(State n, const char* msg) { st = n; t0 = millis(); Serial.println(msg); }

int readMic() {                            // loudness = peak-to-peak over 20 ms
  unsigned long start = millis();
  int lo = 4095, hi = 0;
  while (millis() - start < 20) {
    int v = analogRead(MIC_PIN);
    if (v < lo) lo = v;
    if (v > hi) hi = v;
  }
  return hi - lo;
}

void setup() {
  pinMode(BOTTLE_PIN, INPUT_PULLUP);
  s.attach(SERVO_PIN);
  s.write(CENTER);
  Serial.begin(9600);
}

void loop() {
  // ---- listen ----
  float target = constrain(readMic() * 9.0 / MIC_RANGE, 0, 9);
  level += (target - level) * (target > level ? 0.5 : 0.08);   // jumps up fast, falls slowly
  int L = (int)(level + 0.5);
  if (millis() - lastSend >= 50) { Serial.print('L'); Serial.println(L); lastSend = millis(); }

  // ---- story ----
  bool bottle = digitalRead(BOTTLE_PIN) == LOW;
  if (!bottle && st != IDLE) setState(IDLE, "clean");
  if (bottle && st == IDLE)  setState(TWIST, "dose");

  if (st == TWIST && millis() - t0 > START_DELAY) {
    if (L >= CLAP_LEVEL) {
      if (clapStart == 0) clapStart = millis();
      if (millis() - clapStart > CLAP_HOLD) setState(STOPPING, "stop");
    } else clapStart = 0;
  } else clapStart = 0;

  // ---- move ----
  float want = 0;
  if (st == TWIST && millis() - t0 > START_DELAY)
    want = MAX_AMP * (0.75 + 0.25 * sin(millis() * 0.0007));
  amp += (want - amp) * (want > amp ? 0.02 : 0.08);
  phase += 0.05 + 0.02 * sin(millis() * 0.0003);
  float a = CENTER + amp * (0.8 * sin(phase) + 0.2 * sin(phase * 3.7));
  angle += (a - angle) * 0.5;
  s.write((int)angle);

  if (st == STOPPING && amp < 0.5 && fabs(angle - CENTER) < 1.0) setState(SHOW, "show");
  // no delay(): readMic() already takes 20 ms per loop
}
