import time
import requests
import sys

# Change this to match the server URL
HEARTBEAT_URL = "http://localhost:5000/api/heartbeat"
DEVICE_ID = "SG01" # Matches the mock device

def run_heartbeat():
    print("--- SmartG Heartbeat Simulator ---")
    print(f"Pinging {HEARTBEAT_URL} every 2 seconds...")
    print("Press Ctrl+C to terminate this script and simulate a device OFFLINE (Power loss).")
    
    try:
        while True:
            try:
                # Send heartbeat
                response = requests.post(HEARTBEAT_URL, json={"device_id": DEVICE_ID})
                if response.status_code == 200:
                    print("[✓] Heartbeat acknowledged by server.")
                else:
                    print(f"[!] Server returned status code: {response.status_code}")
            except requests.exceptions.ConnectionError:
                print("[!] Failed to connect to server. Is Flask running?")
                
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\n\n[!] Heartbeat stopped by user. Device should go OFFLINE in 5 seconds.")
        sys.exit(0)

if __name__ == "__main__":
    run_heartbeat()
