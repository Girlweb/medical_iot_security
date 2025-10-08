#!/usr/bin/env python3
"""Database initialization script for Medical IoT Security Dashboard"""

import sqlite3
import os
from datetime import datetime
import bcrypt

def create_main_database():
    """Create main application database with proper schema"""
    os.makedirs('database', exist_ok=True)
    conn = sqlite3.connect('database/dashboard.db')
    cursor = conn.cursor()
    
    # Drop existing users table if it exists to recreate with email column
    cursor.execute('DROP TABLE IF EXISTS users')
    
    # Users table with email column
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TEXT,
            last_login TEXT,
            failed_attempts INTEGER DEFAULT 0,
            locked_until TEXT
        )
    ''')
    
    # Sessions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            created_at TEXT,
            expires_at TEXT,
            ip_address TEXT,
            user_agent TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # System settings
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT,
            updated_by INTEGER,
            FOREIGN KEY (updated_by) REFERENCES users (id)
        )
    ''')
    
    # Hash the default password
    password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    # Insert default admin user
    cursor.execute('''
        INSERT INTO users (username, email, password_hash, role, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', ('admin', 'admin@medical-iot.local', password_hash, 'admin', datetime.now().isoformat()))
    
    # Insert default settings
    default_settings = [
        ('scan_interval', '300'),
        ('compliance_threshold', '70'),
        ('alert_email', 'alerts@medical-iot.local'),
        ('max_login_attempts', '5'),
        ('session_timeout', '3600')
    ]
    
    for key, value in default_settings:
        cursor.execute('''
            INSERT OR IGNORE INTO settings (key, value, updated_at)
            VALUES (?, ?, ?)
        ''', (key, value, datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    print("✅ Main database initialized with proper schema")

def create_specialized_databases():
    """Create specialized databases for different components"""
    
    # Initialize honeypot database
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
    
    # Initialize traffic analysis database
    conn = sqlite3.connect('database/traffic_analysis.db')
    cursor = conn.cursor()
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
    
    # Initialize vulnerability database
    conn = sqlite3.connect('database/vulnerabilities.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vulnerabilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            target_ip TEXT,
            vulnerability_type TEXT,
            severity TEXT,
            description TEXT,
            cve_id TEXT,
            remediation TEXT,
            status TEXT DEFAULT 'open',
            risk_score INTEGER
        )
    ''')
    conn.commit()
    conn.close()
    
    # Initialize compliance database
    conn = sqlite3.connect('database/compliance.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS compliance_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            target_ip TEXT,
            overall_score REAL,
            encryption_score INTEGER,
            authentication_score INTEGER,
            access_control_score INTEGER,
            audit_logging_score INTEGER,
            data_integrity_score INTEGER,
            framework TEXT DEFAULT 'HIPAA'
        )
    ''')
    conn.commit()
    conn.close()
    
    print("✅ All specialized databases initialized")

if __name__ == "__main__":
    create_main_database()
    create_specialized_databases()
    print("🗄️ Database initialization completed successfully")
