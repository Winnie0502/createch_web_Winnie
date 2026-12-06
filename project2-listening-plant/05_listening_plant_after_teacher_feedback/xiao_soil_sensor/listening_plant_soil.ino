// The Listening Plant - soil moisture only (Seeed XIAO)
// Capacitive soil moisture sensor v1.2: AOUT -> A0, VCC -> 3V3, GND -> GND
// Serial 9600 -> TouchDesigner:
//   W<0-100>   moisture in %, twice a second
//   thirsty    sent once when the soil becomes too dry
//   ok         sent once when the plant has been watered again
//
// Calibrate first: put the sensor in dry soil and read "raw", write it in DRY;
// put it in wet soil and write that number in WET.

const int SOIL_PIN = A0;
int DRY = 800;                  // raw reading in DRY soil  (measure and change)
int WET = 400;                  // raw reading in WET soil  (measure and change)
const int THIRSTY_BELOW = 30;   // % : below this the plant is thirsty
const int OK_ABOVE = 45;        // % : above this it is fine again (gap stops flicker)

bool thirsty = false;

void setup() { Serial.begin(9600); }

void loop() {
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(SOIL_PIN);
  int raw = sum / 16;
  int pct = constrain(map(raw, DRY, WET, 0, 100), 0, 100);

  if (!thirsty && pct < THIRSTY_BELOW) { thirsty = true;  Serial.println("thirsty"); }
  if (thirsty && pct > OK_ABOVE)       { thirsty = false; Serial.println("ok"); }

  Serial.print("W"); Serial.println(pct);
  Serial.print("raw "); Serial.println(raw);   // only for calibration
  delay(500);
}
