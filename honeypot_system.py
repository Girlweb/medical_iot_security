#!/usr/bin/env python3
"""Medical IoT Honeypot System"""

import socket
import threading
import json
import time
import logging
from datetime import datetime
import sqlite3
import os

class MedicalHoneypot:
    def __init__(self):
        self.setup_logging()
        self.setup_database()
        
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('honeypot.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def setup_database(self):
        os.makedirs('database', exist_ok=True)
        conn = sqlite3.connect('database/honeypot_logs.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attack_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                source_ip TEXT,
                target_port INTEGER,
                attack_type TEXT,
                request_data TEXT,
                severity TEXT,
                geolocation TEXT,
                user_agent TEXT
            )
        ''')
        conn.commit()
        conn.close()
        
    def log_attack(self, source_ip, target_port, attack_type, request_data, severity="medium"):
        conn = sqlite3.connect('database/honeypot_logs.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO attack_logs (timestamp, source_ip, target_port, attack_type, request_data, severity, geolocation, user_agent)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (datetime.now().isoformat(), source_ip, target_port, attack_type, 
              request_data[:500], severity, "Unknown", "Unknown"))
        conn.commit()
        conn.close()
        
    def handle_client(self, client_socket, port):
        try:
            client_address = client_socket.getpeername()
            request_data = client_socket.recv(4096).decode('utf-8', errors='ignore')
            
            # Analyze request for attack patterns
            attack_type, severity = self.analyze_attack(request_data)
            self.log_attack(client_address[0], port, attack_type, request_data, severity)
            
            # Send response
            response = self.generate_response(port, request_data)
            client_socket.send(response.encode('utf-8'))
            
            self.logger.info(f"Attack detected from {client_address[0]}:{port} - {attack_type}")
            
        except Exception as e:
            self.logger.error(f"Error handling client: {e}")
        finally:
            client_socket.close()
            
    def analyze_attack(self, request_data):
        request_lower = request_data.lower()
        
        # SQL Injection patterns
        sql_patterns = ['select', 'union', 'drop', 'insert', 'delete', 'update', '--', ';']
        if any(pattern in request_lower for pattern in sql_patterns):
            return 'sql_injection', 'high'
            
        # XSS patterns
        xss_patterns = ['<script', 'javascript:', 'onload=', 'onerror=', 'alert(']
        if any(pattern in request_lower for pattern in xss_patterns):
            return 'xss', 'medium'
            
        # Command injection patterns
        cmd_patterns = ['&&', '||', ';', '|', '`', '$', 'wget', 'curl', 'nc', 'netcat']
        if any(pattern in request_lower for pattern in cmd_patterns):
            return 'command_injection', 'high'
            
        # Directory traversal
        if '../' in request_data or '..\\' in request_data:
            return 'directory_traversal', 'medium'
            
        # Default to reconnaissance
        return 'reconnaissance', 'low'
            
    def generate_response(self, port, request_data):
        if port == 8080:  # Infusion pump simulator
            return """HTTP/1.1 200 OK\r\n\r\n
<!DOCTYPE html>
<html><head><title>InfusaMax Pro Control Panel</title></head>
<body>
<h1>InfusaMax Pro - Model IV-2024</h1>
<p>Status: Online | Patient ID: DEMO-001</p>
<p>Current Rate: 125 ml/hr | Volume Infused: 250 ml</p>
<form>
<input type="text" name="rate" placeholder="New Rate (ml/hr)">
<input type="submit" value="Update Rate">
</form>
</body></html>"""
        
        elif port == 8081:  # Patient monitor simulator
            return """HTTP/1.1 200 OK\r\n\r\n
<!DOCTYPE html>
<html><head><title>VitalWatch Patient Monitor</title></head>
<body>
<h1>VitalWatch Pro Monitor</h1>
<p>Patient: John Doe | Room: 204A</p>
<p>HR: 75 bpm | BP: 120/80 | SpO2: 98% | Temp: 98.6°F</p>
<p>Last Updated: """ + datetime.now().strftime('%H:%M:%S') + """</p>
</body></html>"""
        
        elif port == 8082:  # Medical imaging device
            return """HTTP/1.1 200 OK\r\n\r\n
<!DOCTYPE html>
<html><head><title>RadiMax Imaging System</title></head>
<body>
<h1>RadiMax Digital Imaging</h1>
<p>System Status: Ready</p>
<p>Last Scan: CT Chest - Patient 12345</p>
<p>Queue: 3 studies pending</p>
</body></html>"""
        
        else:
            return "HTTP/1.1 200 OK\r\n\r\n<html><title>Medical Device Interface</title></html>"
            
    def start_service(self, port):
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind(('0.0.0.0', port))
            server_socket.listen(5)
            
            self.logger.info(f"Medical honeypot started on port {port}")
            
            while True:
                client_socket, address = server_socket.accept()
                client_thread = threading.Thread(target=self.handle_client, 
                                               args=(client_socket, port))
                client_thread.daemon = True
                client_thread.start()
                
        except Exception as e:
            self.logger.error(f"Error starting service on port {port}: {e}")

def main():
    honeypot = MedicalHoneypot()
    ports = [8080, 8081, 8082]  # Infusion pump, patient monitor, imaging device
    
    print("🍯 Starting Medical IoT Honeypot Services...")
    print("📊 Simulating:")
    print("   - Port 8080: InfusaMax Infusion Pump")
    print("   - Port 8081: VitalWatch Patient Monitor") 
    print("   - Port 8082: RadiMax Imaging System")
    
    # Start honeypot services in separate threads
    for port in ports:
        thread = threading.Thread(target=honeypot.start_service, args=(port,))
        thread.daemon = True
        thread.start()
        
    print("\n✅ All honeypot services started!")
    print("🔍 Monitoring for attacks... (Press Ctrl+C to stop)")
    
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("\n⏹️ Shutting down honeypot services...")

if __name__ == "__main__":
    main()
