#!/usr/bin/env python3
"""
Medical Patient Monitor Simulator
Simulates vital signs monitoring device with vulnerabilities for security testing
"""
import flask
from flask import Flask, request, jsonify, render_template_string
import threading
import time
import random
import json
import math
from datetime import datetime, timedelta
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from database.models import DatabaseManager
from protocols.hl7_handler import HL7Handler

app = Flask(__name__)

class PatientMonitor:
    def __init__(self, device_id="MON_001"):
        self.device_id = device_id
        self.status = "MONITORING"
        self.patient_id = "PAT_001"
        self.patient_name = "John Doe"
        
        # Vital Signs (with realistic baseline values)
        self.heart_rate = 72  # BPM
        self.systolic_bp = 120  # mmHg
        self.diastolic_bp = 80  # mmHg
        self.oxygen_saturation = 98  # %
        self.respiratory_rate = 16  # breaths/min
        self.temperature = 98.6  # °F
        self.ecg_rhythm = "NORMAL_SINUS"
        
        # Device status
        self.battery_level = random.randint(70, 100)
        self.lead_status = "CONNECTED"
        self.pulse_ox_status = "CONNECTED"
        self.bp_cuff_status = "CONNECTED"
        
        # Alarms and thresholds
        self.alarms = []
        self.alarm_limits = {
            "heart_rate_high": 100,
            "heart_rate_low": 60,
            "systolic_high": 140,
            "systolic_low": 90,
            "oxygen_low": 95,
            "temp_high": 100.4,
            "temp_low": 96.0
        }
        
        # Monitoring thread
        self.monitoring = True
        self.last_update = datetime.now()
        
        # Database and HL7
        self.db = DatabaseManager()
        self.hl7 = HL7Handler()
        
        # Register device
        self.db.register_device(
            self.device_id, 
            "patient_monitor", 
            "127.0.0.1", 
            8081,
            metadata={
                "patient_id": self.patient_id,
                "patient_name": self.patient_name
            }
        )
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self.continuous_monitoring)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()

    def simulate_realistic_vitals(self):
        """Simulate realistic vital sign fluctuations"""
        current_time = time.time()
        
        # Heart rate with slight variation and respiratory influence
        base_hr = 72
        hr_variation = math.sin(current_time / 30) * 5  # 5 BPM variation over 30 seconds
        respiratory_influence = math.sin(current_time / 4) * 2  # Respiratory sinus arrhythmia
        self.heart_rate = max(50, min(120, base_hr + hr_variation + respiratory_influence + random.uniform(-2, 2)))
        
        # Blood pressure with natural variation
        self.systolic_bp = max(90, min(160, 120 + random.uniform(-8, 8)))
        self.diastolic_bp = max(60, min(100, 80 + random.uniform(-5, 5)))
        
        # Oxygen saturation (normally very stable)
        self.oxygen_saturation = max(85, min(100, 98 + random.uniform(-1, 1)))
        
        # Respiratory rate
        self.respiratory_rate = max(12, min(25, 16 + random.uniform(-2, 2)))
        
        # Temperature (very stable normally)
        self.temperature = max(95.0, min(102.0, 98.6 + random.uniform(-0.3, 0.3)))
        
        # Battery drain simulation
        if random.random() < 0.001:  # 0.1% chance per update
            self.battery_level = max(0, self.battery_level - 1)

    def check_alarms(self):
        """Check vital signs against alarm thresholds"""
        new_alarms = []
        
        # Heart rate alarms
        if self.heart_rate > self.alarm_limits["heart_rate_high"]:
            new_alarms.append(f"HIGH HEART RATE: {self.heart_rate:.0f} BPM")
        elif self.heart_rate < self.alarm_limits["heart_rate_low"]:
            new_alarms.append(f"LOW HEART RATE: {self.heart_rate:.0f} BPM")
        
        # Blood pressure alarms
        if self.systolic_bp > self.alarm_limits["systolic_high"]:
            new_alarms.append(f"HIGH BLOOD PRESSURE: {self.systolic_bp:.0f}/{self.diastolic_bp:.0f} mmHg")
        elif self.systolic_bp < self.alarm_limits["systolic_low"]:
            new_alarms.append(f"LOW BLOOD PRESSURE: {self.systolic_bp:.0f}/{self.diastolic_bp:.0f} mmHg")
        
        # Oxygen saturation alarm
        if self.oxygen_saturation < self.alarm_limits["oxygen_low"]:
            new_alarms.append(f"LOW OXYGEN: {self.oxygen_saturation:.1f}%")
        
        # Temperature alarms
        if self.temperature > self.alarm_limits["temp_high"]:
            new_alarms.append(f"HIGH TEMPERATURE: {self.temperature:.1f}°F")
        elif self.temperature < self.alarm_limits["temp_low"]:
            new_alarms.append(f"LOW TEMPERATURE: {self.temperature:.1f}°F")
        
        # Battery alarm
        if self.battery_level < 20:
            new_alarms.append(f"LOW BATTERY: {self.battery_level}%")
        
        # Update alarms
        for alarm in new_alarms:
            if alarm not in self.alarms:
                self.alarms.append(alarm)
                self.db.log_event(self.device_id, "ALARM", alarm)
        
        # Remove old alarms if conditions improved
        self.alarms = [alarm for alarm in self.alarms if self.is_alarm_still_active(alarm)]

    def is_alarm_still_active(self, alarm):
        """Check if an alarm condition is still present"""
        if "HIGH HEART RATE" in alarm and self.heart_rate <= self.alarm_limits["heart_rate_high"]:
            return False
        if "LOW HEART RATE" in alarm and self.heart_rate >= self.alarm_limits["heart_rate_low"]:
            return False
        if "HIGH BLOOD PRESSURE" in alarm and self.systolic_bp <= self.alarm_limits["systolic_high"]:
            return False
        if "LOW BLOOD PRESSURE" in alarm and self.systolic_bp >= self.alarm_limits["systolic_low"]:
            return False
        if "LOW OXYGEN" in alarm and self.oxygen_saturation >= self.alarm_limits["oxygen_low"]:
            return False
        if "HIGH TEMPERATURE" in alarm and self.temperature <= self.alarm_limits["temp_high"]:
            return False
        if "LOW TEMPERATURE" in alarm and self.temperature >= self.alarm_limits["temp_low"]:
            return False
        if "LOW BATTERY" in alarm and self.battery_level >= 20:
            return False
        return True

    def continuous_monitoring(self):
        """Continuous monitoring and data logging"""
        while self.monitoring:
            try:
                self.simulate_realistic_vitals()
                self.check_alarms()
                
                # Log vitals to database
                vitals_data = {
                    "heart_rate": round(self.heart_rate, 1),
                    "blood_pressure": f"{round(self.systolic_bp)}/{round(self.diastolic_bp)}",
                    "oxygen_saturation": round(self.oxygen_saturation, 1),
                    "respiratory_rate": round(self.respiratory_rate, 1),
                    "temperature": round(self.temperature, 1),
                    "battery_level": self.battery_level
                }
                
                self.db.log_event(self.device_id, "VITALS_UPDATE", json.dumps(vitals_data))
                
                # Send HL7 message every 30 seconds
                if int(time.time()) % 30 == 0:
                    hl7_message = self.hl7.create_vitals_message(
                        self.device_id, 
                        self.patient_id, 
                        vitals_data
                    )
                    self.db.log_event(self.device_id, "HL7_SENT", hl7_message)
                
                self.last_update = datetime.now()
                time.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                time.sleep(5)

    def get_status(self):
        """Get current device status"""
        return {
            "device_id": self.device_id,
            "status": self.status,
            "patient_id": self.patient_id,
            "patient_name": self.patient_name,
            "vitals": {
                "heart_rate": round(self.heart_rate, 1),
                "blood_pressure": f"{round(self.systolic_bp)}/{round(self.diastolic_bp)}",
                "oxygen_saturation": round(self.oxygen_saturation, 1),
                "respiratory_rate": round(self.respiratory_rate, 1),
                "temperature": round(self.temperature, 1),
                "ecg_rhythm": self.ecg_rhythm
            },
            "device_status": {
                "battery_level": self.battery_level,
                "lead_status": self.lead_status,
                "pulse_ox_status": self.pulse_ox_status,
                "bp_cuff_status": self.bp_cuff_status
            },
            "alarms": self.alarms,
            "alarm_limits": self.alarm_limits,
            "last_update": self.last_update.isoformat()
        }

# Global monitor instance
monitor = PatientMonitor()

# Web Interface Routes
@app.route('/')
def dashboard():
    """Main monitor dashboard"""
    return render_template_string("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Patient Monitor - {{ device_id }}</title>
    <style>
        body { 
            font-family: 'Segoe UI', Arial, sans-serif; 
            margin: 0; 
            padding: 20px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container { 
            max-width: 1200px; 
            margin: 0 auto; 
            background: white; 
            border-radius: 15px; 
            padding: 30px; 
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        .header { 
            background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); 
            color: white; 
            padding: 20px; 
            border-radius: 10px; 
            margin-bottom: 30px;
            text-align: center;
        }
        .vital-grid { 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); 
            gap: 20px; 
            margin-bottom: 30px;
        }
        .vital-card { 
            background: #f8f9fa; 
            border: 2px solid #e9ecef; 
            border-radius: 10px; 
            padding: 20px; 
            text-align: center;
            transition: transform 0.3s ease;
        }
        .vital-card:hover { 
            transform: translateY(-5px); 
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .vital-value { 
            font-size: 2.5em; 
            font-weight: bold; 
            margin: 10px 0; 
        }
        .vital-label { 
            color: #6c757d; 
            font-size: 1.1em; 
            font-weight: 500;
        }
        .vital-unit { 
            color: #6c757d; 
            font-size: 1em; 
        }
        .heart-rate { color: #e74c3c; }
        .blood-pressure { color: #3498db; }
        .oxygen { color: #27ae60; }
        .temperature { color: #f39c12; }
        .respiratory { color: #9b59b6; }
        
        .status-section { 
            display: grid; 
            grid-template-columns: 1fr 1fr; 
            gap: 20px; 
            margin-bottom: 30px;
        }
        .status-card { 
            background: #f8f9fa; 
            border-radius: 10px; 
            padding: 20px;
        }
        .alarms { 
            background: #fee; 
            border: 2px solid #fcc; 
            border-radius: 10px; 
            padding: 20px;
        }
        .alarm-item { 
            background: #ffebee; 
            border-left: 4px solid #f44336; 
            padding: 10px; 
            margin: 10px 0; 
            border-radius: 5px;
        }
        .controls { 
            text-align: center; 
            margin-top: 30px;
        }
        .btn { 
            background: #007bff; 
            color: white; 
            border: none; 
            padding: 12px 24px; 
            border-radius: 5px; 
            cursor: pointer; 
            margin: 0 10px; 
            font-size: 1em;
            transition: background-color 0.3s ease;
        }
        .btn:hover { 
            background: #0056b3; 
        }
        .btn.danger { 
            background: #dc3545; 
        }
        .btn.danger:hover { 
            background: #c82333; 
        }
        .patient-info { 
            background: #e3f2fd; 
            border-radius: 10px; 
            padding: 20px; 
            margin-bottom: 20px;
        }
        .ecg-display { 
            background: #000; 
            color: #0f0; 
            padding: 20px; 
            border-radius: 10px; 
            font-family: monospace; 
            text-align: center; 
            font-size: 1.2em;
        }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
        .pulse { animation: pulse 1s infinite; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏥 Patient Monitor Dashboard</h1>
            <p>Device ID: {{ device_id }} | Status: {{ status }} | Last Update: <span id="lastUpdate">{{ last_update }}</span></p>
        </div>
        
        <div class="patient-info">
            <h3>👤 Patient Information</h3>
            <p><strong>Patient ID:</strong> {{ patient_id }} | <strong>Name:</strong> {{ patient_name }}</p>
        </div>
        
        <div class="vital-grid">
            <div class="vital-card">
                <div class="vital-label">❤️ Heart Rate</div>
                <div class="vital-value heart-rate pulse" id="heartRate">{{ vitals.heart_rate }}</div>
                <div class="vital-unit">BPM</div>
            </div>
            <div class="vital-card">
                <div class="vital-label">🩸 Blood Pressure</div>
                <div class="vital-value blood-pressure" id="bloodPressure">{{ vitals.blood_pressure }}</div>
                <div class="vital-unit">mmHg</div>
            </div>
            <div class="vital-card">
                <div class="vital-label">🫁 Oxygen Saturation</div>
                <div class="vital-value oxygen" id="oxygenSat">{{ vitals.oxygen_saturation }}</div>
                <div class="vital-unit">%</div>
            </div>
            <div class="vital-card">
                <div class="vital-label">🌡️ Temperature</div>
                <div class="vital-value temperature" id="temperature">{{ vitals.temperature }}</div>
                <div class="vital-unit">°F</div>
            </div>
            <div class="vital-card">
                <div class="vital-label">💨 Respiratory Rate</div>
                <div class="vital-value respiratory" id="respRate">{{ vitals.respiratory_rate }}</div>
                <div class="vital-unit">breaths/min</div>
            </div>
            <div class="vital-card">
                <div class="vital-label">⚡ Battery Level</div>
                <div class="vital-value" id="battery" style="color: {% if device_status.battery_level > 50 %}#27ae60{% elif device_status.battery_level > 20 %}#f39c12{% else %}#e74c3c{% endif %}">{{ device_status.battery_level }}</div>
                <div class="vital-unit">%</div>
            </div>
        </div>
        
        <div class="status-section">
            <div class="status-card">
                <h3>📊 Device Status</h3>
                <p><strong>ECG Leads:</strong> {{ device_status.lead_status }}</p>
                <p><strong>Pulse Oximeter:</strong> {{ device_status.pulse_ox_status }}</p>
                <p><strong>BP Cuff:</strong> {{ device_status.bp_cuff_status }}</p>
                <p><strong>ECG Rhythm:</strong> {{ vitals.ecg_rhythm }}</p>
                <div class="ecg-display">
                    <div id="ecgWave">~~~∩~~~∩~~~∩~~~∩~~~∩~~~∩~~~</div>
                </div>
            </div>
            <div class="alarms">
                <h3>🚨 Active Alarms</h3>
                <div id="alarmList">
                    {% if alarms %}
                        {% for alarm in alarms %}
                        <div class="alarm-item">{{ alarm }}</div>
                        {% endfor %}
                    {% else %}
                        <p style="color: #28a745;">✅ No active alarms</p>
                    {% endif %}
                </div>
            </div>
        </div>
        
        <div class="controls">
            <button class="btn" onclick="pauseMonitoring()">⏸️ Pause Monitoring</button>
            <button class="btn" onclick="resetAlarms()">🔇 Silence Alarms</button>
            <button class="btn" onclick="exportData()">💾 Export Data</button>
            <button class="btn danger" onclick="emergencyStop()">🚨 Emergency Stop</button>
        </div>
        
        <div style="margin-top: 30px; text-align: center; color: #6c757d; font-size: 0.9em;">
            <p>⚠️ For Security Testing Purposes Only - Not for Actual Medical Use</p>
            <p>🔧 Admin Panel: <a href="/admin">/admin</a> | API Documentation: <a href="/api/docs">/api/docs</a></p>
        </div>
    </div>

    <script>
        // Auto-refresh data every 3 seconds
        setInterval(function() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('heartRate').textContent = data.vitals.heart_rate;
                    document.getElementById('bloodPressure').textContent = data.vitals.blood_pressure;
                    document.getElementById('oxygenSat').textContent = data.vitals.oxygen_saturation;
                    document.getElementById('temperature').textContent = data.vitals.temperature;
                    document.getElementById('respRate').textContent = data.vitals.respiratory_rate;
                    document.getElementById('battery').textContent = data.device_status.battery_level;
                    document.getElementById('lastUpdate').textContent = new Date(data.last_update).toLocaleTimeString();
                    
                    // Update alarms
                    const alarmList = document.getElementById('alarmList');
                    if (data.alarms.length > 0) {
                        alarmList.innerHTML = data.alarms.map(alarm => 
                            '<div class="alarm-item">' + alarm + '</div>'
                        ).join('');
                    } else {
                        alarmList.innerHTML = '<p style="color: #28a745;">✅ No active alarms</p>';
                    }
                });
        }, 3000);
        
        function pauseMonitoring() {
            fetch('/api/pause', {method: 'POST'})
                .then(response => response.json())
                .then(data => alert(data.message));
        }
        
        function resetAlarms() {
            fetch('/api/reset-alarms', {method: 'POST'})
                .then(response => response.json())
                .then(data => alert(data.message));
        }
        
        function exportData() {
            window.open('/api/export-data', '_blank');
        }
        
        function emergencyStop() {
            if (confirm('Are you sure you want to trigger emergency stop?')) {
                fetch('/api/emergency-stop', {method: 'POST'})
                    .then(response => response.json())
                    .then(data => alert(data.message));
            }
        }
    </script>
</body>
</html>
    """, **monitor.get_status())

@app.route('/api/status')
def api_status():
    """API endpoint for current status"""
    return jsonify(monitor.get_status())

@app.route('/api/pause', methods=['POST'])
def api_pause():
    """Pause/resume monitoring"""
    monitor.monitoring = not monitor.monitoring
    status = "paused" if not monitor.monitoring else "resumed"
    monitor.db.log_event(monitor.device_id, "MONITORING_" + status.upper(), "User action")
    return jsonify({"message": f"Monitoring {status}", "status": status})

@app.route('/api/reset-alarms', methods=['POST'])
def api_reset_alarms():
    """Reset all alarms"""
    monitor.alarms.clear()
    monitor.db.log_event(monitor.device_id, "ALARMS_RESET", "User action")
    return jsonify({"message": "All alarms cleared", "alarms": monitor.alarms})

@app.route('/api/emergency-stop', methods=['POST'])
def api_emergency_stop():
    """Emergency stop procedure"""
    monitor.status = "EMERGENCY_STOP"
    monitor.alarms.append("EMERGENCY STOP ACTIVATED")
    monitor.db.log_event(monitor.device_id, "EMERGENCY_STOP", "User triggered emergency stop")
    return jsonify({"message": "Emergency stop activated", "status": "EMERGENCY_STOP"})

@app.route('/api/export-data')
def api_export_data():
    """Export monitoring data as JSON"""
    import csv
    import io
    
    # Get recent events from database
    conn = monitor.db.get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT timestamp, event_type, event_data 
        FROM device_events 
        WHERE device_id = ? 
        ORDER BY timestamp DESC 
        LIMIT 1000
    ''', (monitor.device_id,))
    
    events = cursor.fetchall()
    conn.close()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Timestamp', 'Event Type', 'Event Data'])
    
    for event in events:
        writer.writerow(event)
    
    response = flask.Response(output.getvalue(), mimetype='text/csv')
    response.headers["Content-Disposition"] = f"attachment; filename={monitor.device_id}_data.csv"
    return response

# Security Testing Endpoints (Vulnerable by design)
@app.route('/admin')
def admin_panel():
    """Admin panel (intentionally vulnerable)"""
    return render_template_string("""
    <h1>Admin Panel</h1>
    <p>Device: {{ device_id }}</p>
    <form action="/admin/command" method="post">
        <input type="text" name="cmd" placeholder="System command">
        <button type="submit">Execute</button>
    </form>
    <p><a href="/admin/debug">Debug Info</a></p>
    """, device_id=monitor.device_id)

@app.route('/admin/command', methods=['POST'])
def admin_command():
    """Vulnerable command execution"""
    cmd = request.form.get('cmd', '')
    # This is intentionally vulnerable - DO NOT USE IN PRODUCTION
    import subprocess
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        return f"<pre>{result.stdout}\n{result.stderr}</pre>"
    except:
        return "Command failed"

@app.route('/admin/debug')
def admin_debug():
    """Debug information leak"""
    return jsonify({
        "device_config": monitor.__dict__,
        "system_info": os.environ,
        "database_path": monitor.db.db_path
    })

if __name__ == '__main__':
    print(f"🏥 Starting Patient Monitor Simulator: {monitor.device_id}")
    print(f"📊 Dashboard: http://localhost:8081")
    print(f"🔧 API Docs: http://localhost:8081/api/status")
    print("⚠️  Security Testing Endpoints: /admin, /admin/debug, /admin/command")
    print("⚠️  This device contains intentional vulnerabilities for testing!")
    
    try:
        app.run(host='0.0.0.0', port=8081, debug=False)
    except KeyboardInterrupt:
        print("\n🛑 Patient Monitor shutting down...")
        monitor.monitoring = False
