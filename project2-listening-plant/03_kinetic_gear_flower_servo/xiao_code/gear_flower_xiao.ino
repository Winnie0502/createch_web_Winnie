// Mutant Gear Flower - Seeed XIAO
// Bottle switch on D2 (copper foil -> closes to GND)
// Servo signal on D3 (servo red -> 5V, brown -> GND)
// TouchDesigner sends applause level 0-9 over Serial (one digit + newline)
//
// Servo +-32 deg  ->  petals +-64 deg (sun 24 teeth : planet 12 teeth = 2x)
// Do NOT go past +-35 deg: petals were only tested to +-70 deg.
//
// If your XIAO is ESP32-C3 / ESP32-S3: install "ESP32Servo" and change
// the include below to  #include <ESP32Servo.h>

#include <Servo.h>

const int BOTTLE_PIN = D2;
const int SERVO_PIN  = D3;
const int CENTER     = 90;     // petals point straight out at this angle
const float MAX_AMP  = 32.0;   // safety limit (servo degrees)
const unsigned long WAIT_MS = 7000;  // let the projection animation run first

Servo s;
bool dosed = false;
unsigned long doseTime = 0;
int clap = 0;            // 0..9 from TouchDesigner
float amp = 0, phase = 0, angle = CENTER;

void setup() {
  pinMode(BOTTLE_PIN, INPUT_PULLUP);
  s.attach(SERVO_PIN);
  s.write(CENTER);
  Serial.begin(9600);
}

void loop() {
  bool bottle = digitalRead(BOTTLE_PIN) == LOW;
  if (bottle && !dosed) { dosed = true; doseTime = millis(); Serial.println("dose"); }
  if (!bottle && dosed) { dosed = false; Serial.println("clean"); }

  while (Serial.available()) {
    char c = Serial.read();
    if (c >= '0' && c <= '9') clap = c - '0';
  }

  float target = 0;
  if (dosed && millis() - doseTime > WAIT_MS) target = 12 + clap * 2.2;
  if (target > MAX_AMP) target = MAX_AMP;
  amp += (target - amp) * 0.02;

  phase += 0.025 + clap * 0.006;
  float a = CENTER + amp * (0.8 * sin(phase) + 0.2 * sin(phase * 3.7));
  angle += (a - angle) * 0.5;
  s.write((int)angle);
  delay(20);
}
