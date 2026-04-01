# 🔥 SmartG — Intelligent Gas Leak & Fire Detection System

**SmartG** is an IoT-based gas leak and fire detection system that combines an ESP32 microcontroller with an MQ-2 gas sensor and a full-stack web application to provide **real-time monitoring**, **automated emergency alerts**, and **incident forensics**.

> Built with Flask (Python), MySQL, ESP32 (Arduino C++), Twilio Voice API, Telegram Bot API, and Google Maps.

---

## 📑 Table of Contents

- [System Overview](#-system-overview)
- [Architecture](#-architecture)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Database Schema](#-database-schema)
- [API Endpoints](#-api-endpoints)
- [Web Pages](#-web-pages)
- [Core Modules](#-core-modules)
- [ESP32 Firmware](#-esp32-firmware)
- [Setup & Installation](#-setup--installation)
- [Configuration](#-configuration)
- [Running the Application](#-running-the-application)
- [Testing & Simulation](#-testing--simulation)
- [Security Considerations](#-security-considerations)

---

## 🧠 System Overview

SmartG operates as a **closed-loop safety system** where:

1. The **ESP32 + MQ-2 sensor** continuously reads gas concentration levels.
2. Sensor data is transmitted over WiFi to a **Flask backend server** every second.
3. The backend **processes each reading** against configurable thresholds:
   - `< 1400` → ✅ **Safe**
   - `≥ 1500` → ⚠️ **Warning** (Incident created)
   - `≥ 2000` → 🚨 **Critical** (Telegram alerts + Emergency voice calls triggered)
4. When gas levels return to safe, the **incident is automatically closed** and a **PDF report** is generated with sensor logs, graphs, and SHA-256 integrity hash.
5. A **heartbeat monitoring engine** tracks if devices go offline (5-second timeout).

---

## 🏗 Architecture

```
┌─────────────────────┐         WiFi / HTTP POST          ┌──────────────────────────┐
│                     │  ──── /api/sensor-data ────────▶   │                          │
│  ESP32 + MQ-2       │  ──── /api/heartbeat  ────────▶   │   Flask Backend Server   │
│  (Firmware v3.0)    │                                    │   (app.py on port 5000)  │
│                     │                                    │                          │
│  • Auto-Calibration │                                    │  ┌────────────────────┐  │
│  • Burn-in Phase    │                                    │  │ Incident Detector  │  │
│  • Local Buzzer/LED │                                    │  │ Heartbeat Engine   │  │
└─────────────────────┘                                    │  │ Report Generator   │  │
                                                           │  └────────────────────┘  │
                                                           │           │               │
                                                           │     ┌─────┴──────┐       │
                                                           │     │  MySQL DB  │       │
                                                           │     │ (smartg_db)│       │
                                                           │     └────────────┘       │
                                                           │           │               │
                                                           │    ┌──────┴───────┐      │
                                                           │    ▼              ▼      │
                                                           │  Telegram     Twilio     │
                                                           │  Bot API     Voice API   │
                                                           └──────────────────────────┘
                                                                       │
                                                              ┌────────┴────────┐
                                                              ▼                 ▼
                                                        📱 Telegram       📞 Voice Call
                                                        Alert Message    to Emergency
                                                                         Contacts
```

---

## ✨ Features

### Real-Time Monitoring
- **Live Dashboard** with device status cards, real-time gas levels, and active incident tracking.
- **Gas level classification** — Safe / Warning / Critical with color-coded UI.
- **Auto-refreshing dashboard** that polls the backend every few seconds.

### Automated Emergency Response
- **Telegram Bot Alerts** — Instant message with device name, location, address, gas level, and Google Maps link.
- **Twilio Voice Calls** — Automated emergency phone calls to all registered contacts with TwiML voice prompts.
- **One alert per incident** — Prevents spam; alerts fire only once per new incident.

### Incident Forensics & Reporting
- **Automatic incident lifecycle** — Incidents are created when gas crosses Warning, and closed when it returns to Safe.
- **PDF Report Generation** — Each closed incident produces a detailed PDF containing:
  - Incident metadata (device, location, duration, peak gas value).
  - Black & white gas level timeline graph (matplotlib).
  - Full sensor reading log table with timestamps.
- **SHA-256 Integrity Hash** — Each report is hashed for tamper-proof verification.
- **Incident Playback** — Replay any past incident's gas readings as a live-animated chart.

### Device Health Monitoring
- **Heartbeat System** — ESP32 sends a heartbeat every 2 seconds.
- **Offline Detection Engine** — Background thread checks for stale heartbeats (5-second threshold) and marks devices as OFFLINE.
- **Dashboard Alerts** — Visual popup when a device goes offline, especially during active incidents.

### Smart Analytics
- **Ventilation Detection** — Analyzes the rate of gas decay to determine if ventilation is present.
- **Clearance Estimation** — Estimates how many seconds until gas levels return to safe based on current decay rate.

### ESP32 Firmware (v3.0)
- **3-Phase Startup** — Burn-in (2 min) → Auto-Calibration (30 sec) → Live Monitoring.
- **Dynamic Baseline Calibration** — Automatically finds clean air baseline at every boot, no manual potentiometer tuning needed.
- **Local Buzzer & LED** — 5-second alarm blast with rapid beeping on first Critical crossing. LED stays solid during critical events.
- **WiFi Auto-Reconnect** — Automatically attempts reconnection if WiFi drops.

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Microcontroller** | ESP32 DevKit v1 |
| **Gas Sensor** | MQ-2 (Metal Oxide Semiconductor) |
| **Backend Framework** | Flask 3.0 (Python) |
| **Database** | MySQL 8.0 (via PyMySQL) |
| **ORM** | Flask-SQLAlchemy 3.1 |
| **PDF Reports** | ReportLab 4.0 + Matplotlib 3.8 |
| **Voice Calls** | Twilio Voice API |
| **Messaging** | Telegram Bot API |
| **Maps** | Google Maps JavaScript API |
| **Frontend** | HTML5 / CSS3 / Vanilla JavaScript |
| **Device Firmware** | Arduino C++ (ESP32 Arduino Core) |

---

## 📁 Project Structure

```
mdpsite/
│
├── app.py                          # Flask application factory & entry point
├── config.py                       # Application configuration & gas thresholds
├── models.py                       # SQLAlchemy database models (6 tables)
├── schema.sql                      # Raw MySQL schema for manual DB setup
├── requirements.txt                # Python dependencies
├── apis.env                        # Environment variables (API keys & tokens)
├── init_db.py                      # Database initialization script
├── migrate_db.py                   # Database migration helper
├── setup_mock.py                   # Mock data seeder for testing
├── check_db.py                     # Database connection checker
│
├── core/                           # Core business logic modules
│   ├── __init__.py
│   ├── incident_detector.py        # Gas reading processor & incident lifecycle
│   ├── heartbeat_engine.py         # Background offline detection thread
│   ├── telegram_alert.py           # Telegram Bot message sender
│   ├── twilio_service.py           # Twilio Voice call trigger
│   └── report_generator.py         # PDF report generator with graphs
│
├── routes/                         # Flask route blueprints
│   ├── api_routes.py               # REST API endpoints (sensor-data, heartbeat, etc.)
│   └── web_routes.py               # Web page routes (dashboard, map, logs, etc.)
│
├── templates/                      # Jinja2 HTML templates
│   ├── base.html                   # Base layout template
│   ├── dashboard.html              # Main monitoring dashboard
│   ├── map.html                    # Google Maps device location view
│   ├── logs.html                   # Sensor reading logs table
│   ├── incidents.html              # Incident history table
│   ├── incident_playback.html      # Animated incident replay chart
│   ├── contacts.html               # Emergency contacts management
│   └── verify.html                 # Report SHA-256 verification page
│
├── static/
│   └── style.css                   # Global stylesheet
│
├── reports/                        # Auto-generated PDF incident reports
│
├── esp32_firmware/
│   └── esp32_firmware.ino          # ESP32 Arduino firmware (v3.0)
│
├── test_simulation.py              # Gas leak simulation script (for testing)
├── test_call.py                    # Twilio voice call test script
└── heartbeat.py                    # Standalone heartbeat sender script
```

---

## 🗄 Database Schema

The system uses a **MySQL** database (`smartg_db`) with the following tables:

### Entity Relationship

```
devices ──┬──< sensor_readings
           │
           └──< incidents ──< alerts
                    │
telegram_contacts   │
phone_contacts      │
```

### Tables

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `devices` | Registered IoT devices | `device_id` (PK), `device_name`, `location_name`, `address`, `latitude`, `longitude`, `status`, `last_seen` |
| `sensor_readings` | Raw gas sensor data log | `reading_id` (PK), `device_id` (FK), `gas_value`, `timestamp`, `incident_id` (FK, nullable) |
| `incidents` | Gas leak incident records | `incident_id` (PK), `device_id` (FK), `start_time`, `end_time`, `peak_gas_value`, `duration`, `ventilation_status`, `clearance_estimate`, `report_path`, `report_hash` |
| `alerts` | Sent alert log | `alert_id` (PK), `incident_id` (FK), `recipient`, `method` (Telegram/Voice Call), `status` (Sent/Failed) |
| `telegram_contacts` | Telegram alert recipients | `contact_id` (PK), `contact_name`, `telegram_id`, `role` |
| `phone_contacts` | Voice call recipients | `contact_id` (PK), `name`, `phone_number`, `role` |

---

## 🔌 API Endpoints

All API routes are prefixed with `/api`.

### `POST /api/sensor-data`

Receives a gas sensor reading from the ESP32 and processes it through the incident detection engine.

**Request Body:**
```json
{
  "device_id": "SG01",
  "gas_value": 2150
}
```

**Response:**
```json
{
  "status": "success",
  "incident_id": 15
}
```

**Internal Logic:**
1. Saves the reading to `sensor_readings` table.
2. Checks against thresholds (Safe: 1400, Warning: 1500, Critical: 2000).
3. Creates/updates/closes incidents as needed.
4. Triggers Telegram + Twilio alerts on first Critical reading per incident.
5. Updates ventilation analytics and clearance estimates.

---

### `POST /api/heartbeat`

Registers a device heartbeat to track online/offline status.

**Request Body:**
```json
{
  "device_id": "SG01"
}
```

**Response:**
```json
{
  "status": "heartbeat_registered"
}
```

---

### `GET /api/dashboard/status`

Returns the full dashboard state including all device statuses, recent alerts, and active incidents.

**Response:**
```json
{
  "devices": [
    {
      "device_id": "SG01",
      "device_name": "Kitchen Detector",
      "location": "Kitchen",
      "status": "ONLINE",
      "last_seen": "2026-03-10 23:00:05",
      "gas_level": 200,
      "lat": 13.0827,
      "lon": 80.2707
    }
  ],
  "recent_alerts": [...],
  "active_incidents": [...]
}
```

---

### `GET /api/playback/<incident_id>`

Returns all sensor readings for a specific incident, used for the incident replay animation.

**Response:**
```json
{
  "incident_id": 15,
  "data": [
    {"gas_value": 1600, "timestamp": "2026-03-10 16:33:14"},
    {"gas_value": 2100, "timestamp": "2026-03-10 16:33:15"}
  ]
}
```

---

## 🌐 Web Pages

| Route | Page | Description |
|-------|------|-------------|
| `/` | **Dashboard** | Main monitoring view with live device cards, gas levels, active incidents, and alert feed |
| `/map` | **Device Map** | Google Maps view showing all device locations with status markers |
| `/logs` | **Sensor Logs** | Table of the last 100 sensor readings across all devices |
| `/incidents` | **Incident History** | Chronological list of all incidents with peak values and durations |
| `/playback/<id>` | **Incident Playback** | Animated chart replaying gas level changes during a specific incident |
| `/contacts` | **Emergency Contacts** | Manage phone numbers for Twilio emergency voice calls |
| `/verify/incident/<id>` | **Report Verification** | Verify a PDF report's SHA-256 hash for tamper-proof integrity checking |

---

## ⚙️ Core Modules

### `core/incident_detector.py` — Incident Detection Engine

The brain of the system. Every sensor reading flows through `process_reading()`:

```
Reading Received
    │
    ├── gas_value >= 1500 (Warning)?
    │       ├── No active incident? → CREATE new incident
    │       └── Active incident?
    │               ├── Update peak value
    │               └── gas_value >= 2000 (Critical)?
    │                       └── No alerts sent yet?
    │                               ├── Send Telegram alert
    │                               └── Trigger Twilio voice calls
    │
    └── gas_value < 1400 (Safe)?
            └── Active incident exists?
                    ├── Close incident (set end_time)
                    └── Generate PDF report
```

### `core/heartbeat_engine.py` — Offline Detection

A background daemon thread that runs every 2 seconds:
- Queries all `ONLINE` devices.
- If `last_seen` is older than **5 seconds**, marks the device as `OFFLINE`.
- Logs warnings if a device disconnects during an active incident.

### `core/telegram_alert.py` — Telegram Alerts

Sends emergency messages via the Telegram Bot API to all registered contacts. Message format includes device name, address, gas level, and a Google Maps link.

### `core/twilio_service.py` — Emergency Voice Calls

Triggers automated phone calls using Twilio's Voice API with TwiML. The call:
1. Prompts the recipient to press a key to hear the alert.
2. Reads the emergency message twice.
3. Logs the call status (Sent/Failed) in the `alerts` table.

### `core/report_generator.py` — PDF Report Generator

Generates professional incident reports using ReportLab:
- Black & white gas level timeline graph (matplotlib, print-optimized).
- Full sensor reading log table with pagination.
- SHA-256 hash for tamper-proof verification.
- Reports are saved to the `reports/` directory.

---

## 🔧 ESP32 Firmware (v3.0)

The firmware (`esp32_firmware/esp32_firmware.ino`) handles the hardware side with a 3-phase startup:

| Phase | Duration | Action |
|-------|----------|--------|
| **1. Burn-in** | 2 minutes | MQ-2 heater stabilizes. No data sent to backend. |
| **2. Auto-Calibration** | 30 seconds | Samples 30 clean-air readings and averages them to establish the baseline ADC value. |
| **3. Live Monitoring** | Continuous | Reads sensor, scales relative to baseline, sends calibrated value to backend every 1s. |

### Scaling Formula
```
scaledValue = ((rawADC - cleanAirBaseline) × 3.0) + 200
```
- Clean air → ~200 (Safe)
- Matchstick → ~1100–1500 (Warning)
- Real gas leak → ~2000+ (Critical)

### Local Alerts
- **GPIO 25** → Buzzer (5-second rapid alarm on first Critical crossing)
- **GPIO 26** → Red LED (solid ON during Critical state)
- Alarm resets when gas returns to Safe levels.

### Pin Configuration
| Pin | Component |
|-----|-----------|
| GPIO 34 | MQ-2 Analog Output (A0) |
| GPIO 25 | Buzzer (+) |
| GPIO 26 | Red LED (+) via 220Ω resistor |

---

## 🚀 Setup & Installation

### Prerequisites

- **Python 3.10+**
- **MySQL 8.0+** (running locally)
- **Arduino IDE** (for ESP32 firmware upload)
- **ESP32 DevKit v1** with MQ-2 sensor module

### 1. Clone & Install Dependencies

```bash
cd mdpsite
pip install -r requirements.txt
```

Additionally, install the Twilio SDK and dotenv loader:
```bash
pip install twilio python-dotenv
```

### 2. Create the MySQL Database

```bash
mysql -u root -p < schema.sql
```

Or manually:
```sql
CREATE DATABASE smartg_db;
```
The application will auto-create tables from `models.py` on first run via `db.create_all()`.

### 3. Register a Device

Insert a device record into the database:
```sql
USE smartg_db;
INSERT INTO devices (device_id, device_name, location_name, address, latitude, longitude, install_time, status)
VALUES ('SG01', 'Kitchen Detector', 'Kitchen', 'Flat 402 Green Apartments', 13.0827, 80.2707, NOW(), 'ONLINE');
```

### 4. Flash ESP32 Firmware

1. Open `esp32_firmware/esp32_firmware.ino` in Arduino IDE.
2. Update the WiFi credentials (`ssid`, `password`).
3. Update `serverUrl` to your backend's IP address or Ngrok URL.
4. Select **Board: ESP32 Dev Module** and the correct COM port.
5. Upload and open Serial Monitor at **115200 baud**.

---

## 🔑 Configuration

### Environment Variables (`apis.env`)

| Variable | Description |
|----------|-------------|
| `GOOGLE_MAPS_API_KEY` | Google Maps JavaScript API key for the device map page |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot token (from @BotFather) |
| `TELEGRAM_CHAT_ID` | Default Telegram chat ID for notifications |
| `TWILIO_ACCOUNT_SID` | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token |
| `TWILIO_PHONE_NUMBER` | Twilio phone number (with country code, e.g., `+14344045723`) |

### Gas Thresholds (`config.py`)

| Threshold | Value | Meaning |
|-----------|-------|---------|
| `GAS_SAFE_THRESHOLD` | 1400 | Below this = Safe. Incidents are closed. |
| `GAS_WARNING_THRESHOLD` | 1500 | At or above = Warning. New incident is created. |
| `GAS_CRITICAL_THRESHOLD` | 2000 | At or above = Critical. Alerts and calls are triggered. |

---

## ▶️ Running the Application

### Start the Backend Server

```bash
python app.py
```

The server starts on `http://0.0.0.0:5000`. Access the dashboard at `http://localhost:5000/`.

### Expose via Ngrok (for remote ESP32)

If your ESP32 is not on the same local network:
```bash
ngrok http 5000
```
Update the ESP32 firmware's `serverUrl` with the Ngrok URL.

---

## 🧪 Testing & Simulation

### Simulate Gas Readings (Without Hardware)

```bash
python test_simulation.py
```
This script sends simulated sensor readings to the backend, allowing you to test the full incident lifecycle (creation → alerts → closure → report generation) without needing the physical ESP32.

### Test Twilio Voice Calls

```bash
python test_call.py
```
Makes a test emergency call to verify your Twilio configuration.

### Standalone Heartbeat Sender

```bash
python heartbeat.py
```
Sends periodic heartbeats for a device, useful for testing the offline detection engine independently.

---

## 🔒 Security Considerations

- **API Keys** are stored in `apis.env` and loaded via `python-dotenv`. This file should be added to `.gitignore`.
- **Report Integrity** — Each generated PDF report is hashed with SHA-256. The hash is stored in the database and can be verified via the `/verify/incident/<id>` page.
- **No Authentication** — The current development version does not implement user authentication. For production deployment, add authentication middleware to all routes and API endpoints.
- **HTTPS** — In production, serve the application behind a reverse proxy (e.g., Nginx) with SSL/TLS certificates.

---

## 📄 License

This project was developed as a **Minor Degree Project (MDP)**.

---

<p align="center">
  <b>SmartG</b> — Because safety should be smart. 🔥🛡️
</p>
