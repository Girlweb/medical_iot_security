#!/usr/bin/env python3
"""Medical IoT Honeypot System"""

import socket
import threading
import json
import time
import logging
from datetime import datetime
import sqlite3

class MedicalHoneypot:
    def __init__(self):
        self.setup_logging()
        self.setup_database()
        
    def setup_logging(self):
        logging.basicConfig(level=logging.INFO,
                          format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
    def setup_database(self):
        conn = sqlite3.connect('honeypot_logs.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attack_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                source_ip TEXT,
                target_port INTEGER,
                attack_type TEXT,
                request_data TEXT
            )
        ''')
        conn.commit()
        conn.close()
        
    def log_attack(self, source_ip, target_port, attack_type, request_data):
        conn = sqlite3.connect('honeypot_logs.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO attack_logs (timestamp, source_ip, target_port, attack_type, request_data)
            VALUES (?, ?, ?, ?, ?)
        ''', (datetime.now().isoformat(), source_ip, target_port, attack_type, request_data[:500]))
        conn.commit()
        conn.close()
        
    def handle_client(self, client_socket, port):
        try:
            client_address = client_socket.getpeername()
            request_data = client_socket.recv(4096).decode('utf-8', errors='ignore')
            
            # Analyze request for attack patterns
            attack_type = self.analyze_attack(request_data)
            self.log_attack(client_address[0], port, attack_type, request_data)
            
            # Send response
            response = self.generate_response(port, request_data)
            client_socket.send(response.encode('utf-8'))
            
        except Exception as e:
            self.logger.error(f"Error handling client: {e}")
        finally:
            client_socket.close()
            
    def analyze_attack(self, request_data):
        if any(pattern in request_data.lower() for pattern in ['select', 'union', 'drop']):
            return 'sql_injection'
        elif any(pattern in request_data.lower() for pattern in ['<script', 'javascript:']):
            return 'xss'
        elif any(pattern in request_data.lower() for pattern in [';', '&&', '|']):
            return 'command_injection'
        else:
            return 'reconnaissance'
            
    def generate_response(self, port, request_data):
        if port == 8080:
            return "HTTP/1.1 200 OK\r\n\r\n<html><title>InfusaMax Control Panel</title></html>"
        elif port == 80:
            return "HTTP/1.1 200 OK\r\n\r\n<html><title>Patient Monitor</title></html>"
        else:
            return "HTTP/1.1 200 OK\r\n\r\n<html><title>Medical Device</title></html>"
            
    def start_service(self, port):
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind(('0.0.0.0', port))
            server_socket.listen(5)
            
            self.logger.info(f"Honeypot started on port {port}")
            
            while True:
                client_socket, address = server_socket.accept()
                client_thread = threading.Thread(target=self.handle_client, 
                                               args=(client_socket, port))
                client_thread.daemon = True
                client_thread.start()
                
        except Exception as e:
            self.logger.error(f"Error starting service on port {port}: {e}")

if __name__ == "__main__":
    honeypot = MedicalHoneypot()
    ports = [80, 8080, 8443]
    
    for port in ports:
        thread = threading.Thread(target=honeypot.start_service, args=(port,))
        thread.daemon = True
        thread.start()
        
    print("🍯 Medical honeypot services started!")
    print("📊 Monitoring ports: 80, 8080, 8443")
    
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("\n⏹️ Shutting down honeypot...")
