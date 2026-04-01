from flask import Blueprint, jsonify, request
from core.incident_detector import process_reading
from models import Device, SensorReading, Incident, Alert, db
from sqlalchemy import desc
from datetime import datetime

api_bp = Blueprint('api', __name__)

@api_bp.route('/sensor-data', methods=['POST'])
def receive_sensor_data():
    data = request.get_json()
    if not data or 'device_id' not in data or 'gas_value' not in data:
        return jsonify({"error": "Missing device_id or gas_value"}), 400
        
    device_id = data['device_id']
    gas_value = data['gas_value']
    
    device = Device.query.get(device_id)
    if not device:
        return jsonify({"error": "Device not found"}), 404
        
    timestamp = data.get('timestamp')
    
    # Device heartbeat is handled exclusively by /api/heartbeat now
    # as per user requirements.
    
    result = process_reading(device_id, gas_value, timestamp)
    
    return jsonify(result), 200

@api_bp.route('/heartbeat', methods=['POST'])
def receive_heartbeat():
    data = request.get_json()
    if not data or 'device_id' not in data:
        return jsonify({"error": "Missing device_id"}), 400
        
    device = Device.query.get(data['device_id'])
    if not device:
        return jsonify({"error": "Device not found"}), 404
        
    device.last_seen = datetime.now()
    device.status = 'ONLINE'
    db.session.commit()
    
    return jsonify({"status": "heartbeat_registered"}), 200

@api_bp.route('/dashboard/status', methods=['GET'])
def get_dashboard_status():
    devices = Device.query.all()
    devices_data = []
    
    for d in devices:
        latest_reading = SensorReading.query.filter_by(device_id=d.device_id).order_by(desc(SensorReading.reading_id)).first()
        gas_level = latest_reading.gas_value if latest_reading else 0
        devices_data.append({
            "device_id": d.device_id,
            "device_name": d.device_name,
            "location": d.location_name,
            "status": d.status,
            "last_seen": d.last_seen.strftime('%Y-%m-%d %H:%M:%S') if d.last_seen else None,
            "gas_level": gas_level,
            "lat": d.latitude,
            "lon": d.longitude
        })
        
    recent_alerts = Alert.query.order_by(desc(Alert.sent_time)).limit(5).all()
    alerts_data = [{"id": a.alert_id, "recipient": a.recipient, "time": a.sent_time.strftime("%H:%M")} for a in recent_alerts]
    
    # Active incidents
    active_incidents = Incident.query.filter_by(end_time=None).all()
    incidents_data = [{"id": i.incident_id, "device": i.device_id, "peak": i.peak_gas_value} for i in active_incidents]
    
    return jsonify({
        "devices": devices_data,
        "recent_alerts": alerts_data,
        "active_incidents": incidents_data
    }), 200


@api_bp.route('/playback/<int:incident_id>', methods=['GET'])
def get_playback_data(incident_id):
    readings = SensorReading.query.filter_by(incident_id=incident_id).order_by(SensorReading.timestamp).all()
    data = []
    for r in readings:
        data.append({
            "gas_value": r.gas_value,
            "timestamp": r.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        })
    return jsonify({"incident_id": incident_id, "data": data}), 200
