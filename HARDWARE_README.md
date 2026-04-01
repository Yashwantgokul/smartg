# 🔌 SmartG Hardware Documentation

> Technical documentation covering the MQ-2 gas sensor, ESP32 microcontroller, wiring, communication protocol, and firmware internals.

---

## 📑 Table of Contents

- [Hardware Components](#-hardware-components)
- [How the MQ-2 Gas Sensor Works](#-how-the-mq-2-gas-sensor-works)
- [ESP32 Microcontroller](#-esp32-microcontroller)
- [Circuit Wiring Diagram](#-circuit-wiring-diagram)
- [Hardware-to-Software Communication](#-hardware-to-software-communication)
- [Firmware Internals (v3.0)](#-firmware-internals-v30)
- [Signal Processing Pipeline](#-signal-processing-pipeline)
- [Local Alert System](#-local-alert-system)
- [Common Hardware Issues](#-common-hardware-issues)
- [Hardware Specifications Summary](#-hardware-specifications-summary)

---

## 🧩 Hardware Components

| # | Component | Model / Spec | Purpose |
|---|-----------|-------------|---------|
| 1 | Microcontroller | **ESP32 DevKit v1** (Dual-core, 240 MHz, WiFi + Bluetooth) | Brain of the system — reads sensor, processes data, communicates with backend |
| 2 | Gas Sensor | **MQ-2** (Metal Oxide Semiconductor) | Detects combustible gases: LPG, Methane, Propane, Hydrogen, Smoke |
| 3 | Buzzer | **Active Piezo Buzzer** (5V/3.3V) | Local audible alarm on gas detection |
| 4 | LED | **5mm Red LED** (with 220Ω current-limiting resistor) | Visual warning indicator |
| 5 | Breadboard | Standard 830-point breadboard | Component mounting and wiring |
| 6 | Jumper Wires | Male-to-Male / Male-to-Female | Electrical connections between components |
| 7 | USB Cable | Micro-USB (Type-B) | Power supply + firmware upload |

---

## 🔬 How the MQ-2 Gas Sensor Works

### Internal Structure

The MQ-2 is a **Metal Oxide Semiconductor (MOS)** type gas sensor. Inside the metal mesh cap, there is a tiny ceramic tube coated with **Tin Dioxide (SnO₂)**.

```
   ┌──────────────────────┐
   │   Metal Mesh Cap     │  ← Allows gas molecules to pass through
   │  ┌────────────────┐  │
   │  │  SnO₂ Coating  │  │  ← Tin Dioxide (sensing material)
   │  │  ┌──────────┐  │  │
   │  │  │  Heater   │  │  │  ← Ni-Cr alloy coil (~300°C)
   │  │  │  Coil     │  │  │
   │  │  └──────────┘  │  │
   │  └────────────────┘  │
   │       6 Pins          │
   └──────────────────────┘
```

### How Detection Works

1. **Heating Phase**: An internal **Nickel-Chromium (Ni-Cr) heating coil** heats the SnO₂ element to approximately **300°C**. This is powered by the sensor's VCC (5V) pin.

2. **Clean Air State**: In clean air, oxygen molecules are absorbed onto the SnO₂ surface. This creates a **depletion layer** that results in **high electrical resistance** across the sensor element.

3. **Gas Detection**: When combustible gas molecules (LPG, methane, smoke, etc.) reach the heated SnO₂ surface:
   - Gas molecules **react with the absorbed oxygen**, releasing electrons.
   - This **reduces the electrical resistance** of the SnO₂ element.
   - The **higher the gas concentration**, the **lower the resistance**.

4. **Voltage Output**: The MQ-2 module contains a voltage divider circuit. As resistance drops (gas detected), the **output voltage increases** on the analog pin (A0).

### Detection Principle Summary

```
 Gas Concentration ↑  →  SnO₂ Resistance ↓  →  Output Voltage ↑  →  ADC Value ↑
```

### Detectable Gases

| Gas | Chemical Formula | Sensitivity Range |
|-----|-----------------|-------------------|
| LPG (Liquefied Petroleum Gas) | C₃H₈ / C₄H₁₀ | 200 – 5000 ppm |
| Methane | CH₄ | 300 – 5000 ppm |
| Propane | C₃H₈ | 200 – 5000 ppm |
| Hydrogen | H₂ | 300 – 5000 ppm |
| Smoke/Combustion | — | 300 – 5000 ppm |
| Alcohol vapors | C₂H₅OH | 100 – 2000 ppm |

### MQ-2 Module Pinout

The MQ-2 breakout module has **4 pins**:

| Pin | Name | Description |
|-----|------|-------------|
| VCC | Power | Connect to **5V** (the internal heater requires 5V to reach operating temperature) |
| GND | Ground | Connect to ESP32 GND |
| A0 | Analog Output | Outputs a variable voltage (0V – 3.3V) proportional to gas concentration. **This is the pin SmartG uses.** |
| D0 | Digital Output | Outputs HIGH or LOW based on the potentiometer threshold. Not used by SmartG. |

### The Potentiometer (Blue Trim Pot)

The MQ-2 module has a small **blue square potentiometer** with a brass screw on top:

```
   ┌─────────┐
   │  ┌───┐  │
   │  │ ⊕ │  │  ← Turn with small flathead screwdriver
   │  └───┘  │
   │   POT   │
   └─────────┘
```

- **Clockwise** → Increases sensitivity (higher baseline voltage)
- **Counter-clockwise** → Decreases sensitivity (lower baseline voltage)
- This potentiometer **only affects the D0 (digital) output** threshold. The A0 (analog) output is not directly controlled by the pot.
- **SmartG uses software auto-calibration** instead of relying on the potentiometer, making physical tuning optional.

### Burn-in / Warm-up Phenomenon

When the MQ-2 is first powered on (especially after sitting idle for hours/days):

1. **Moisture and stray gas molecules** accumulate on the SnO₂ surface while the sensor is cold.
2. When power is applied, the **heater rapidly burns off** these contaminants.
3. This causes a **temporary, massive drop in resistance** — which the ESP32 reads as a false gas spike.
4. The spike typically lasts **30 seconds to 3 minutes**, then stabilizes.

```
ADC Value
 4000 ┤ ██
 3500 ┤ ████
 3000 ┤  ██████
 2500 ┤    ████████████████████████████  ← Stabilized baseline
 2000 ┤
 1500 ┤
      └────────────────────────────────── Time
      0s   30s   60s   90s   120s
           ↑ Burn-in spike
```

**SmartG handles this** with a 2-minute burn-in phase where no sensor data is sent to the backend.

---

## 🔧 ESP32 Microcontroller

### Why ESP32?

| Feature | Specification | Why It Matters |
|---------|--------------|----------------|
| WiFi | 802.11 b/g/n (2.4 GHz) | Sends sensor data to backend server over HTTP |
| ADC Resolution | **12-bit** (0 – 4095) | Higher precision than Arduino Uno's 10-bit (0 – 1023) |
| ADC Voltage | **0 – 3.3V** | Compatible with MQ-2 module's analog output |
| Clock Speed | Dual-core, 240 MHz | Fast enough for real-time processing + WiFi |
| Flash Memory | 4 MB | Stores firmware code |
| GPIO Pins | 34 available | Enough for sensor + buzzer + LED + future expansion |
| Power | 5V via Micro-USB | Simple USB power supply |

### ADC (Analog-to-Digital Converter) Details

The ESP32's ADC converts the MQ-2's analog voltage into a digital number:

```
 Voltage:   0V ──────────────────────────── 3.3V
 ADC Value: 0  ──────────────────────────── 4095
                        ↕
              Each step = 3.3V / 4095 = 0.806 mV
```

**Important ADC Notes for ESP32:**
- **Use ADC1 pins only** (GPIO 32, 33, 34, 35, 36, 39). ADC2 pins conflict with WiFi.
- ESP32 ADC has known **non-linearity** at extreme ends (< 100mV and > 3100mV), but the MQ-2 typically operates in the reliable mid-range.
- SmartG uses **GPIO 34** — a dedicated input-only ADC1 pin with no internal pull-up/pull-down, making it ideal for analog sensor reading.

### ESP32 vs Arduino Uno — Why Readings Differ

| Property | Arduino Uno | ESP32 |
|----------|-------------|-------|
| ADC Resolution | 10-bit (0 – 1023) | 12-bit (0 – 4095) |
| Reference Voltage | 5V | 3.3V |
| Same 1V analog signal reads as: | ~205 | ~1241 |
| Same 2V analog signal reads as: | ~410 | ~2482 |

This is why an MQ-2 sensor that shows "low" values on an Arduino Uno can show "high" values on an ESP32 — **it's the same physical voltage**, just measured on a more sensitive scale.

---

## 🔗 Circuit Wiring Diagram

### Connection Table

| ESP32 Pin | Component | Component Pin | Notes |
|-----------|-----------|---------------|-------|
| **3.3V** | — | — | Do NOT power the MQ-2 from 3.3V (heater needs 5V) |
| **5V (VIN)** | MQ-2 Module | VCC | Powers the MQ-2 internal heater |
| **GND** | MQ-2 Module | GND | Common ground (shared with all components) |
| **GPIO 34** | MQ-2 Module | A0 | Analog gas concentration signal |
| **GPIO 25** | Active Buzzer | (+) Positive | Signal pin for buzzer |
| **GND** | Active Buzzer | (–) Negative | Buzzer ground |
| **GPIO 26** | 220Ω Resistor | One end | Current-limiting for LED |
| — | 220Ω Resistor (other end) | Red LED Anode (+) | Resistor protects LED from burnout |
| **GND** | Red LED | Cathode (–) | LED ground (short leg) |

### Wiring Visualization

```
                    ESP32 DevKit v1
                 ┌─────────────────┐
                 │                 │
            5V ──┤ VIN         D34 ├── A0 (MQ-2 Analog Out)
                 │                 │
           GND ──┤ GND         D25 ├── Buzzer (+)
                 │                 │
                 │             D26 ├── 220Ω ──→ LED (+)
                 │                 │
                 │             GND ├── Buzzer (–), LED (–), MQ-2 GND
                 │                 │
                 └────────┬────────┘
                          │
                      Micro-USB
                     (Power + Upload)


   MQ-2 Module                 Buzzer              Red LED
  ┌───────────┐            ┌──────────┐         ┌──────────┐
  │ VCC → 5V  │            │ (+) → D25│         │ (+)→220Ω→D26
  │ GND → GND │            │ (–) → GND│         │ (–) → GND│
  │ A0  → D34 │            └──────────┘         └──────────┘
  │ D0  → N/C │  (Not Connected)
  └───────────┘
```

### Power Considerations

- The **MQ-2's internal heater draws ~150mA** at 5V. The ESP32's VIN (5V from USB) can supply this.
- The **ESP32 itself draws ~80mA** during WiFi transmission.
- Total system power: **~250mA at 5V** — easily supplied by a standard USB port or 5V/1A adapter.
- For battery-powered operation, a **18650 Li-ion cell + TP4056 charger module** is recommended.

---

## 📡 Hardware-to-Software Communication

### Communication Protocol

The ESP32 communicates with the Flask backend server over **WiFi using HTTP POST requests**.

```
┌──────────┐                                    ┌──────────────────┐
│  ESP32   │ ── WiFi (2.4 GHz) ──────────────▶  │  Flask Backend   │
│          │    HTTP POST (JSON)                  │  (Port 5000)     │
│          │                                      │                  │
│  Every   │ POST /api/sensor-data               │  Processes via   │
│  1 sec   │ {"device_id":"SG01","gas_value":200}│  incident_detector│
│          │                                      │                  │
│  Every   │ POST /api/heartbeat                 │  Updates device  │
│  2 sec   │ {"device_id":"SG01"}                │  last_seen       │
└──────────┘                                    └──────────────────┘
```

### Data Flow (Sensor Reading → Alert)

```
Step 1: Sensor Read
   analogRead(GPIO 34) → Raw ADC value (0-4095)

Step 2: Calibration & Scaling
   delta = rawValue - cleanAirBaseline
   scaledValue = (delta × 3.0) + 200

Step 3: Local Alert Check
   if scaledValue >= 2000 → Buzzer ON (5 sec) + LED ON
   if scaledValue >= 1500 → Buzzer pulse + LED blink

Step 4: WiFi Transmission
   HTTP POST → http://<server>:5000/api/sensor-data
   Body: {"device_id": "SG01", "gas_value": <scaledValue>}

Step 5: Backend Processing
   incident_detector.py → process_reading()
   → Check thresholds → Create/update incident
   → If Critical: Send Telegram + Twilio voice call

Step 6: Dashboard Update
   Dashboard polls GET /api/dashboard/status every few seconds
   → Displays real-time gas level, device status, alerts
```

### JSON Payloads

**Sensor Data (every 1 second):**
```json
{
  "device_id": "SG01",
  "gas_value": 1850
}
```

**Heartbeat (every 2 seconds):**
```json
{
  "device_id": "SG01"
}
```

### Network Requirements

| Requirement | Detail |
|-------------|--------|
| WiFi Band | 2.4 GHz only (ESP32 does not support 5 GHz) |
| Protocol | HTTP (not HTTPS, unless using Ngrok) |
| Latency | < 500ms recommended for real-time monitoring |
| Bandwidth | ~1 KB per sensor reading, ~0.5 KB per heartbeat |
| Reconnection | Firmware auto-reconnects on WiFi drop; auto-restarts after 20s failure |

---

## 🧠 Firmware Internals (v3.0)

### Boot Sequence

```
Power On
    │
    ▼
Serial Init (115200 baud)
    │
    ▼
Buzzer + LED Self-Test (200ms beep/blink)
    │
    ▼
WiFi Connection (20s timeout, auto-restart on failure)
    │
    ▼
Phase 1: BURN-IN (120 seconds)
    │   • Heater stabilizes, impurities burned off
    │   • Heartbeats still sent (device shows ONLINE)
    │   • NO sensor data sent
    │   • Serial: countdown every 10 seconds
    │
    ▼
Phase 2: AUTO-CALIBRATION (30 seconds)
    │   • Takes 30 analog readings (1 per second)
    │   • Averages them to find cleanAirBaseline
    │   • Serial: shows each reading and final baseline
    │
    ▼
Phase 3: LIVE MONITORING (continuous)
        • Reads sensor every 1 second
        • Scales value relative to baseline
        • Sends to backend via HTTP POST
        • Controls local buzzer + LED
        • Serial: real-time debug output
```

### Timing Architecture

The firmware uses **non-blocking timing** via `millis()` to run multiple tasks concurrently:

| Task | Interval | Runs During |
|------|----------|-------------|
| Heartbeat | Every 2000ms | All phases (burn-in, calibration, live) |
| Sensor Read | Every 1000ms | Phase 2 (calibration) + Phase 3 (live) |
| Burn-in Check | Every 1000ms | Phase 1 only |

---

## 📊 Signal Processing Pipeline

### Raw ADC to Calibrated Value

```
              Raw ADC               Calibrated Value
              (0-4095)              (sent to backend)
                 │                        │
  Clean Air:   2500  ──────────────▶    200  [SAFE]
  Light Gas:   2800  ──────────────▶   1100  [WARNING]  
  Heavy Gas:   3100  ──────────────▶   2000  [CRITICAL]
  Max Gas:     3500  ──────────────▶   3200  [CRITICAL]
```

### The Scaling Formula

```
scaledValue = ((rawADC - cleanAirBaseline) × scaleFactor) + restingOutput
```

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `cleanAirBaseline` | Auto-detected (~2400-2600 typical) | The average ADC reading in clean air |
| `scaleFactor` | 3.0 | Amplifies small ADC changes into meaningful threshold crossings |
| `restingOutput` | 200 | The value sent to the backend when air is clean |

### Why Scale Factor = 3.0?

The MQ-2's **analog output change for household gas concentrations** is relatively small on the ESP32's 12-bit ADC:

- A matchstick flame might only cause a **+200 to +400** ADC change from baseline.
- Without scaling, a +400 change would send `200 + 400 = 600` — still "Safe" in the backend.
- With `scaleFactor = 3.0`, that same +400 change becomes `200 + 1200 = 1400` — approaching Warning.
- A stronger gas source (+600 delta) sends `200 + 1800 = 2000` — exactly at **Critical threshold**.

### Clamping

Values are clamped to `0 – 4095` to prevent:
- **Negative values** if the current reading is slightly below the baseline (normal sensor noise).
- **Overflow** if the gas concentration is extremely high.

---

## 🚨 Local Alert System

### Alert Behavior Matrix

| Condition | Buzzer | LED | Duration |
|-----------|--------|-----|----------|
| **Safe** (< 1500) | OFF | OFF | — |
| **Warning** (1500 – 1999) | Single pulse per reading cycle | Single blink per cycle | 150ms |
| **Critical** (≥ 2000, first time) | **Rapid beeping** (100ms on/off) | **Solid ON** | **5 seconds** |
| **Critical** (≥ 2000, ongoing) | Off (after initial alarm) | Solid ON | Until gas drops to Safe |
| **Return to Safe** | OFF | OFF | Alarm flag resets |

### Alarm State Machine

```
                    ┌──────────┐
                    │   SAFE   │ ◄──────────────────────┐
                    │ Buzzer:OFF│                        │
                    │ LED: OFF  │                        │
                    └─────┬────┘                        │
                          │                              │
                   value >= 1500                  value < 1500
                          │                              │
                    ┌─────▼────┐                        │
                    │ WARNING  │                        │
                    │Buzzer:Pulse                       │
                    │LED: Blink │                        │
                    └─────┬────┘                        │
                          │                              │
                   value >= 2000                        │
                          │                              │
                    ┌─────▼────┐                        │
            ┌──────│ CRITICAL │────────────────────────┘
            │      │(1st time)│
            │      └──────────┘
            │           │
            │    5-sec alarm blast
            │    (rapid beeping + LED)
            │           │
            │     ┌─────▼─────┐
            └────▶│ CRITICAL  │
                  │(ongoing)  │
                  │Buzzer: OFF│
                  │LED: ON    │
                  └───────────┘
```

---

## ⚠️ Common Hardware Issues

### 1. High Resting Values (2000+)

**Symptom:** Clean air reads 2000+ on the ESP32, never goes below Warning.

**Cause:** Normal behavior. The MQ-2 has a high inherent baseline resistance that maps to a midrange ADC value on the ESP32's 12-bit, 3.3V ADC.

**Solution:** SmartG's **auto-calibration** handles this automatically. If you want manual control, turn the potentiometer counter-clockwise to lower the baseline.

### 2. Burn-in Spike (Values Jump to 3800+ on Power-On)

**Symptom:** First 30–120 seconds after power-on show massive gas values that slowly decay.

**Cause:** Moisture and contaminants accumulated on the cold SnO₂ surface are burned off by the heater.

**Solution:** SmartG's **2-minute burn-in phase** completely suppresses this. No data is sent during burn-in.

### 3. Buzzer Doesn't Sound

**Symptom:** LED works but buzzer is silent, or vice versa.

**Possible Causes:**
- Wrong GPIO pin (check `buzzerPin` and `ledPin` match your wiring).
- Buzzer polarity reversed (active buzzers have a (+) mark).
- Passive buzzer used (requires PWM tone; SmartG assumes an active buzzer with simple HIGH/LOW).
- Insufficient current (try powering the buzzer from 5V via a transistor/MOSFET if it's current-hungry).

### 4. Sensor Doesn't Detect Matchstick

**Symptom:** Bringing a lit or extinguished matchstick near the sensor produces no change in readings.

**Possible Causes:**
- Matchstick too far away. **Hold it within 1–2 cm** of the metal mesh cap.
- The sensor hasn't finished warming up. Wait for Phase 3 (Live Monitoring) on the Serial Monitor.
- The **A0 pin is not connected** (check the jumper wire from MQ-2 A0 to ESP32 GPIO 34).
- Wrong GPIO pin configured (must be an **ADC1** pin: 32, 33, 34, 35, 36, or 39).

### 5. WiFi Connection Fails

**Symptom:** ESP32 keeps printing dots and eventually restarts.

**Possible Causes:**
- Wrong SSID or password in firmware.
- 5 GHz WiFi network (ESP32 only supports **2.4 GHz**).
- Too far from the WiFi router.
- Router's MAC filtering or maximum client limit reached.

---

## 📋 Hardware Specifications Summary

### MQ-2 Gas Sensor

| Parameter | Value |
|-----------|-------|
| Operating Voltage | 5V DC |
| Heater Power | ~800mW |
| Sensing Element | Tin Dioxide (SnO₂) |
| Heater Temperature | ~300°C |
| Detection Range | 200 – 5000 ppm |
| Warm-up Time | 24-48 hours (for R₀ calibration); 2 minutes (for operational use) |
| Analog Output | 0 – 3.3V (proportional to gas concentration) |
| Response Time | < 10 seconds |
| Recovery Time | ~30 seconds |
| Lifespan | ~5 years |

### ESP32 DevKit v1

| Parameter | Value |
|-----------|-------|
| Processor | Xtensa LX6 Dual-Core, 240 MHz |
| RAM | 520 KB SRAM |
| Flash | 4 MB |
| WiFi | 802.11 b/g/n, 2.4 GHz |
| Bluetooth | v4.2 BR/EDR + BLE |
| ADC | 12-bit, 18 channels |
| GPIO Pins | 34 (of which 25 are usable) |
| Operating Voltage | 3.3V (5V via USB input) |
| Current Draw | ~80mA (WiFi active), ~250mA (WiFi transmit peak) |

### Total System Power Budget

| Component | Current Draw |
|-----------|-------------|
| ESP32 (WiFi active) | ~80 mA |
| MQ-2 Heater | ~150 mA |
| Active Buzzer (when ON) | ~30 mA |
| Red LED (when ON) | ~15 mA |
| **Total (idle)** | **~230 mA @ 5V** |
| **Total (alarm active)** | **~275 mA @ 5V** |

---

<p align="center">
  <b>SmartG Hardware</b> — Sensing danger at 300°C, alerting you in milliseconds. 🔥🛡️
</p>
