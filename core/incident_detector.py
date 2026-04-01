from datetime import datetime
from flask import current_app
from models import db, Incident, SensorReading, Alert

def process_reading(device_id, gas_value, timestamp_str=None):
    if timestamp_str:
        try:
            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            timestamp = datetime.utcnow()
    else:
        timestamp = datetime.utcnow()
        
    active_incident = Incident.query.filter_by(device_id=device_id, end_time=None).first()
    
    reading = SensorReading(
        device_id=device_id, 
        gas_value=gas_value, 
        timestamp=timestamp,
        incident_id=active_incident.incident_id if active_incident else None
    )
    db.session.add(reading)
    db.session.flush() # flush to get reading_id if needed
    
    warning_thresh = current_app.config.get('GAS_WARNING_THRESHOLD', 1500)
    critical_thresh = current_app.config.get('GAS_CRITICAL_THRESHOLD', 2000)
    safe_thresh = current_app.config.get('GAS_SAFE_THRESHOLD', 1400)
    
    if gas_value >= warning_thresh or (active_incident and gas_value > safe_thresh):
        if not active_incident:
            # Create new incident
            active_incident = Incident(
                device_id=device_id,
                start_time=timestamp,
                peak_gas_value=gas_value,
                duration=0,
                ventilation_status='Unknown',
                clearance_estimate=0
            )
            db.session.add(active_incident)
            db.session.flush() # get incident_id
            
            # Update reading
            reading.incident_id = active_incident.incident_id
            db.session.commit()
        else:
            if gas_value > active_incident.peak_gas_value:
                active_incident.peak_gas_value = gas_value
                
            # Trigger alert for critical
            if gas_value >= critical_thresh:
                existing_alerts = Alert.query.filter_by(incident_id=active_incident.incident_id).count()
                if existing_alerts == 0:
                    # Send Telegram Alert
                    try:
                        from core.telegram_alert import send_telegram_alert
                        send_telegram_alert(active_incident.incident_id, device_id, gas_value)
                    except Exception as e:
                        print(f"[!] Telegram alert failed: {e}")
                    
                    # Trigger Phone Calls to Emergency Contacts
                    try:
                        from core.twilio_service import trigger_emergency_call
                        from models import PhoneContact, Device
                        device = Device.query.get(device_id)
                        contacts = PhoneContact.query.all()
                        
                        for contact in contacts:
                            success = trigger_emergency_call(device.device_name, device.location_name, device.address, contact.phone_number)
                            # Log the Voice Call Alert
                            call_alert = Alert(
                                incident_id=active_incident.incident_id,
                                recipient=contact.phone_number,
                                method='Voice Call',
                                status='Sent' if success else 'Failed'
                            )
                            db.session.add(call_alert)
                            print(f"[Twilio] Call to {contact.phone_number}: {'Sent' if success else 'Failed'}")
                    except Exception as e:
                        print(f"[!] Twilio voice call failed: {e}")
                        
            db.session.commit()
            
        update_analytics(active_incident.incident_id)
            
    else:
        # Gas is safe. Close incident if active
        if active_incident:
            active_incident.end_time = timestamp
            active_incident.duration = int((active_incident.end_time - active_incident.start_time).total_seconds())
            db.session.commit()
            
            # Generate report inline
            try:
                from core.report_generator import generate_incident_report
                generate_incident_report(active_incident.incident_id)
            except Exception as e:
                print(f"Failed to generate report on incident close: {e}")
            
        db.session.commit()

    return {"status": "success", "incident_id": active_incident.incident_id if active_incident else None}

def update_analytics(incident_id):
    incident = Incident.query.get(incident_id)
    if not incident: return
    
    recent_readings = SensorReading.query.filter_by(incident_id=incident_id).order_by(SensorReading.timestamp.desc()).limit(5).all()
    if len(recent_readings) < 2: return
    
    recent_readings.reverse()
    
    first = recent_readings[0]
    last = recent_readings[-1]
    
    gas_diff = last.gas_value - first.gas_value
    time_diff = (last.timestamp - first.timestamp).total_seconds()
    
    if time_diff <= 0: return
    
    decay_rate = -gas_diff / time_diff # positive decay means gas is decreasing
    
    if decay_rate > 2:
        incident.ventilation_status = "Strong ventilation detected"
    elif decay_rate > 0:
        incident.ventilation_status = "Possible airflow detected"
    elif gas_diff > 10:
        incident.ventilation_status = "Poor ventilation (Gas increasing)"
    else:
        incident.ventilation_status = "Air mixing / Stable"
        
    safe_level = current_app.config.get('GAS_WARNING_THRESHOLD', 200)
    if last.gas_value > safe_level and decay_rate > 0:
        remaining_gas = last.gas_value - safe_level
        incident.clearance_estimate = int(remaining_gas / decay_rate)
    else:
        incident.clearance_estimate = 0
        
    db.session.commit()
