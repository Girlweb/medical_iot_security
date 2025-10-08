#!/usr/bin/env python3
"""
Medical IoT Security Database Models
"""
import sqlite3
from datetime import datetime
import json
import os

class DatabaseManager:
    def __init__(self, db_path=None):
        if db_path is None:
            # Find the project root directory
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)  # Go up one level from database/
            self.db_path = os.path.join(project_root, "database", "medical_security.db")
        else:
            self.db_path = db_path
        
        # Ensure the database directory exists
        db_dir = os.path.dirname(self.db_path)
        os.makedirs(db_dir, exist_ok=True)
        
        print(f"📁 Database path: {self.db_path}")
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """Initialize database tables"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Devices table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT UNIQUE NOT NULL,
                    device_type TEXT NOT NULL,
                    ip_address TEXT,
                    port INTEGER,
                    status TEXT DEFAULT 'active',
                    last_heartbeat TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    firmware_version TEXT,
                    manufacturer TEXT DEFAULT 'MediSim Corp',
                    model TEXT,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Device events table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS device_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    event_type TEXT NOT NULL,
                    event_data TEXT,
                    severity TEXT DEFAULT 'INFO',
                    FOREIGN KEY (device_id) REFERENCES devices (device_id)
                )
            ''')
            
            # Security findings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS security_findings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    vulnerability_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'OPEN',
                    remediation TEXT,
                    FOREIGN KEY (device_id) REFERENCES devices (device_id)
                )
            ''')
            
            # Network traffic table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS network_traffic (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    source_ip TEXT,
                    destination_ip TEXT,
                    source_port INTEGER,
                    destination_port INTEGER,
                    protocol TEXT,
                    packet_size INTEGER,
                    payload TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            print("✅ Database initialized successfully!")
            
        except Exception as e:
            print(f"❌ Database initialization error: {e}")
            print(f"❌ Attempted database path: {self.db_path}")
            raise
    
    def register_device(self, device_id, device_type, ip_address, port=None, metadata=None):
        """Register a new device"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            metadata_json = json.dumps(metadata) if metadata else None
            
            cursor.execute('''
                INSERT OR REPLACE INTO devices 
                (device_id, device_type, ip_address, port, metadata, last_heartbeat)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (device_id, device_type, ip_address, port, metadata_json))
            
            conn.commit()
            conn.close()
            print(f"📝 Device registered: {device_id}")
            
        except Exception as e:
            print(f"❌ Error registering device: {e}")
    
    def log_event(self, device_id, event_type, event_data, severity="INFO"):
        """Log a device event"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO device_events (device_id, event_type, event_data, severity)
                VALUES (?, ?, ?, ?)
            ''', (device_id, event_type, event_data, severity))
            
            # Update device heartbeat
            cursor.execute('''
                UPDATE devices SET last_heartbeat = CURRENT_TIMESTAMP 
                WHERE device_id = ?
            ''', (device_id,))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error logging event: {e}")
    
    def get_device_status(self, device_id):
        """Get device status"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM devices WHERE device_id = ?
            ''', (device_id,))
            
            result = cursor.fetchone()
            conn.close()
            return result
            
        except Exception as e:
            print(f"❌ Error getting device status: {e}")
            return None
    
    def get_recent_events(self, device_id, limit=50):
        """Get recent events for a device"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT timestamp, event_type, event_data, severity
                FROM device_events 
                WHERE device_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (device_id, limit))
            
            results = cursor.fetchall()
            conn.close()
            return results
            
        except Exception as e:
            print(f"❌ Error getting recent events: {e}")
            return []
    
    def log_security_finding(self, device_id, vulnerability_type, severity, description, remediation=None):
        """Log a security finding"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO security_findings 
                (device_id, vulnerability_type, severity, description, remediation)
                VALUES (?, ?, ?, ?, ?)
            ''', (device_id, vulnerability_type, severity, description, remediation))
            
            conn.commit()
            conn.close()
            print(f"🔍 Security finding logged: {vulnerability_type} ({severity})")
            
        except Exception as e:
            print(f"❌ Error logging security finding: {e}")
