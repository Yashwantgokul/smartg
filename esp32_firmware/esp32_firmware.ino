#include <HTTPClient.h>
#include <WiFi.h>

// ================================================================ //
//                    SmartG ESP32 Firmware v3.0                     //
//     Auto-Calibrating MQ-2 Gas Detection + Buzzer & LED Alert     //
// ================================================================ //

// ---------------------------------------------------------------- //
// 1. CONFIGURATION — Edit these values for your setup
// ---------------------------------------------------------------- //

// WiFi Credentials
const char *ssid = "Sriram's S24 FE";
const char *password = "123456789";

// Backend Server URL (No trailing slash!)
String serverUrl =
    "http://3601-2401-4900-cab4-f990-ad68-2765-afbb-4ce.ngrok-free.app";

// Device ID (must match your database)
String deviceId = "SG01";

// MQ-2 Sensor Pin (use ADC1 pins only: 32, 33, 34, 35, 36, 39)
const int gasSensorPin = 34;

// Buzzer & LED Pins — Change these to match YOUR wiring!
const int buzzerPin = 25; // GPIO 25 → Buzzer (+) pin
const int ledPin = 26;    // GPIO 26 → Red LED (+) pin

// Local alert thresholds (matches backend config.py)
const int LOCAL_WARNING_THRESHOLD = 1500;
const int LOCAL_CRITICAL_THRESHOLD = 2000;

// Critical alarm state tracker
bool criticalAlarmTriggered = false;

// ---------------------------------------------------------------- //
// 2. TIMING
// ---------------------------------------------------------------- //
unsigned long lastHeartbeatTime = 0;
const unsigned long heartbeatInterval = 2000; // Heartbeat every 2s

unsigned long lastSensorTime = 0;
const unsigned long sensorInterval = 1000; // Sensor read every 1s

// ---------------------------------------------------------------- //
// 3. SENSOR WARM-UP & AUTO-CALIBRATION
// ---------------------------------------------------------------- //

// Phase 1: Burn-in — Let the heater stabilize and burn off impurities.
const unsigned long burnInDuration = 120000; // 2 minutes (120s)
bool burnInComplete = false;

// Phase 2: Auto-Calibration — Sample clean air to find baseline.
const int calibrationSamples = 30; // 30 readings over 30 seconds
int calibrationCount = 0;
long calibrationSum = 0;
int cleanAirBaseline = 0; // The average "clean air" ADC value
bool calibrationComplete = false;

// ---------------------------------------------------------------- //
// 4. BACKEND THRESHOLDS (must match config.py exactly)
//    Safe < 1400 | Warning >= 1500 | Critical >= 2000
// ---------------------------------------------------------------- //
// We will map the sensor output so that:
//   - Clean air reads as ~200 (well below Safe threshold of 1400)
//   - A real gas event produces a spike that crosses 1500 / 2000
//
// The mapping formula:
//   scaledValue = ((rawValue - cleanAirBaseline) * scaleFactor) + restingOutput
//
// With a scaleFactor of 3.0 and restingOutput of 200:
//   - Clean air (raw ~= baseline) → sends ~200 to backend
//   - Matchstick/gas (raw jumps +300 above baseline) → sends ~1100
//   - Real leak  (raw jumps +600 above baseline) → sends ~2000 (CRITICAL!)
//   - Heavy gas  (raw jumps +1000 above baseline) → sends ~3200

const float scaleFactor = 3.0;
const int restingOutput = 200;

// ================================================================ //
//                           SETUP                                  //
// ================================================================ //
void setup() {
  Serial.begin(115200);
  delay(1000);

  // Initialize Buzzer & LED pins
  pinMode(buzzerPin, OUTPUT);
  pinMode(ledPin, OUTPUT);
  digitalWrite(buzzerPin, LOW);
  digitalWrite(ledPin, LOW);

  // Quick self-test: beep and blink once on boot
  digitalWrite(buzzerPin, HIGH);
  digitalWrite(ledPin, HIGH);
  delay(200);
  digitalWrite(buzzerPin, LOW);
  digitalWrite(ledPin, LOW);

  Serial.println("\n====================================");
  Serial.println("   SmartG ESP32 v3.0 Starting...");
  Serial.println("   Buzzer: GPIO " + String(buzzerPin));
  Serial.println("   LED:    GPIO " + String(ledPin));
  Serial.println("====================================");

  // Connect to WiFi
  WiFi.begin(ssid, password);
  Serial.print("[WiFi] Connecting to: ");
  Serial.println(ssid);

  int wifiAttempts = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    wifiAttempts++;
    if (wifiAttempts > 40) { // 20 second timeout
      Serial.println("\n[WiFi] Connection failed! Restarting...");
      ESP.restart();
    }
  }

  Serial.println();
  Serial.println("[WiFi] Connected!");
  Serial.print("[WiFi] IP Address: ");
  Serial.println(WiFi.localIP());

  Serial.println();
  Serial.println(">> Phase 1: Sensor Burn-in (2 minutes)");
  Serial.println("   The MQ-2 heater is stabilizing. Please wait...");
}

// ================================================================ //
//                          MAIN LOOP                               //
// ================================================================ //
void loop() {

  // --- Heartbeat (runs at all times, even during warm-up) ---
  if (millis() - lastHeartbeatTime >= heartbeatInterval) {
    sendHeartbeat();
    lastHeartbeatTime = millis();
  }

  // --- Sensor Logic (phased startup) ---
  if (millis() - lastSensorTime >= sensorInterval) {
    lastSensorTime = millis();

    // ========== PHASE 1: BURN-IN ========== //
    if (!burnInComplete) {
      unsigned long remaining = burnInDuration - millis();
      if (millis() >= burnInDuration) {
        burnInComplete = true;
        Serial.println("\n[Phase 1] Burn-in COMPLETE.");
        Serial.println(
            ">> Phase 2: Auto-Calibrating clean air baseline (30 seconds)...");
      } else {
        // Print countdown every 10 seconds
        if ((remaining / 1000) % 10 == 0) {
          Serial.printf("[Phase 1] Burn-in: %lu seconds remaining...\n",
                        remaining / 1000);
        }
      }
      return; // Skip sensor reading during burn-in
    }

    // ========== PHASE 2: AUTO-CALIBRATION ========== //
    if (!calibrationComplete) {
      int raw = analogRead(gasSensorPin);
      calibrationSum += raw;
      calibrationCount++;

      Serial.printf("[Phase 2] Calibrating %d/%d  (Raw ADC: %d)\n",
                    calibrationCount, calibrationSamples, raw);

      if (calibrationCount >= calibrationSamples) {
        cleanAirBaseline = calibrationSum / calibrationSamples;
        calibrationComplete = true;

        Serial.println("\n====================================");
        Serial.printf("  AUTO-CALIBRATION COMPLETE!\n");
        Serial.printf("  Clean Air Baseline: %d\n", cleanAirBaseline);
        Serial.printf("  Scale Factor: %.1f\n", scaleFactor);
        Serial.printf("  Resting Output: %d\n", restingOutput);
        Serial.println("====================================");
        Serial.println(">> Phase 3: LIVE MONITORING ACTIVE");
        Serial.println("   Sending calibrated data to backend.\n");
      }
      return; // Skip sending data during calibration
    }

    // ========== PHASE 3: LIVE MONITORING ========== //
    int rawValue = analogRead(gasSensorPin);

    // Scale the reading relative to the clean air baseline
    int delta = rawValue - cleanAirBaseline;
    int scaledValue = (int)(delta * scaleFactor) + restingOutput;

    // Clamp to valid range
    if (scaledValue < 0)
      scaledValue = 0;
    if (scaledValue > 4095)
      scaledValue = 4095;

    // Send the calibrated value to the backend
    sendSensorData(scaledValue);

    // ---- LOCAL BUZZER & LED ALERT LOGIC ---- //
    if (scaledValue >= LOCAL_CRITICAL_THRESHOLD) {
      if (!criticalAlarmTriggered) {
        // FIRST TIME crossing critical: 5-second alarm blast!
        criticalAlarmTriggered = true;
        Serial.println(
            "\n[ALARM] CRITICAL THRESHOLD CROSSED! Sounding 5-second alarm...");

        digitalWrite(ledPin, HIGH); // LED solid ON for entire 5 seconds

        // Rapid beeping for 5 seconds (5000ms)
        unsigned long alarmStart = millis();
        while (millis() - alarmStart < 5000) {
          digitalWrite(buzzerPin, HIGH);
          delay(100);
          digitalWrite(buzzerPin, LOW);
          delay(100);
        }

        digitalWrite(buzzerPin, LOW);
        digitalWrite(ledPin, LOW);
        Serial.println("[ALARM] 5-second alarm complete.");
      }
      // After initial alarm, keep LED on as visual indicator
      digitalWrite(ledPin, HIGH);
    } else if (scaledValue >= LOCAL_WARNING_THRESHOLD) {
      // WARNING: Slow buzzer pulse + LED blink
      digitalWrite(ledPin, HIGH);
      digitalWrite(buzzerPin, HIGH);
      delay(150);
      digitalWrite(buzzerPin, LOW);
      digitalWrite(ledPin, LOW);
    } else {
      // SAFE: Everything OFF, reset alarm flag
      digitalWrite(buzzerPin, LOW);
      digitalWrite(ledPin, LOW);
      criticalAlarmTriggered = false; // Reset so alarm fires again next time
    }

    // Debug output
    Serial.printf("[LIVE] Raw: %d | Baseline: %d | Delta: %d | Sent: %d",
                  rawValue, cleanAirBaseline, delta, scaledValue);

    // Status indicator
    if (scaledValue < 1400) {
      Serial.println("  [SAFE]");
    } else if (scaledValue < 1500) {
      Serial.println("  [ELEVATED]");
    } else if (scaledValue < 2000) {
      Serial.println("  [WARNING] ~buzzer~");
    } else {
      Serial.println("  [!! CRITICAL !!] ~BUZZER+LED~");
    }
  }
}

// ================================================================ //
//                     NETWORK FUNCTIONS                            //
// ================================================================ //

void sendHeartbeat() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[!] WiFi disconnected. Attempting reconnect...");
    WiFi.reconnect();
    return;
  }

  HTTPClient http;
  String url = serverUrl + "/api/heartbeat";

  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(5000);

  String payload = "{\"device_id\":\"" + deviceId + "\"}";

  int httpResponseCode = http.POST(payload);

  if (httpResponseCode > 0) {
    Serial.printf("[Heartbeat] OK (Code: %d)\n", httpResponseCode);
  } else {
    Serial.printf("[Heartbeat] FAILED: %s\n",
                  http.errorToString(httpResponseCode).c_str());
  }

  http.end();
}

void sendSensorData(int gasValue) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[!] WiFi disconnected. Skipping sensor send.");
    return;
  }

  HTTPClient http;
  String url = serverUrl + "/api/sensor-data";

  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(5000);

  String payload = "{\"device_id\":\"" + deviceId +
                   "\", \"gas_value\":" + String(gasValue) + "}";

  int httpResponseCode = http.POST(payload);

  if (httpResponseCode > 0) {
    // Silent success — debug is printed in the main loop
  } else {
    Serial.printf("[SensorData] FAILED: %s\n",
                  http.errorToString(httpResponseCode).c_str());
  }

  http.end();
}