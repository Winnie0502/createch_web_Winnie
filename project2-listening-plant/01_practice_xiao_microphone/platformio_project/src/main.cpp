#include <Arduino.h>
#include <Adafruit_TinyUSB.h>
#include <Wire.h>
#include <LSM6DS3.h>
#include <bluefruit.h>

// IMU
LSM6DS3 imu(I2C_MODE, 0x6A);

// Bluetooth UART service
BLEUart bleuart;

void setup() {
    Serial.begin(115200);
    while (!Serial && millis() < 3000);  // 等电脑连上，最多3秒

    // 给 IMU 通电
    pinMode(PIN_LSM6DS3TR_C_POWER, OUTPUT);
    digitalWrite(PIN_LSM6DS3TR_C_POWER, HIGH);
    delay(100);

    if (imu.begin() != 0) {
        while (true) {
            Serial.println("IMU initialisation failed!");
            delay(1000);
        }
    }
    Serial.println("IMU OK");

    // Initialise Bluetooth
    Bluefruit.begin();
    Bluefruit.setName("XIAO-IMU");

    bleuart.begin();

    // Make the board discoverable
    Bluefruit.Advertising.addFlags(
        BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE
    );

    Bluefruit.Advertising.addService(bleuart);
    Bluefruit.ScanResponse.addName();

    Bluefruit.Advertising.restartOnDisconnect(true);
    Bluefruit.Advertising.start(0);
}

// Transmit a message in small Bluetooth chunks
void sendBLE(String message) {
    message += "\n";

    for (unsigned int i = 0; i < message.length(); i += 20) {
        String chunk = message.substring(i, i + 20);

        size_t sent = bleuart.print(chunk);

        if (sent != chunk.length()) {
            Serial.println("BLE transmission failed");
        }

        delay(30);
    }
}

void loop() {
    // Accelerometer
    float ax = imu.readFloatAccelX();
    float ay = imu.readFloatAccelY();
    float az = imu.readFloatAccelZ();

    // Gyroscope
    float gx = imu.readFloatGyroX();
    float gy = imu.readFloatGyroY();
    float gz = imu.readFloatGyroZ();

    // Temperature
    float temp = imu.readTempC();

    // Construct messages
    String imuMessage = "/imu," +
                        String(ax) + "," +
                        String(ay) + "," +
                        String(az);
                        // String(az) + "," +
                        // String(gx) + "," +
                        // String(gy) + "," +
                        // String(gz);

    String tempMessage = "/sensor/temp," +
                         String(temp);

    // Print to Serial Monitor
    Serial.println(imuMessage);
    Serial.println(tempMessage);

    // Transmit over Bluetooth
    if (Bluefruit.connected() && bleuart.notifyEnabled()) {
        sendBLE(imuMessage);
        sendBLE(tempMessage);
    }

    delay(30);
}