// Mutant Bloom v4 - Seeed XIAO
// Story: bottle in the feeding slot -> the flower twists (no projection yet)
//        -> audience claps -> the flower stops -> projection starts.
// Wiring: bottle switch on D2 (copper foil -> GND). Servo signal D3, red 5V, brown GND.
// Serial 9600. XIAO -> TouchDesigner: "dose", "stop", "show", "clean" (one per line).
// TouchDesigner -> XIAO: applause level as one digit 0-9.
// Gears 2x: servo +-24 deg = petals +-48 deg. Petals touch at +-60 deg, keep MAX_AMP <= 25.
// ESP32 XIAO: use #include <ESP32Servo.h> instead.
#include <Servo.h>

const int BOTTLE_PIN = D2, SERVO_PIN = D3, CENTER = 90;
const float MAX_AMP = 24.0;               // twist size (servo degrees)
const unsigned long START_DELAY = 1500;   // ms after the bottle before twisting
const int CLAP_LEVEL = 3;                 // applause level (0-9) that counts as clapping
const unsigned long CLAP_HOLD = 600;      // clapping must last this long (ms)

enum State { IDLE, TWIST, STOPPING, SHOW };
State st = IDLE;
Servo s;
unsigned long t0 = 0, clapStart = 0;
int clap = 0;
float amp = 0, phase = 0, angle = CENTER;

void setState(State n, const char* msg) { st = n; t0 = millis(); Serial.println(msg); }

void setup() {
  pinMode(BOTTLE_PIN, INPUT_PULLUP);
  s.attach(SERVO_PIN);
  s.write(CENTER);
  Serial.begin(9600);
}

void loop() {
  bool bottle = digitalRead(BOTTLE_PIN) == LOW;
  while (Serial.available()) { char c = Serial.read(); if (c >= '0' && c <= '9') clap = c - '0'; }

  if (!bottle && st != IDLE) setState(IDLE, "clean");       // bottle removed: reset everything
  if (bottle && st == IDLE)  setState(TWIST, "dose");       // bottle in: start twisting

  if (st == TWIST && millis() - t0 > START_DELAY) {          // wait for steady applause
    if (clap >= CLAP_LEVEL) {
      if (clapStart == 0) clapStart = millis();
      if (millis() - clapStart > CLAP_HOLD) setState(STOPPING, "stop");
    } else clapStart = 0;
  } else clapStart = 0;

  float target = 0;
  if (st == TWIST && millis() - t0 > START_DELAY)
    target = MAX_AMP * (0.75 + 0.25 * sin(millis() * 0.0007));   // slow breathing of the twist
  amp += (target - amp) * (target > amp ? 0.02 : 0.08);          // stops faster than it starts
  phase += 0.05 + 0.02 * sin(millis() * 0.0003);                 // speed changes a little, feels alive
  float a = CENTER + amp * (0.8 * sin(phase) + 0.2 * sin(phase * 3.7));
  angle += (a - angle) * 0.5;
  s.write((int)angle);

  if (st == STOPPING && amp < 0.5 && fabs(angle - CENTER) < 1.0) setState(SHOW, "show");  // fully still -> projection
  delay(20);
}
