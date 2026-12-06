// Mutant Bloom v6 - Seeed XIAO, NO servo
// Story: people pour "polluted water" on the soil -> projection starts + applause audio plays
//        -> audience claps along -> the projected cells grow and shrink with the claps.
//
// Wiring (all sensors: VCC -> 3V3, GND -> GND):
//   A0  capacitive soil moisture sensor, AOUT
//   A1  sound sensor, AO (analog out)
//
// Serial 9600 -> TouchDesigner, one message per line:
//   water        soil just got watered -> start projection + applause audio
//   end          show time is over -> fade out
//   ready        listening for water again
//   L0 ... L9    clap level, every 50 ms
//   M1234        raw moisture reading, twice a second (only for tuning, TouchDesigner can ignore it)

const int SOIL_PIN = A0, MIC_PIN = A1;

const bool WET_IS_LOWER = true;           // most capacitive sensors read LOWER when wet. If yours reads higher, set false.
const int  WET_DELTA = 60;                // how much the reading must change to count as "watered" (tune with the M values)
const unsigned long SHOW_TIME  = 60000;   // projection length after watering (ms)
const unsigned long REARM_TIME = 5000;    // pause after the show before it listens for water again (ms)
const int  MIC_RANGE = 300;               // mic peak-to-peak that maps to level 9
                                          // level always 9? make it bigger. never moves? make it smaller.

enum State { READY, SHOW, REST };
State st = READY;
float baseline = 0, level = 0;
unsigned long t0 = 0, lastL = 0, lastM = 0;

int readSoil() {                           // average 16 readings, the sensor is a bit noisy
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(SOIL_PIN);
  return sum / 16;
}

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
  Serial.begin(9600);
  delay(500);
  baseline = readSoil();
  Serial.println("ready");
}

void loop() {
  // ---- claps ----
  float target = constrain(readMic() * 9.0 / MIC_RANGE, 0, 9);
  level += (target - level) * (target > level ? 0.5 : 0.08);    // jumps up fast, falls slowly
  if (millis() - lastL >= 50) { Serial.print('L'); Serial.println((int)(level + 0.5)); lastL = millis(); }

  // ---- soil ----
  int soil = readSoil();
  if (millis() - lastM >= 500) { Serial.print('M'); Serial.println(soil); lastM = millis(); }
  float wetter = WET_IS_LOWER ? (baseline - soil) : (soil - baseline);

  if (st == READY) {
    if (wetter > WET_DELTA) { st = SHOW; t0 = millis(); Serial.println("water"); }
    else baseline += (soil - baseline) * 0.002;                 // slowly follows the soil drying out
  } else if (st == SHOW) {
    if (millis() - t0 > SHOW_TIME) { st = REST; t0 = millis(); Serial.println("end"); }
  } else {                                                      // REST
    if (millis() - t0 > REARM_TIME) { baseline = soil; st = READY; Serial.println("ready"); }
  }
  // no delay(): readMic() already takes 20 ms per loop
}
