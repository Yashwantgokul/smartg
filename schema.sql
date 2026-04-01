-- SmartG Gas Leak Detection System Local MySQL Database Schema
-- Database Configuration:
-- Host: localhost
-- User: root
-- Password: root
-- Database: smartg_db
-- Port: 3306

CREATE DATABASE IF NOT EXISTS smartg_db;
USE smartg_db;

-- 4. Devices Table
CREATE TABLE IF NOT EXISTS devices (
    device_id VARCHAR(50) PRIMARY KEY,
    device_name VARCHAR(100) NOT NULL,
    location_name VARCHAR(100) NOT NULL,
    address TEXT NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    install_time DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL
);

-- 6. Incidents Table
-- Created before sensor_readings to satisfy foreign key (nullable in sensor_readings but for consistency)
CREATE TABLE IF NOT EXISTS incidents (
    incident_id INT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(50) NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME,
    peak_gas_value INT NOT NULL,
    duration INT NOT NULL,
    ventilation_status VARCHAR(50) NOT NULL,
    clearance_estimate INT NOT NULL,
    report_path TEXT,
    report_hash VARCHAR(128),
    CONSTRAINT fk_incident_device FOREIGN KEY (device_id) REFERENCES devices(device_id)
);

-- 5. Sensor Readings Table
CREATE TABLE IF NOT EXISTS sensor_readings (
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(50) NOT NULL,
    gas_value INT NOT NULL,
    timestamp DATETIME NOT NULL,
    incident_id INT,
    CONSTRAINT fk_sensor_device FOREIGN KEY (device_id) REFERENCES devices(device_id),
    CONSTRAINT fk_sensor_incident FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
);

-- 7. Alerts Table
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INT AUTO_INCREMENT PRIMARY KEY,
    incident_id INT NOT NULL,
    recipient VARCHAR(100) NOT NULL,
    method VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    sent_time DATETIME NOT NULL,
    CONSTRAINT fk_alert_incident FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
);

-- 8. Telegram Contacts Table
CREATE TABLE IF NOT EXISTS telegram_contacts (
    contact_id INT AUTO_INCREMENT PRIMARY KEY,
    contact_name VARCHAR(100) NOT NULL,
    telegram_id VARCHAR(50) NOT NULL,
    role VARCHAR(50) NOT NULL
);

-- Example Data Insertions (Optional)
/*
INSERT INTO devices (device_id, device_name, location_name, address, latitude, longitude, install_time, status)
VALUES ('SG01', 'Kitchen Detector', 'Kitchen', 'Flat 402 Green Apartments', 13.0827, 80.2707, NOW(), 'ONLINE');

INSERT INTO incidents (incident_id, device_id, start_time, end_time, peak_gas_value, duration, ventilation_status, clearance_estimate, report_path, report_hash)
VALUES (21, 'SG01', NOW() - INTERVAL 1 HOUR, NOW(), 400, 3600, 'VENTILATED', 5, '/reports/inc_21.pdf', 'hash_value_here');

INSERT INTO sensor_readings (device_id, gas_value, timestamp, incident_id)
VALUES ('SG01', 320, '2026-03-07 11:23:05', 21);

INSERT INTO alerts (incident_id, recipient, method, status, sent_time)
VALUES (21, 'Police', 'Telegram', 'SENT', NOW());

INSERT INTO telegram_contacts (contact_name, telegram_id, role)
VALUES ('Police', '123456789', 'Emergency Contact');
*/
