import os
from app import create_app
from models import db, Device, TelegramContact
from datetime import datetime

app = create_app()

with app.app_context():
    # Ensure tables exist
    db.create_all()
    
    # Check if mock device 'SG01' exists
    device = Device.query.get("SG01")
    if not device:
        device = Device(
            device_id="SG01",
            device_name="Kitchen Detector",
            location_name="Jones Sigiriya Apartments",
            address="D6K, Jones Sigiriya, Maxworth Nagar, Pallikaranai, Chennai, Tamil Nadu 600100",
            latitude=12.942714,
            longitude=80.2006724,
            status="ONLINE",
            install_time=datetime.utcnow()
        )
        db.session.add(device)
        print("Added mock device: SG01 (Kitchen Detector)")
    else:
        print("Mock device SG01 already exists.")
        
    chat_id = os.environ.get('TELEGRAM_CHAT_ID', '8483742998')
    # Check if we have a mock Telegram Contact
    contact = TelegramContact.query.first()
    if not contact:
        contact = TelegramContact(
            contact_name="Emergency Response",
            telegram_id=chat_id,
            role="Emergency Contact"
        )
        db.session.add(contact)
        print("Added mock Telegram contact.")
    else:
        contact.telegram_id = chat_id
        print("Updated existing Telegram contact with real Chat ID.")

    db.session.commit()
    print("\nMock data setup complete. You can now run the simulation!")
