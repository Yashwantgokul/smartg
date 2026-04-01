import time
import requests
import sys
from datetime import datetime, timedelta

SERVER_URL = "http://localhost:5000/api/sensor-data"
DEVICE_ID = "SG01" # Matches the schema.sql dummy device

def send_reading(gas_value, time_offset_sec=0):
    timestamp = (datetime.now() + timedelta(seconds=time_offset_sec)).strftime('%Y-%m-%d %H:%M:%S')
    payload = {
        "device_id": DEVICE_ID,
        "gas_value": gas_value,
        "timestamp": timestamp,
        "lat": 12.942714,
        "lon": 80.2006724
    }
    
    try:
        # Send a heartbeat along with the fake reading so the Dashboard UI doesn't mark it OFFLINE
        requests.post(SERVER_URL.replace('sensor-data', 'heartbeat'), json={"device_id": DEVICE_ID}, timeout=2)
        
        # Give the server up to 30 seconds to respond, since Twilio and Telegram API calls take a few seconds!
        response = requests.post(SERVER_URL, json=payload, timeout=30)
        try:
            print(f"[{timestamp}] Sent {gas_value} ppm -> Response: {response.json()}")
        except Exception:
            print(f"[{timestamp}] Sent {gas_value} ppm -> Server responded with code {response.status_code}")
    except requests.exceptions.ReadTimeout:
        print(f"[{timestamp}] Sent {gas_value} ppm -> Server is busy (Twilio call in progress). Continuing...")
    except requests.exceptions.ConnectionError:
        print(f"Failed to connect to {SERVER_URL}. Is the Flask server running?")

def simulate_incident():
    print("--- Starting SmartG Gas Leak Simulation ---")
    print("Note: Heartbeats are no longer sent from this script. Run 'python heartbeat.py' simultaneously to keep the device ONLINE.")
    
    # Phase 1: Safe operation
    print("\nPhase 1: Safe Operation")
    send_reading(120, 0)
    time.sleep(2)
    send_reading(140, 2)
    time.sleep(2)
    
    # Phase 2: Gas Leak Warning (>1500ppm)
    print("\nPhase 2: Gas Leak Warning (>1500ppm)")
    send_reading(1550, 4)
    time.sleep(2)
    send_reading(1600, 6)
    time.sleep(2)
    
    # Phase 3: Critical Level (Telegram Alert and Twilio Call should trigger)
    print("\nPhase 3: Critical Gas Leak (>2000ppm - Alert & Call triggers!)")
    send_reading(2010, 8)
    time.sleep(2)
    send_reading(2520, 10)  # Peak gas value
    time.sleep(2)
    
    # Phase 4: Ventilation and clearance (decreasing gas)
    print("\nPhase 4: Ventilation (Gas decreasing)")
    send_reading(380, 12)
    time.sleep(2)
    send_reading(250, 14)
    time.sleep(2)
    
    # Phase 5: Return to Safe (Incident Closes & Report Generates)
    print("\nPhase 5: Safe level reached (Incident closed, report should generate)")
    send_reading(180, 16)
    time.sleep(2)
    send_reading(90, 18)
    
    print("\n--- Sensor Simulation Complete ---")
    print("Gas leak resolved. Device should still be ONLINE if heartbeat.py is running in another terminal.")
    sys.exit(0)

if __name__ == "__main__":
    try:
        simulate_incident()
    except KeyboardInterrupt:
        print("\n\n[!] Simulation stopped by user.")
        sys.exit(0)
