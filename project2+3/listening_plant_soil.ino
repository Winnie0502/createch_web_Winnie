// The Listening Plant - soil moisture sensor (Seeed XIAO)
// Wiring:  sensor VCC -> 3V3,  GND -> GND,  AOUT -> A0
// Sends "W<percent>" (0 = dry, 100 = wet) every 0.5 s at 9600 baud.
// TouchDesigner (serial1_callbacks) reads the W line and decides "thirsty".

#include <Adafruit_TinyUSB.h>   // needed for Serial on XIAO nRF52840

const int SOIL_PIN = A0;

// ---- CALIBRATE THESE TWO NUMBERS ----
int DRY = 715;   // "raw" reading in DRY soil / in the air
int WET = 360;   // "raw" reading in a cup of WATER
// -------------------------------------

void setup() {
  Serial.begin(9600);
}

void loop() {
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(SOIL_PIN);   // average 16 readings
  int raw = sum / 16;

  int pct = map(raw, DRY, WET, 0, 100);
  pct = constrain(pct, 0, 100);

  Serial.print("W");
  Serial.println(pct);
  Serial.print("raw ");
  Serial.println(raw);

  delay(500);
}
