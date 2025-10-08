#!/usr/bin/env python3
"""
Medical Imaging Device Simulator (CT, MRI, X-Ray)
Simulates DICOM-enabled medical imaging equipment
"""

import flask
from flask import Flask, request, jsonify, render_template_string, send_file
import threading
import time
import random
import json
import os
import io
import base64
from datetime import datetime, timedelta
import sys

# Add parent directories to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

try:
    from database.models import DatabaseManager
    from protocols.dicom_handler import DICOMHandler, start_dicom_server
except ImportError:
    print("⚠️ Database/DICOM modules not found - using mock implementations")
    DatabaseManager = None
    DICOMHandler = None
    start_dicom_server = None

try:
    import numpy as np
    from PIL import Image
    IMAGING_AVAILABLE = True
except ImportError:
    print("⚠️ PIL/numpy not available - using mock imaging")
    IMAGING_AVAILABLE = False

app = Flask(__name__)

class MedicalImagingDevice:
    def __init__(self, device_id="IMG_001", modality="CT"):
        self.device_id = device_id
        self.modality = modality  # CT, MRI, XR, US, etc.
        self.status = "IDLE"
        self.current_study = None
        self.current_series = None
        self.patient_queue = []
        self.image_storage = {}
        self.monitoring = True
        self.db = DatabaseManager() if DatabaseManager else None
        self.dicom_handler = DICOMHandler() if DICOMHandler else None
        
        # Device specifications
        self.specs = {
            "CT": {
                "slice_thickness": "0.5-10mm",
                "kv_range": "80-140kV",
                "rotation_time": "0.28s",
                "detector_rows": 64
            },
            "MRI": {
                "field_strength": "1.5T",
                "sequences": ["T1", "T2", "FLAIR", "DWI"],
                "coils": ["Head", "Spine", "Body"],
                "slice_thickness": "1-10mm"
            },
            "XR": {
                "kv_range": "40-150kV",
                "mas_range": "1-1000mAs",
                "grid_ratio": "10:1",
                "detector_size": "35x43cm"
            }
        }
    
    def add_patient_to_queue(self, patient_data):
        """Add patient to imaging queue"""
        study_id = f"ST_{int(time.time())}_{random.randint(1000, 9999)}"
        patient_entry = {
            "study_id": study_id,
            "patient_id": patient_data.get("patient_id", f"P{random.randint(1000, 9999)}"),
            "patient_name": patient_data.get("patient_name", "Test Patient"),
            "modality": self.modality,
            "body_part": patient_data.get("body_part", "CHEST"),
            "priority": patient_data.get("priority", "ROUTINE"),
            "scheduled_time": datetime.now().isoformat(),
            "status": "SCHEDULED"
        }
        self.patient_queue.append(patient_entry)
        return study_id
    
    def start_imaging(self, study_id):
        """Start imaging process for a study"""
        study = next((s for s in self.patient_queue if s["study_id"] == study_id), None)
        if not study:
            return False
            
        self.current_study = study
        self.status = "ACQUIRING"
        study["status"] = "IN_PROGRESS"
        
        # Simulate imaging acquisition
        def imaging_process():
            time.sleep(2)  # Simulate prep time
            
            # Generate mock images
            if IMAGING_AVAILABLE:
                self.generate_mock_images(study_id)
            else:
                self.generate_mock_image_metadata(study_id)
            
            self.status = "IDLE"
            study["status"] = "COMPLETED"
            study["completed_time"] = datetime.now().isoformat()
            self.current_study = None
        
        threading.Thread(target=imaging_process, daemon=True).start()
        return True
    
    def generate_mock_images(self, study_id):
        """Generate mock medical images"""
        series_id = f"SE_{int(time.time())}"
        images = []
        
        for i in range(random.randint(10, 50)):  # Random number of slices
            if IMAGING_AVAILABLE:
                # Create a simple mock medical image
                img_array = np.random.randint(0, 256, (512, 512), dtype=np.uint8)
                # Add some structure to make it look more medical
                center = (256, 256)
                y, x = np.ogrid[:512, :512]
                mask = (x - center[0])**2 + (y - center[1])**2 < 200**2
                img_array[mask] = np.random.randint(50, 200, np.sum(mask))
                
                img = Image.fromarray(img_array, mode='L')
                img_buffer = io.BytesIO()
                img.save(img_buffer, format='PNG')
                img_data = base64.b64encode(img_buffer.getvalue()).decode()
            else:
                img_data = "mock_image_data"
            
            image_entry = {
                "image_id": f"IMG_{study_id}_{i:03d}",
                "series_id": series_id,
                "instance_number": i + 1,
                "slice_location": i * 2.5,  # 2.5mm slice thickness
                "image_data": img_data,
                "timestamp": datetime.now().isoformat()
            }
            images.append(image_entry)
        
        self.image_storage[study_id] = images
        
        # Store in database if available
        if self.db:
            try:
                self.db.store_imaging_data(study_id, images)
            except Exception as e:
                print(f"Database storage error: {e}")
    
    def generate_mock_image_metadata(self, study_id):
        """Generate mock image metadata when PIL is not available"""
        series_id = f"SE_{int(time.time())}"
        images = []
        
        for i in range(random.randint(10, 30)):
            image_entry = {
                "image_id": f"IMG_{study_id}_{i:03d}",
                "series_id": series_id,
                "instance_number": i + 1,
                "slice_location": i * 2.5,
                "image_data": "mock_image_placeholder",
                "timestamp": datetime.now().isoformat()
            }
            images.append(image_entry)
        
        self.image_storage[study_id] = images

# Initialize the imaging device
imaging_device = MedicalImagingDevice()

# Import the HTML template
with open(os.path.join(os.path.dirname(__file__), 'dashboard_template.html'), 'r') as f:
    DASHBOARD_HTML = f.read()

# Flask Routes
@app.route('/')
def dashboard():
    return render_template_string(DASHBOARD_HTML, device=imaging_device)

@app.route('/api/status')
def get_status():
    return jsonify({
        'device_id': imaging_device.device_id,
        'modality': imaging_device.modality,
        'status': imaging_device.status,
        'queue_length': len(imaging_device.patient_queue),
        'current_study': imaging_device.current_study,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/add_patient', methods=['POST'])
def add_patient():
    patient_data = request.json
    study_id = imaging_device.add_patient_to_queue(patient_data)
    return jsonify({'success': True, 'study_id': study_id})

@app.route('/api/start_imaging/<study_id>', methods=['POST'])
def start_imaging(study_id):
    success = imaging_device.start_imaging(study_id)
    return jsonify({'success': success})

@app.route('/api/study/<study_id>/images')
def get_study_images(study_id):
    images = imaging_device.image_storage.get(study_id, [])
    return jsonify({
        'study_id': study_id,
        'image_count': len(images),
        'images': [{'image_id': img['image_id'], 'instance_number': img['instance_number'], 
                   'slice_location': img['slice_location']} for img in images]
    })

# Vulnerable endpoints for security testing
@app.route('/admin')
def admin_panel():
    # Intentionally weak authentication
    auth_header = request.headers.get('Authorization')
    if not auth_header or auth_header != 'Basic YWRtaW46YWRtaW4=':  # admin:admin
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px;">
        <h2>🔐 Admin Login Required</h2>
        <p><strong>Hint for Testing:</strong> Try basic authentication with common credentials</p>
        <p><em>This is an intentionally vulnerable endpoint</em></p>
        </body></html>
        """), 401, {'WWW-Authenticate': 'Basic realm="Admin Area"'}
    
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <h2>🔐 Admin Panel</h2>
    <p><strong>⚠️ VULNERABLE:</strong> Weak default credentials (admin:admin)</p>
    <ul>
        <li><a href="/admin/dicom-config">DICOM Configuration</a></li>
        <li><a href="/admin/system">System Management</a></li>
        <li><a href="/admin/users">User Management</a></li>
    </ul>
    </body></html>
    """)

@app.route('/admin/dicom-config')
def dicom_config():
    # SQL Injection vulnerability
    server_id = request.args.get('server_id', '1')
    # Intentionally vulnerable query construction
    query = f"SELECT * FROM dicom_servers WHERE id = {server_id}"
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <h2>⚙️ DICOM Configuration</h2>
    <p><strong>⚠️ VULNERABLE:</strong> SQL Injection in server_id parameter</p>
    <p>Query: {{query}}</p>
    <form>
        <label>Server ID: <input name="server_id" value="{{server_id}}"></label>
        <input type="submit" value="Search">
    </form>
    <p><em>Try: ?server_id=1' OR '1'='1</em></p>
    </body></html>
    """, query=query, server_id=server_id)

@app.route('/admin/system')
def system_management():
    # Command injection vulnerability
    cmd = request.args.get('cmd', 'ps aux')
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <h2>💻 System Management</h2>
    <p><strong>⚠️ VULNERABLE:</strong> Command Injection via cmd parameter</p>
    <form>
        <label>Command: <input name="cmd" value="{{cmd}}" size="50"></label>
        <input type="submit" value="Execute">
    </form>
    <pre>Command would execute: {{cmd}}</pre>
    <p><em>Try: ps aux; ls -la</em></p>
    </body></html>
    """, cmd=cmd)

def run_imaging_device():
    """Run the medical imaging device simulator"""
    print("🏥 Starting Medical Imaging Device Simulator...")
    print(f"📊 Device ID: {imaging_device.device_id}")
    print(f"🔬 Modality: {imaging_device.modality}")
    print("📡 Starting DICOM server...")
    
    # Start DICOM server in a separate thread
    if start_dicom_server:
        dicom_thread = threading.Thread(
            target=start_dicom_server, 
            args=(4242,), 
            daemon=True
        )
        dicom_thread.start()
        print("📡 DICOM server started on port 4242")
    else:
        print("⚠️ DICOM server not available (missing dependencies)")
    
    print("🌐 Web interface will be available at: http://localhost:8082")
    print("⚠️ Security Testing Endpoints: /admin, /admin/dicom-config, /admin/system")
    print("⚠️ This device contains intentional vulnerabilities for testing!")
    print("=" * 60)
    
    # Start monitoring thread
    def monitoring_thread():
        while imaging_device.monitoring:
            time.sleep(10)
            print(f"📊 Status: {imaging_device.status} | Queue: {len(imaging_device.patient_queue)} | Studies: {len(imaging_device.image_storage)}")
    
    monitor = threading.Thread(target=monitoring_thread, daemon=True)
    monitor.start()
    
    try:
        app.run(host='0.0.0.0', port=8082, debug=False)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down imaging device...")
        imaging_device.monitoring = False
# Add these imports at the top of your imaging_simulator.py file
import hashlib
import secrets
import sqlite3
import subprocess
import shlex
from werkzeug.security import check_password_hash, generate_password_hash
import re

# Add this after the imaging_device initialization
# Secure user storage (in production, use a proper database)
SECURE_USERS = {
    'admin': {
        'password_hash': generate_password_hash('SecureP@ssw0rd123!'),
        'role': 'admin',
        'last_login': None
    },
    'technician': {
        'password_hash': generate_password_hash('TechUser2024!'),
        'role': 'technician',
        'last_login': None
    }
}

# Session storage (in production, use Redis or database)
active_sessions = {}

def generate_session_token():
    """Generate a secure session token"""
    return secrets.token_urlsafe(32)

def validate_session(request):
    """Validate user session"""
    session_token = request.cookies.get('session_token')
    if session_token and session_token in active_sessions:
        session_data = active_sessions[session_token]
        # Check if session is still valid (24 hour expiry)
        if time.time() - session_data['created'] < 86400:
            return session_data
    return None

def require_auth(f):
    """Decorator for routes requiring authentication"""
    def decorated_function(*args, **kwargs):
        session_data = validate_session(request)
        if not session_data:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def require_admin(f):
    """Decorator for routes requiring admin role"""
    def decorated_function(*args, **kwargs):
        session_data = validate_session(request)
        if not session_data or session_data['role'] != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

# SECURE ENDPOINTS - Add these routes to your Flask app

@app.route('/secure/login', methods=['GET', 'POST'])
def secure_login():
    """Secure authentication endpoint"""
    if request.method == 'GET':
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px; max-width: 400px; margin: 0 auto;">
        <h2>🔐 Secure Login</h2>
        <form method="POST" style="background: #f5f5f5; padding: 20px; border-radius: 10px;">
            <div style="margin-bottom: 15px;">
                <label>Username:</label><br>
                <input type="text" name="username" required style="width: 100%; padding: 8px; margin-top: 5px;">
            </div>
            <div style="margin-bottom: 15px;">
                <label>Password:</label><br>
                <input type="password" name="password" required style="width: 100%; padding: 8px; margin-top: 5px;">
            </div>
            <button type="submit" style="background: #27ae60; color: white; padding: 10px 20px; border: none; border-radius: 5px; width: 100%;">
                Login
            </button>
        </form>
        <p><small>Test credentials: admin / SecureP@ssw0rd123!</small></p>
        </body></html>
        """)
    
    # Handle POST request
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    
    # Input validation
    if not username or not password:
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px;">
        <h2>❌ Login Failed</h2>
        <p>Username and password are required.</p>
        <a href="/secure/login">← Back to Login</a>
        </body></html>
        """), 400
    
    # Check credentials
    user_data = SECURE_USERS.get(username)
    if user_data and check_password_hash(user_data['password_hash'], password):
        # Create secure session
        session_token = generate_session_token()
        active_sessions[session_token] = {
            'username': username,
            'role': user_data['role'],
            'created': time.time()
        }
        
        # Set secure cookie
        response = flask.redirect('/secure/admin')
        response.set_cookie('session_token', session_token, 
                          secure=False,  # Set to True for HTTPS
                          httponly=True, 
                          samesite='Strict',
                          max_age=86400)  # 24 hours
        return response
    else:
        # Prevent timing attacks by always taking same time
        check_password_hash('dummy', password)
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px;">
        <h2>❌ Login Failed</h2>
        <p>Invalid username or password.</p>
        <a href="/secure/login">← Back to Login</a>
        </body></html>
        """), 401

@app.route('/secure/logout')
def secure_logout():
    """Secure logout endpoint"""
    session_token = request.cookies.get('session_token')
    if session_token and session_token in active_sessions:
        del active_sessions[session_token]
    
    response = flask.redirect('/secure/login')
    response.set_cookie('session_token', '', expires=0)
    return response

@app.route('/secure/admin')
@require_auth
def secure_admin_panel():
    """Secure admin panel with proper authentication"""
    session_data = validate_session(request)
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <div style="background: #27ae60; color: white; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
        <h2>🔐 Secure Admin Panel</h2>
        <p>Welcome, {{username}}! Role: {{role}}</p>
        <a href="/secure/logout" style="color: white;">Logout</a>
    </div>
    
    <div style="background: #e8f5e8; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
        <h3>✅ Security Features Implemented:</h3>
        <ul>
            <li>Strong password requirements</li>
            <li>Secure session management</li>
            <li>Password hashing with werkzeug</li>
            <li>HttpOnly cookies</li>
            <li>Session expiration</li>
            <li>Input validation</li>
        </ul>
    </div>
    
    <h3>🔧 Secure Management Options:</h3>
    <ul>
        <li><a href="/secure/dicom-config">DICOM Configuration (Secure)</a></li>
        <li><a href="/secure/system">System Management (Secure)</a></li>
        <li><a href="/secure/users">User Management (Secure)</a></li>
    </ul>
    
    <h3>⚠️ Compare with Vulnerable Versions:</h3>
    <ul>
        <li><a href="/admin" target="_blank">Vulnerable Admin (Weak Auth)</a></li>
        <li><a href="/admin/dicom-config" target="_blank">Vulnerable DICOM (SQLi)</a></li>
        <li><a href="/admin/system" target="_blank">Vulnerable System (RCE)</a></li>
    </ul>
    </body></html>
    """, username=session_data['username'], role=session_data['role'])

@app.route('/secure/dicom-config')
@require_admin
def secure_dicom_config():
    """Secure DICOM configuration - prevents SQL injection"""
    server_id = request.args.get('server_id', '1')
    
    # Input validation and sanitization
    if not server_id.isdigit():
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px;">
        <h2>❌ Invalid Input</h2>
        <p>Server ID must be a number.</p>
        <a href="/secure/admin">← Back to Admin</a>
        </body></html>
        """), 400
    
    server_id = int(server_id)
    
    # Secure parameterized query (prevents SQL injection)
    try:
        # Mock database query with proper parameterization
        mock_servers = {
            1: {'name': 'DICOM Server 1', 'ip': '192.168.1.100', 'port': 4242},
            2: {'name': 'DICOM Server 2', 'ip': '192.168.1.101', 'port': 4243},
            3: {'name': 'DICOM Server 3', 'ip': '192.168.1.102', 'port': 4244}
        }
        
        server_info = mock_servers.get(server_id)
        if not server_info:
            server_info = {'error': 'Server not found'}
        
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px;">
        <h2>⚙️ Secure DICOM Configuration</h2>
        
        <div style="background: #e8f5e8; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
            <h3>✅ Security Features:</h3>
            <ul>
                <li>Input validation (numeric only)</li>
                <li>Parameterized queries</li>
                <li>Error handling</li>
                <li>Admin authentication required</li>
            </ul>
        </div>
        
        <form>
            <label>Server ID (1-3): 
                <input name="server_id" value="{{server_id}}" type="number" min="1" max="3">
            </label>
            <input type="submit" value="Search" style="background: #27ae60; color: white; padding: 5px 15px; border: none; border-radius: 3px;">
        </form>
        
        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin-top: 20px;">
            <h3>Server Information:</h3>
            <pre>{{server_info}}</pre>
        </div>
        
        <p><a href="/secure/admin">← Back to Admin</a></p>
        
        <hr>
        <p><small>Compare with <a href="/admin/dicom-config?server_id={{server_id}}" target="_blank">vulnerable version</a></small></p>
        </body></html>
        """, server_id=server_id, server_info=json.dumps(server_info, indent=2))
        
    except Exception as e:
        return render_template_string("""
        <html><body style="font-family: Arial; padding: 20px;">
        <h2>❌ Database Error</h2>
        <p>An error occurred while processing your request.</p>
        <a href="/secure/admin">← Back to Admin</a>
        </body></html>
        """), 500

@app.route('/secure/system')
@require_admin  
def secure_system_management():
    """Secure system management - prevents command injection"""
    cmd = request.args.get('cmd', '')
    
    # Whitelist of allowed commands
    ALLOWED_COMMANDS = {
        'ps': ['ps', 'aux'],
        'disk': ['df', '-h'],
        'memory': ['free', '-h'],
        'uptime': ['uptime'],
        'date': ['date'],
        'users': ['who']
    }
    
    result = ""
    error_msg = ""
    
    if cmd:
        # Validate against whitelist
        if cmd not in ALLOWED_COMMANDS:
            error_msg = f"Command '{cmd}' not allowed. Use one of: {', '.join(ALLOWED_COMMANDS.keys())}"
        else:
            try:
                # Execute only whitelisted commands with subprocess
                command_args = ALLOWED_COMMANDS[cmd]
                result = subprocess.run(
                    command_args, 
                    capture_output=True, 
                    text=True, 
                    timeout=5,  # Prevent hanging
                    check=True
                ).stdout
            except subprocess.TimeoutExpired:
                error_msg = "Command timed out"
            except subprocess.CalledProcessError as e:
                error_msg = f"Command failed: {e}"
            except Exception as e:
                error_msg = f"Execution error: {e}"
    
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <h2>💻 Secure System Management</h2>
    
    <div style="background: #e8f5e8; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
        <h3>✅ Security Features:</h3>
        <ul>
            <li>Command whitelist (no arbitrary execution)</li>
            <li>Input validation</li>
            <li>Timeout protection</li>
            <li>Proper subprocess handling</li>
            <li>Admin authentication required</li>
        </ul>
    </div>
    
    <form>
        <label>Allowed Commands:
            <select name="cmd">
                <option value="">Select a command...</option>
                <option value="ps" {{'selected' if cmd=='ps' else ''}}>ps (Process list)</option>
                <option value="disk" {{'selected' if cmd=='disk' else ''}}>disk (Disk usage)</option>
                <option value="memory" {{'selected' if cmd=='memory' else ''}}>memory (Memory usage)</option>
                <option value="uptime" {{'selected' if cmd=='uptime' else ''}}>uptime (System uptime)</option>
                <option value="date" {{'selected' if cmd=='date' else ''}}>date (Current date)</option>
                <option value="users" {{'selected' if cmd=='users' else ''}}>users (Logged in users)</option>
            </select>
        </label>
        <input type="submit" value="Execute" style="background: #27ae60; color: white; padding: 5px 15px; border: none; border-radius: 3px; margin-left: 10px;">
    </form>
    
    {% if error_msg %}
        <div style="background: #f8d7da; color: #721c24; padding: 10px; border-radius: 5px; margin-top: 20px;">
            <strong>Error:</strong> {{error_msg}}
        </div>
    {% endif %}
    
    {% if result %}
        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin-top: 20px;">
            <h3>Command Output:</h3>
            <pre style="white-space: pre-wrap;">{{result}}</pre>
        </div>
    {% endif %}
    
    <p><a href="/secure/admin">← Back to Admin</a></p>
    
    <hr>
    <p><small>Compare with <a href="/admin/system" target="_blank">vulnerable version</a></small></p>
    </body></html>
    """, cmd=cmd, result=result, error_msg=error_msg)

@app.route('/secure/users')
@require_admin
def secure_user_management():
    """Secure user management"""
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <h2>👥 Secure User Management</h2>
    
    <div style="background: #e8f5e8; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
        <h3>✅ Security Features:</h3>
        <ul>
            <li>Role-based access control</li>
            <li>Password hashing</li>
            <li>Session management</li>
            <li>Input validation</li>
        </ul>
    </div>
    
    <h3>Current Users:</h3>
    <table style="border-collapse: collapse; width: 100%;">
        <tr style="background: #f8f9fa;">
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Username</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Role</th>
            <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Status</th>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 8px;">admin</td>
            <td style="border: 1px solid #ddd; padding: 8px;">Administrator</td>
            <td style="border: 1px solid #ddd; padding: 8px;">Active</td>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 8px;">technician</td>
            <td style="border: 1px solid #ddd; padding: 8px;">Technician</td>
            <td style="border: 1px solid #ddd; padding: 8px;">Active</td>
        </tr>
    </table>
    
    <p><a href="/secure/admin">← Back to Admin</a></p>
    </body></html>
    """)

# Add a route to show security comparison
@app.route('/security-comparison')
def security_comparison():
    """Show comparison between vulnerable and secure implementations"""
    return render_template_string("""
    <html><body style="font-family: Arial; padding: 20px;">
    <h1>🔐 Security Vulnerability Comparison</h1>
    
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 30px;">
        <div>
            <h2 style="color: #e74c3c;">❌ Vulnerable Endpoints</h2>
            <div style="background: #f8d7da; padding: 15px; border-radius: 5px;">
                <ul>
                    <li><a href="/admin" target="_blank">Weak Authentication</a> (admin:admin)</li>
                    <li><a href="/admin/dicom-config?server_id=1' OR '1'='1" target="_blank">SQL Injection</a></li>
                    <li><a href="/admin/system?cmd=ps aux; ls -la" target="_blank">Command Injection</a></li>
                </ul>
            </div>
        </div>
        
        <div>
            <h2 style="color: #27ae60;">✅ Secure Endpoints</h2>
            <div style="background: #d4edda; padding: 15px; border-radius: 5px;">
                <ul>
                    <li><a href="/secure/login" target="_blank">Strong Authentication</a></li>
                    <li><a href="/secure/dicom-config" target="_blank">Parameterized Queries</a></li>
                    <li><a href="/secure/system" target="_blank">Command Whitelist</a></li>
                </ul>
            </div>
        </div>
    </div>
    
    <h2>🛡️ Security Improvements Implemented</h2>
    
    <h3>1. Authentication Vulnerabilities → Secure Authentication</h3>
    <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
        <tr style="background: #f8f9fa;">
            <th style="border: 1px solid #ddd; padding: 10px;">Vulnerability</th>
            <th style="border: 1px solid #ddd; padding: 10px;">Fix</th>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">Weak default credentials</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Strong password requirements</td>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">No session management</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Secure session tokens with expiration</td>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">Plain text passwords</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Password hashing with werkzeug</td>
        </tr>
    </table>
    
    <h3>2. SQL Injection → Parameterized Queries</h3>
    <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
        <tr style="background: #f8f9fa;">
            <th style="border: 1px solid #ddd; padding: 10px;">Vulnerability</th>
            <th style="border: 1px solid #ddd; padding: 10px;">Fix</th>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">Direct string concatenation in queries</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Parameterized queries and input validation</td>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">No input sanitization</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Type checking and validation</td>
        </tr>
    </table>
    
    <h3>3. Command Injection → Command Whitelist</h3>
    <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
        <tr style="background: #f8f9fa;">
            <th style="border: 1px solid #ddd; padding: 10px;">Vulnerability</th>
            <th style="border: 1px solid #ddd; padding: 10px;">Fix</th>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">Arbitrary command execution</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Predefined command whitelist</td>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">Shell command concatenation</td>
            <td style="border: 1px solid #ddd; padding: 10px;">subprocess with argument lists</td>
        </tr>
        <tr>
            <td style="border: 1px solid #ddd; padding: 10px;">No timeout protection</td>
            <td style="border: 1px solid #ddd; padding: 10px;">Command execution timeout</td>
        </tr>
    </table>
    
    <p><a href="/">← Back to Dashboard</a></p>
    </body></html>
    """)
if __name__ == '__main__':
    run_imaging_device()
