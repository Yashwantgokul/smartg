import requests
from flask import current_app
from models import db, TelegramContact, Alert, Incident, Device

def send_telegram_alert(incident_id, device_id, peak_gas_value):
    incident = Incident.query.get(incident_id)
    device = Device.query.get(device_id)
    if not device or not incident:
        return
        
    contacts = TelegramContact.query.all()
    token = current_app.config.get('TELEGRAM_BOT_TOKEN')
    
    # Format according to SRS
    message = (
        f"🚨 SmartG Gas Leak Detected\n\n"
        f"Device: {device.device_name}\n"
        f"Location: {device.address}\n\n"
        f"Gas Level: {peak_gas_value} ppm\n\n"
        f"Map:\nhttps://maps.app.goo.gl/ztNJnGvypqmcpTpy7?g_st=aw"
    )
    
    for contact in contacts:
        alert = Alert(
            incident_id=incident_id,
            recipient=contact.contact_name,
            method='Telegram',
            status='PENDING'
        )
        db.session.add(alert)
        db.session.commit()
        
        status = 'FAILED'
        if token and contact.telegram_id:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            payload = {
                "chat_id": contact.telegram_id,
                "text": message
            }
            try:
                response = requests.post(url, json=payload, timeout=5)
                if response.status_code == 200:
                    status = 'SENT'
            except Exception as e:
                print(f"Failed to send Telegram alert: {e}")
        else:
            # Stub logging for development
            print(f"[DEV MODE] Alert to {contact.contact_name} ({contact.role}):\n{message}")
            status = 'SENT'
            
        alert.status = status
        db.session.commit()
