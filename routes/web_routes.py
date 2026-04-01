import os
from flask import Blueprint, render_template
from models import Incident, Device, SensorReading

web_bp = Blueprint('web', __name__)

@web_bp.route('/')
def dashboard():
    return render_template('dashboard.html')

@web_bp.route('/map')
def device_map():
    devices = Device.query.all()
    api_key = os.environ.get('GOOGLE_MAPS_API_KEY', '')
    return render_template('map.html', devices=devices, google_maps_api_key=api_key)

@web_bp.route('/logs')
def sensor_logs():
    readings = SensorReading.query.order_by(SensorReading.timestamp.desc()).limit(100).all()
    return render_template('logs.html', readings=readings)

@web_bp.route('/incidents')
def incident_logs():
    incidents = Incident.query.order_by(Incident.start_time.desc()).all()
    return render_template('incidents.html', incidents=incidents)

@web_bp.route('/playback/<int:incident_id>')
def incident_playback(incident_id):
    return render_template('incident_playback.html', incident_id=incident_id)

@web_bp.route('/verify/incident/<int:incident_id>')
def verify_incident(incident_id):
    incident = Incident.query.get(incident_id)
    if not incident:
        return "Incident not found", 404
    return render_template('verify.html', incident=incident)

@web_bp.route('/contacts')
def contacts_page():
    from models import db, PhoneContact
    contacts = PhoneContact.query.all()
    
    # Auto-initialize the default owner contact if db is empty
    if not contacts:
        # Default user as requested
        owner = PhoneContact(
            name="Yashwant Gokul P", 
            phone_number="+918248059760", 
            role="Owner"
        )
        db.session.add(owner)
        db.session.commit()
        contacts = [owner]
        
    return render_template('contacts.html', contacts=contacts)
