from app import create_app
from models import Incident, Alert, TelegramContact

app = create_app()
with app.app_context():
    with open('db_logs.txt', 'w') as f:
        f.write("--- Contacts ---\n")
        contacts = TelegramContact.query.all()
        for c in contacts:
            f.write(f"Contact {c.contact_name}: {c.telegram_id}\n")
            
        f.write("\n--- Incidents ---\n")
        incidents = Incident.query.all()
        for i in incidents:
            f.write(f"Incident {i.incident_id} (Device {i.device_id}): Peak={i.peak_gas_value}, Start={i.start_time}, End={i.end_time}\n")
            
        f.write("\n--- Alerts ---\n")
        alerts = Alert.query.all()
        for a in alerts:
            f.write(f"Alert {a.alert_id} for Incident {a.incident_id}: Recipient={a.recipient}, Status={a.status}\n")
