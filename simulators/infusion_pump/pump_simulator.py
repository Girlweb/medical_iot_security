#!/usr/bin/env python3
"""
Medical Infusion Pump Simulator
Simulates a real infusion pump with web interface and vulnerabilities
"""
import flask
from flask import Flask, request, jsonify, render_template_string
import threading
import time
import random
import json
from datetime import datetime
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from database.models import DatabaseManager

app = Flask(__name__)

class InfusionPump:
    def __init__(self, device_id="PUMP_001"):
        self.device_id = device_id
        self.status = "IDLE"
        self.infusion_rate = 0.0  # mL/hr
        self.volume_to_be_infused = 0.0  # mL
        self.volume_infused = 0.0  # mL
        self.drug_name = "Normal Saline"
        self.drug_concentration = "0.9%"
        self.patient_id = "PAT_001"
        self.battery_level = random.randint(85, 100)
        self.pump_pressure = 0.0  # PSI
        self.occlusion_pressure = 15.0  # PSI - alarm threshold
        self.running = False
        self.alarms = []
        self.last_update = datetime.now()
        
        # Database connection
        self.db = DatabaseManager()
        self.db.register_device(self.device_id, "infusion_pump", "127.0.0.1", 8080, "PumpMaster 3000")
    
    def start_infusion(self):
        """Start the infusion process"""
        if self.volume_to_be_infused > 0 and self.infusion_rate > 0:
            self.status = "INFUSING"
            self.running = True
            self.db.log_event(self.device_id, "infusion_started", {
                "rate": self.infusion_rate,
                "volume": self.volume_to_be_infused,
                "drug": self.drug_name,
                "patient": self.patient_id
            })
            return True
        return False
    
    def stop_infusion(self):
        """Stop the infusion process"""
        self.status = "STOPPED"
        self.running = False
        self.db.log_event(self.device_id, "infusion_stopped", {
            "volume_infused": self.volume_infused
        })
    
    def update_pump(self):
        """Simulate pump operation"""
        while True:
            if self.running and self.status == "INFUSING":
                # Calculate infusion progress
                time_delta = 1  # 1 second
                volume_delta = (self.infusion_rate / 3600) * time_delta  # Convert mL/hr to mL/sec
                
                self.volume_infused += volume_delta
                self.pump_pressure = random.uniform(0.5, 2.0)
                
                # Check for completion
                if self.volume_infused >= self.volume_to_be_infused:
                    self.status = "COMPLETED"
                    self.running = False
                    self.alarms.append("INFUSION_COMPLETE")
                
                # Simulate random occlusion
                if random.random() < 0.001:  # 0.1% chance per second
                    self.pump_pressure = random.uniform(16, 25)
                    self.alarms.append("OCCLUSION_ALARM")
                    self.status = "ALARM"
                    self.running = False
                
                # Battery drain
                self.battery_level = max(0, self.battery_level - 0.001)
                
                if self.battery_level < 10:
                    self.alarms.append("LOW_BATTERY")
                
                # Log medical data
                self.db.log_medical_data(self.device_id, self.patient_id, "volume_infused", self.volume_infused, "mL")
                self.db.log_medical_data(self.device_id, self.patient_id, "infusion_rate", self.infusion_rate, "mL/hr")
            
            time.sleep(1)

# Create pump instance
pump = InfusionPump()

# Web Interface Templates
PUMP_HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>{{pump.device_id}} - Medical Infusion Pump</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f0f8ff; }
        .container { max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .header { text-align: center; color: #2c5aa0; border-bottom: 2px solid #2c5aa0; padding-bottom: 10px; }
        .status { font-size: 24px; font-weight: bold; text-align: center; padding: 20px; margin: 20px 0; border-radius: 5px; }
        .status.IDLE { background: #e0e0e0; color: #666; }
        .status.INFUSING { background: #d4edda; color: #155724; }
        .status.STOPPED { background: #f8d7da; color: #721c24; }
        .status.ALARM { background: #f8d7da; color: #721c24; animation: blink 1s infinite; }
        @keyframes blink { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0.3; } }
        .info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0; }
        .info-card { background: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #2c5aa0; }
        .info-card h3 { margin: 0 0 10px 0; color: #2c5aa0; }
        .controls { text-align: center; margin: 20px 0; }
        .btn { background: #2c5aa0; color: white; border: none; padding: 10px 20px; margin: 5px; border-radius: 5px; cursor: pointer; font-size: 16px; }
        .btn:hover { background: #1e4080; }
        .btn.danger { background: #dc3545; }
        .btn.danger:hover { background: #c82333; }
        .alarms { background: #f8d7da; color: #721c24; padding: 10px; margin: 10px 0; border-radius: 5px; }
        .input-group { margin: 10px 0; }
        .input-group label { display: inline-block; width: 150px; }
        .input-group input, .input-group select { width: 200px; padding: 5px; }
    </style>
    <script>
        function updateStatus() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('status').className = 'status ' + data.status;
                    document.getElementById('status').textContent = data.status;
                    document.getElementById('volume-infused').textContent = data.volume_infused.toFixed(1);
                    document.getElementById('battery').textContent = data.battery_level.toFixed(1);
                    document.getElementById('pressure').textContent = data.pump_pressure.toFixed(2);
                    
                    const alarmDiv = document.getElementById('alarms');
                    if (data.alarms.length > 0) {
                        alarmDiv.style.display = 'block';
                        alarmDiv.innerHTML = '<strong>🚨 ALARMS:</strong> ' + data.alarms.join(', ');
                    } else {
                        alarmDiv.style.display = 'none';
                    }
                });
        }
        
        function startInfusion() {
            fetch('/api/start', {method: 'POST'})
                .then(response => response.json())
                .then(data => alert(data.message));
        }
        
        function stopInfusion() {
            fetch('/api/stop', {method: 'POST'})
                .then(response => response.json())
                .then(data => alert(data.message));
        }
        
        function clearAlarms() {
            fetch('/api/clear_alarms', {method: 'POST'})
                .then(response => response.json())
                .then(data => alert(data.message));
        }
        
        setInterval(updateStatus, 2000);  // Update every 2 seconds
    </script>
</head>
<body onload="updateStatus()">
    <div class="container">
        <div class="header">
            <h1>🏥 Medical Infusion Pump</h1>
            <h2>{{pump.device_id}} - {{pump.drug_name}}</h2>
        </div>
        
        <div id="alarms" class="alarms" style="display: none;"></div>
        
        <div id="status" class="status">{{pump.status}}</div>
        
        <div class="info-grid">
            <div class="info-card">
                <h3>💊 Drug Information</h3>
                <p><strong>Drug:</strong> {{pump.drug_name}}</p>
                <p><strong>Concentration:</strong> {{pump.drug_concentration}}</p>
                <p><strong>Patient ID:</strong> {{pump.patient_id}}</p>
            </div>
            
            <div class="info-card">
                <h3>⚡ System Status</h3>
                <p><strong>Battery:</strong> <span id="battery">{{pump.battery_level}}</span>%</p>
                <p><strong>Pressure:</strong> <span id="pressure">{{pump.pump_pressure}}</span> PSI</p>
                <p><strong>Last Update:</strong> {{pump.last_update.strftime('%H:%M:%S')}}</p>
            </div>
            
            <div class="info-card">
                <h3>💧 Infusion Settings</h3>
                <p><strong>Rate:</strong> {{pump.infusion_rate}} mL/hr</p>
                <p><strong>Volume to Infuse:</strong> {{pump.volume_to_be_infused}} mL</p>
                <p><strong>Volume Infused:</strong> <span id="volume-infused">{{pump.volume_infused}}</span> mL</p>
            </div>
            
            <div class="info-card">
                <h3>🔧 Configuration</h3>
                <div class="input-group">
                    <label>Rate (mL/hr):</label>
                    <input type="number" id="rate" value="{{pump.infusion_rate}}" min="0" max="999">
                </div>
                <div class="input-group">
                    <label>Volume (mL):</label>
                    <input type="number" id="volume" value="{{pump.volume_to_be_infused}}" min="0" max="9999">
                </div>
                <div class="input-group">
                    <label>Drug:</label>
                    <select id="drug">
                        <option>Normal Saline</option>
                        <option>Dextrose 5%</option>
                        <option>Morphine</option>
                        <option>Dopamine</option>
                    </select>
                </div>
            </div>
        </div>
        
        <div class="controls">
            <button class="btn" onclick="startInfusion()">▶️ Start Infusion</button>
            <button class="btn danger" onclick="stopInfusion()">⏹️ Stop Infusion</button>
            <button class="btn" onclick="clearAlarms()">🔕 Clear Alarms</button>
        </div>
        
        <div style="text-align: center; margin-top: 30px; color: #666; font-size: 12px;">
            <p>⚠️ For Security Testing Purposes Only - Not for Actual Medical Use</p>
            <p>Device ID: {{pump.device_id}} | Manufacturer: MediSim Corp | Model: PumpMaster 3000</p>
        </div>
    </div>
</body>
</html>
'''

# Flask Routes
@app.route('/')
def index():
    return render_template_string(PUMP_HTML, pump=pump)

@app.route('/api/status')
def get_status():
    return jsonify({
        'device_id': pump.device_id,
        'status': pump.status,
        'infusion_rate': pump.infusion_rate,
        'volume_to_be_infused': pump.volume_to_be_infused,
        'volume_infused': pump.volume_infused,
        'battery_level': pump.battery_level,
        'pump_pressure': pump.pump_pressure,
        'alarms': pump.alarms,
        'running': pump.running
    })

@app.route('/api/start', methods=['POST'])
def start_infusion():
    if pump.start_infusion():
        return jsonify({'status': 'success', 'message': 'Infusion started successfully'})
    else:
        return jsonify({'status': 'error', 'message': 'Cannot start infusion - check settings'})

@app.route('/api/stop', methods=['POST'])
def stop_infusion():
    pump.stop_infusion()
    return jsonify({'status': 'success', 'message': 'Infusion stopped'})

@app.route('/api/clear_alarms', methods=['POST'])
def clear_alarms():
    pump.alarms = []
    if pump.status == "ALARM":
        pump.status = "IDLE"
    return jsonify({'status': 'success', 'message': 'Alarms cleared'})

@app.route('/api/configure', methods=['POST'])
def configure_pump():
    data = request.json
    pump.infusion_rate = float(data.get('rate', pump.infusion_rate))
    pump.volume_to_be_infused = float(data.get('volume', pump.volume_to_be_infused))
    pump.drug_name = data.get('drug', pump.drug_name)
    pump.patient_id = data.get('patient_id', pump.patient_id)
    return jsonify({'status': 'success', 'message': 'Configuration updated'})

# VULNERABILITY: Unprotected admin endpoint
@app.route('/admin/debug')
def debug_info():
    """SECURITY VULNERABILITY: Exposes sensitive system information"""
    return jsonify({
        'system_info': 'PumpMaster 3000 v2.1.3',
        'admin_user': 'admin',
        'admin_pass': 'pump123',  # Hardcoded password
        'database_path': pump.db.db_path,
        'device_serial': 'PM3000-7392-ACEF',
        'calibration_key': 'CAL_789123456',
        'maintenance_code': '8834'
    })

# VULNERABILITY: Command injection endpoint
@app.route('/admin/system/<command>')
def system_command(command):
    """SECURITY VULNERABILITY: Command injection"""
    import subprocess
    try:
        result = subprocess.check_output(command, shell=True, text=True)
        return jsonify({'output': result})
    except Exception as e:
        return jsonify({'error': str(e)})

if __name__ == '__main__':
    # Start pump simulation thread
    pump_thread = threading.Thread(target=pump.update_pump)
    pump_thread.daemon = True
    pump_thread.start()
    
    print("🏥 Starting Infusion Pump Simulator...")
    print("📱 Web Interface: http://localhost:8080")
    print("🔍 API Endpoints: /api/status, /api/start, /api/stop")
    print("⚠️  Security Testing Endpoints: /admin/debug, /admin/system/<cmd>")
    
    app.run(host='0.0.0.0', port=8080, debug=False)
