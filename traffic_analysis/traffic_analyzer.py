#!/usr/bin/env python3
"""Medical Traffic Analyzer"""

import sqlite3
import time
import logging
from datetime import datetime
import socket
import struct

class TrafficAnalyzer:
    def __init__(self):
        self.setup_logging()
        self.setup_database()
        
    def setup_logging(self):
        logging.basicConfig(level=logging.INFO,
                          format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
    def setup_database(self):
        conn = sqlite3.connect('traffic_analysis.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS traffic_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                src_ip TEXT,
                dst_ip TEXT,
                protocol TEXT,
                packet_size INTEGER,
                medical_protocol TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS anomalies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                anomaly_type TEXT,
                description TEXT,
                severity TEXT
            )
        ''')
        conn.commit()
        conn.close()
        
    def simulate_traffic(self):
        """Simulate medical device traffic for demonstration"""
        conn = sqlite3.connect('traffic_analysis.db')
        cursor = conn.cursor()
        
        # Simulate HL7 traffic
        cursor.execute('''
            INSERT INTO traffic_logs 
            (timestamp, src_ip, dst_ip, protocol, packet_size, medical_protocol)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (datetime.now().isoformat(), '192.168.1.100', '192.168.1.200',
              'TCP', 1024, 'hl7'))
        
        # Simulate DICOM traffic
        cursor.execute('''
            INSERT INTO traffic_logs 
            (timestamp, src_ip, dst_ip, protocol, packet_size, medical_protocol)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (datetime.now().isoformat(), '192.168.1.150', '192.168.1.200',
              'TCP', 2048, 'dicom'))
        
        conn.commit()
        conn.close()
        
        self.logger.info("Simulated medical device traffic")
        
    def detect_anomalies(self):
        """Simple anomaly detection"""
        conn = sqlite3.connect('traffic_analysis.db')
        cursor = conn.cursor()
        
        # Check for unusual packet sizes
        cursor.execute('SELECT AVG(packet_size) FROM traffic_logs')
        avg_size = cursor.fetchone()[0] or 1024
        
        cursor.execute('SELECT * FROM traffic_logs WHERE packet_size > ?', (avg_size * 3,))
        large_packets = cursor.fetchall()
        
        for packet in large_packets:
            cursor.execute('''
                INSERT INTO anomalies (timestamp, anomaly_type, description, severity)
                VALUES (?, ?, ?, ?)
            ''', (datetime.now().isoformat(), 'large_packet',
                  f'Unusually large packet from {packet[2]}', 'medium'))
        
        conn.commit()
        conn.close()
        
        if large_packets:
            self.logger.warning(f"Detected {len(large_packets)} anomalous packets")

if __name__ == "__main__":
    analyzer = TrafficAnalyzer()
    
    print("🔍 Starting traffic analysis...")
    
    while True:
        analyzer.simulate_traffic()
        analyzer.detect_anomalies()
        time.sleep(30)
