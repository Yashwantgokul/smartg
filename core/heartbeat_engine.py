import time
import threading
from datetime import datetime, timedelta
from flask import current_app

def offline_detection_loop(app):
    with app.app_context():
        from models import db, Device, Incident
        
        while True:
            try:
                # 5 second threshold as per SRS
                threshold = datetime.now() - timedelta(seconds=5)
                
                # SQLAlchemy in background threads may cache queries. Expire all to get real-time info.
                db.session.expire_all()
                
                # Fetch ALL online devices, completely bypassing MySQL's internal timezone dialect logic.
                online_devices = Device.query.filter_by(status='ONLINE').all()
                
                offline_devices = []
                for device in online_devices:
                    if device.last_seen and device.last_seen < threshold:
                        offline_devices.append(device)
                
                for device in offline_devices:
                    device.status = 'OFFLINE'
                    print(f"[HEARTBEAT] Device {device.device_id} went OFFLINE.")
                    
                    # Log if it happened during an active incident
                    active_incident = Incident.query.filter_by(device_id=device.device_id, end_time=None).first()
                    if active_incident:
                        print(f"[WARNING] Device {device.device_id} disconnected during active incident #{active_incident.incident_id}")
                
                if offline_devices:
                    db.session.commit()
                else:
                    # Explicitly release transaction to avoid MySQL repeatable-read caching
                    db.session.commit()
                    
            except Exception as e:
                print(f"[HEARTBEAT ENGINE ERROR] {e}")
                
            # Run this check every 2 seconds
            time.sleep(2)

def start_heartbeat_engine(app):
    thread = threading.Thread(target=offline_detection_loop, args=(app,), daemon=True)
    thread.start()
    print("Offline Detection Engine started.")
