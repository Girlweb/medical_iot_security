#!/usr/bin/env python3
"""Advanced Medical Traffic Analyzer"""

import sqlite3
import time
import logging
from datetime import datetime, timedelta
import json
import random
import os

class AdvancedTrafficAnalyzer:
    def __init__(self):
        self.setup_logging()
        self.setup_database()
        self.medical_protocols = ['hl7', 'dicom', 'fhir', 'mqtt', 'http']
        
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('traffic_analysis.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def setup_database(self):
        os.makedirs('database', exist_ok=True)
        conn = sqlite3.connect('database/traffic_analysis.db')
        cursor = conn.cursor()
        
        # Traffic logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS traffic_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                src_ip TEXT,
                dst_ip TEXT,
                protocol TEXT,
                packet_size INTEGER,
                medical_protocol TEXT,
                encrypted BOOLEAN,
                anomaly_score REAL
            )
        ''')
        
        # Anomalies table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS anomalies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                anomaly_type TEXT,
                description TEXT,
                severity TEXT,
                source_ip TEXT,
                resolved BOOLEAN DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def simulate_medical_traffic(self):
        """Generate realistic medical device traffic patterns"""
        conn = sqlite3.connect('database/traffic_analysis.db')
        cursor = conn.cursor()
        
        # Medical device IP ranges
        device_ips = [
            '192.168.100.10',  # Infusion pump
            '192.168.100.11',  # Patient monitor
            '192.168.100.12',  # Imaging device
            '192.168.100.13',  # EMR server
            '192.168.100.14',  # Nurse station
        ]
        
        # Generate 10 traffic entries
        for _ in range(10):
            src_ip = random.choice(device_ips)
            dst_ip = random.choice(device_ips)
            while dst_ip == src_ip:  # Ensure different source and destination
                dst_ip = random.choice(device_ips)
            
            protocol = random.choice(['TCP', 'UDP', 'HTTP', 'HTTPS'])
            medical_protocol = random.choice(self.medical_protocols)
            packet_size = random.randint(64, 1500)
            encrypted = random.choice([True, False])
            anomaly_score = random.uniform(0.0, 1.0)
            
            cursor.execute('''
                INSERT INTO traffic_logs 
                (timestamp, src_ip, dst_ip, protocol, packet_size, medical_protocol, encrypted, anomaly_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (datetime.now().isoformat(), src_ip, dst_ip, protocol, 
                  packet_size, medical_protocol, encrypted, anomaly_score))
        
        conn.commit()
        conn.close()
        self.logger.info("Generated medical device traffic simulation")
        
    def detect_anomalies(self):
        """Advanced anomaly detection for medical traffic"""
        conn = sqlite3.connect('database/traffic_analysis.db')
        cursor = conn.cursor()
        
        # Check for unusual traffic patterns
        cursor.execute('''
            SELECT src_ip, COUNT(*) as packet_count 
            FROM traffic_logs 
            WHERE timestamp > datetime('now', '-1 hour')
            GROUP BY src_ip
            HAVING packet_count > 100
        ''')
        high_volume_sources = cursor.fetchall()
        
        for src_ip, count in high_volume_sources:
            cursor.execute('''
                INSERT INTO anomalies (timestamp, anomaly_type, description, severity, source_ip)
                VALUES (?, ?, ?, ?, ?)
            ''', (datetime.now().isoformat(), 'high_volume_traffic',
                  f'Unusual high traffic volume from {src_ip}: {count} packets/hour', 
                  'high', src_ip))
        
        # Check for unencrypted medical data
        cursor.execute('''
            SELECT src_ip, dst_ip, COUNT(*) as unencrypted_count
            FROM traffic_logs 
            WHERE encrypted = 0 AND medical_protocol IN ('hl7', 'dicom', 'fhir')
            AND timestamp > datetime('now', '-1 hour')
            GROUP BY src_ip, dst_ip
        ''')
        unencrypted_medical = cursor.fetchall()
        
        for src_ip, dst_ip, count in unencrypted_medical:
            cursor.execute('''
                INSERT INTO anomalies (timestamp, anomaly_type, description, severity, source_ip)
                VALUES (?, ?, ?, ?, ?)
            ''', (datetime.now().isoformat(), 'unencrypted_medical_data',
                  f'Unencrypted medical data transmission from {src_ip} to {dst_ip}', 
                  'critical', src_ip))
        
        conn.commit()
        conn.close()
        
        if high_volume_sources or unencrypted_medical:
            self.logger.warning(f"Detected {len(high_volume_sources + unencrypted_medical)} traffic anomalies")
            
    def generate_report(self):
        """Generate traffic analysis report"""
        conn = sqlite3.connect('database/traffic_analysis.db')
        cursor = conn.cursor()
        
        # Get traffic statistics
        cursor.execute('SELECT COUNT(*) FROM traffic_logs')
        total_packets = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM traffic_logs WHERE encrypted = 1')
        encrypted_packets = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM anomalies WHERE resolved = 0')
        active_anomalies = cursor.fetchone()[0]
        
        cursor.execute('''
            SELECT medical_protocol, COUNT(*) as count 
            FROM traffic_logs 
            GROUP BY medical_protocol 
            ORDER BY count DESC
        ''')
        protocol_stats = cursor.fetchall()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_packets': total_packets,
            'encryption_rate': (encrypted_packets / total_packets * 100) if total_packets > 0 else 0,
            'active_anomalies': active_anomalies,
            'protocol_distribution': dict(protocol_stats),
            'recommendations': []
        }
        
        # Generate recommendations
        if report['encryption_rate'] < 80:
            report['recommendations'].append("Increase encryption rate for medical data transmissions")
        
        if active_anomalies > 5:
            report['recommendations'].append("Investigate and resolve active traffic anomalies")
        
        conn.close()
        
        # Save report
        os.makedirs('reports', exist_ok=True)
        with open('reports/traffic_analysis_report.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        return report

def main():
    analyzer = AdvancedTrafficAnalyzer()
    
    print("📊 Starting Advanced Medical Traffic Analysis...")
    print("🔍 Monitoring medical device communications")
    
    try:
        while True:
            analyzer.simulate_medical_traffic()
            analyzer.detect_anomalies()
            
            # Generate report every 10 cycles
            if random.randint(1, 10) == 1:
                report = analyzer.generate_report()
                print(f"📋 Report generated: {report['total_packets']} packets analyzed")
            
            time.sleep(30)  # Analyze every 30 seconds
            
    except KeyboardInterrupt:
        print("\n⏹️ Stopping traffic analysis...")
        final_report = analyzer.generate_report()
        print(f"📊 Final Report: {final_report['total_packets']} total packets")

if __name__ == "__main__":
    main()
