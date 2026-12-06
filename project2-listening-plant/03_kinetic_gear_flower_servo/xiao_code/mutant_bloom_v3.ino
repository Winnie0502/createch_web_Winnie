// Mutant Bloom kit v3 (10 petals) - Seeed XIAO
// Bottle switch on D2 (copper foil -> GND). Servo signal on D3, red 5V, brown GND.
// TouchDesigner sends applause level 0-9 over Serial.
// Gears: sun 20 teeth : planet 10 teeth = 2x  -> servo +-24 deg = petals +-48 deg.
// Petals touch each other at +-60 deg (servo +-30). Keep MAX_AMP <= 25.
// ESP32 XIAO: use #include <ESP32Servo.h> instead.
#include <Servo.h>
const int BOTTLE_PIN = D2, SERVO_PIN = D3, CENTER = 90;
const float MAX_AMP = 24.0;
const unsigned long WAIT_MS = 7000;
Servo s; bool dosed = false; unsigned long doseTime = 0; int clap = 0;
float amp = 0, phase = 0, angle = CENTER;
void setup() { pinMode(BOTTLE_PIN, INPUT_PULLUP); s.attach(SERVO_PIN); s.write(CENTER); Serial.begin(9600); }
void loop() {
  bool bottle = digitalRead(BOTTLE_PIN) == LOW;
  if (bottle && !dosed) { dosed = true; doseTime = millis(); Serial.println("dose"); }
  if (!bottle && dosed) { dosed = false; Serial.println("clean"); }
  while (Serial.available()) { char c = Serial.read(); if (c >= '0' && c <= '9') clap = c - '0'; }
  float target = 0;
  if (dosed && millis() - doseTime > WAIT_MS) target = 10 + clap * 1.6;
  if (target > MAX_AMP) target = MAX_AMP;
  amp += (target - amp) * 0.02;
  phase += 0.03 + clap * 0.007;
  float a = CENTER + amp * (0.8 * sin(phase) + 0.2 * sin(phase * 3.7));
  angle += (a - angle) * 0.5;
  s.write((int)angle);
  delay(20);
}
