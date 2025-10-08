#!/usr/bin/env python3
"""
Medical IoT Security Dashboard - Flask Web Application
Author: Mitchele Jebet
"""

from flask import Flask, render_template, render_template_string, jsonify, send_file, make_response, request, redirect, url_for, flash, session
import sqlite3
import json
import tempfile
import os
from datetime import datetime, timedelta
import subprocess
import threading
import time
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'medical_iot_security_2024'  # Change in production

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

class SecurityDashboard:
    def __init__(self):
        self.setup_databases()
        
    def setup_databases(self):
        """Initialize dashboard database"""
        conn = sqlite3.connect('dashboard.db')
        cursor = conn.cursor()
        
        # Users table for basic auth (fixed - removed is_active column reference)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'analyst'
            )
        ''')
        
        # Create default admin user
        admin_hash = generate_password_hash('admin123')  # Change in production
        cursor.execute('''
            INSERT OR IGNORE INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        ''', ('admin', admin_hash, 'admin'))
        
        # Dashboard settings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dashboard_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_name TEXT UNIQUE,
                setting_value TEXT,
                updated_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def get_vulnerability_data(self):
        """Get vulnerability scan results"""
        try:
            if os.path.exists('reports/vulnerability_report.json'):
                with open('reports/vulnerability_report.json', 'r') as f:
                    return json.load(f)
        except:
            pass
        return {"vulnerabilities": [], "summary": {"total": 0, "critical": 0, "high": 0, "medium": 0, "low": 0}}
        
    def get_honeypot_data(self):
        """Get honeypot attack data"""
        try:
            conn = sqlite3.connect('honeypot_logs.db')
            cursor = conn.cursor()
            
            # Recent attacks (last 24 hours)
            cursor.execute('''
                SELECT attack_type, COUNT(*) as count
                FROM attack_logs 
                WHERE datetime(timestamp) > datetime('now', '-1 day')
                GROUP BY attack_type
                ORDER BY count DESC
            ''')
            recent_attacks = dict(cursor.fetchall())
            
            # Top attackers
            cursor.execute('''
                SELECT source_ip, COUNT(*) as count
                FROM attack_logs 
                GROUP BY source_ip 
                ORDER BY count DESC 
                LIMIT 10
            ''')
            top_attackers = dict(cursor.fetchall())
            
            # Attack timeline
            cursor.execute('''
                SELECT DATE(timestamp) as date, COUNT(*) as count
                FROM attack_logs 
                WHERE datetime(timestamp) > datetime('now', '-7 days')
                GROUP BY DATE(timestamp)
                ORDER BY date
            ''')
            timeline = dict(cursor.fetchall())
            
            conn.close()
            
            return {
                "recent_attacks": recent_attacks,
                "top_attackers": top_attackers,
                "timeline": timeline
            }
        except:
            return {"recent_attacks": {}, "top_attackers": {}, "timeline": {}}
            
    def get_traffic_data(self):
        """Get traffic analysis data"""
        try:
            conn = sqlite3.connect('database/traffic_analysis.db')
            cursor = conn.cursor()
            
            # Medical protocol distribution
            cursor.execute('''
                SELECT medical_protocol, COUNT(*) as count
                FROM traffic_logs 
                WHERE medical_protocol IS NOT NULL
                GROUP BY medical_protocol
            ''')
            protocols = dict(cursor.fetchall())
            
            # Anomaly statistics
            cursor.execute('''
                SELECT anomaly_type, COUNT(*) as count
                FROM anomalies 
                GROUP BY anomaly_type
                ORDER BY count DESC
            ''')
            anomalies = dict(cursor.fetchall())
            
            # Traffic volume over time
            cursor.execute('''
                SELECT DATE(timestamp) as date, COUNT(*) as count
                FROM traffic_logs 
                WHERE datetime(timestamp) > datetime('now', '-7 days')
                GROUP BY DATE(timestamp)
                ORDER BY date
            ''')
            volume = dict(cursor.fetchall())
            
            conn.close()
            
            return {
                "protocols": protocols,
                "anomalies": anomalies,
                "volume": volume
            }
        except:
            return {"protocols": {}, "anomalies": {}, "volume": {}}
            
    def get_compliance_data(self):
        """Get HIPAA compliance data"""
        try:
            if os.path.exists('reports/compliance_report.json'):
                with open('reports/compliance_report.json', 'r') as f:
                    return json.load(f)
        except:
            pass
        return {
            "overall_score": 0,
            "categories": {},
            "failed_checks": [],
            "recommendations": []
        }

# Initialize dashboard
dashboard = SecurityDashboard()

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('dashboard.db')
        # Fixed query - removed is_active column reference
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?',
            (username,)
        ).fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):  # user[2] is password_hash
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    """Main dashboard page"""
    # Get all dashboard data
    vuln_data = dashboard.get_vulnerability_data()
    honeypot_data = dashboard.get_honeypot_data()
    traffic_data = dashboard.get_traffic_data()
    compliance_data = dashboard.get_compliance_data()
    
    # Calculate summary statistics
    total_attacks = sum(honeypot_data['recent_attacks'].values())
    total_anomalies = sum(traffic_data['anomalies'].values())
    critical_vulns = vuln_data['summary'].get('critical', 0)
    compliance_score = compliance_data.get('overall_score', 0)
    
    return render_template('dashboard.html', 
                         total_attacks=total_attacks,
                         total_anomalies=total_anomalies,
                         critical_vulns=critical_vulns,
                         compliance_score=compliance_score,
                         vuln_data=vuln_data,
                         honeypot_data=honeypot_data,
                         traffic_data=traffic_data,
                         compliance_data=compliance_data)

# Add favicon route to prevent 404 errors
@app.route('/favicon.ico')
def favicon():
    return '', 204  # No content

@app.route('/api/vulnerabilities')
@login_required
def api_vulnerabilities():
    """API endpoint for vulnerability data"""
    return jsonify(dashboard.get_vulnerability_data())

@app.route('/api/attacks')
@login_required
def api_attacks():
    """API endpoint for attack data"""
    return jsonify(dashboard.get_honeypot_data())

@app.route('/api/traffic')
@login_required
def api_traffic():
    """API endpoint for traffic data"""
    return jsonify(dashboard.get_traffic_data())

@app.route('/api/compliance')
@login_required
def api_compliance():
    """API endpoint for compliance data"""
    return jsonify(dashboard.get_compliance_data())

@app.route('/vulnerabilities')
@login_required
def vulnerabilities():
    """Vulnerability details page"""
    vuln_data = dashboard.get_vulnerability_data()
    return render_template('vulnerabilities.html', data=vuln_data)

@app.route('/security-reports')
@login_required
def security_reports():
    try:
        # Load the actual report files
        reports_dir = os.path.join(os.path.dirname(__file__), 'reports')
        report_files = []
        
        # Load compliance report
        compliance_file = os.path.join(reports_dir, 'compliance_report.json')
        if os.path.exists(compliance_file):
            with open(compliance_file, 'r') as f:
                compliance_data = json.load(f)
                report_files.append({
                    'id': compliance_data.get('scan_id', 'COMP-001'),
                    'type': 'HIPAA Compliance',
                    'device': 'All Devices',
                    'severity': 'Medium' if compliance_data.get('overall_score', 0) < 80 else 'Low',
                    'timestamp': compliance_data.get('timestamp', '2025-09-09T13:27:54'),
                    'status': 'Completed',
                    'score': compliance_data.get('overall_score', 0)
                })
        
        # Load vulnerability report
        vuln_file = os.path.join(reports_dir, 'vulnerability_report.json')
        if os.path.exists(vuln_file):
            with open(vuln_file, 'r') as f:
                vuln_data = json.load(f)
                severity = 'Critical' if vuln_data.get('summary', {}).get('critical', 0) > 0 else 'High'
                report_files.append({
                    'id': vuln_data.get('scan_id', 'VULN-001'),
                    'type': 'Vulnerability Scan',
                    'device': vuln_data.get('target', 'Unknown'),
                    'severity': severity,
                    'timestamp': vuln_data.get('timestamp', '2025-09-09T13:27:54'),
                    'status': 'Completed',
                    'total_vulns': vuln_data.get('summary', {}).get('total', 0)
                })
        
        # Calculate summary statistics
        total_reports = len(report_files)
        critical_findings = sum(1 for r in report_files if r.get('severity') == 'Critical')
        
        # Get compliance score from compliance report
        compliance_score = 78  # default
        if report_files:
            for report in report_files:
                if report['type'] == 'HIPAA Compliance':
                    compliance_score = report.get('score', 78)
                    break
        
        # Calculate hours since last scan
        last_scan_hours = 2  # default
        if report_files:
            # Parse the most recent timestamp
            try:
                from datetime import datetime, timedelta
                latest_time = datetime.fromisoformat(report_files[-1]['timestamp'].replace('Z', '+00:00'))
                now = datetime.now()
                diff = now - latest_time.replace(tzinfo=None)
                last_scan_hours = max(1, int(diff.total_seconds() / 3600))
            except:
                last_scan_hours = 2
        
        # Create the reports dictionary that the template expects
        reports_data = {
            'total_reports': total_reports,
            'critical_findings': critical_findings,
            'compliance_score': compliance_score,
            'last_scan_hours': last_scan_hours,
            'report_list': report_files  # The actual list of reports
        }
        
        return render_template('reports.html', reports=reports_data)
        
    except Exception as e:
        print(f"Error loading security reports: {e}")
        # Return default data structure if there's an error
        default_reports = {
            'total_reports': 0,
            'critical_findings': 0,
            'compliance_score': 0,
            'last_scan_hours': 0,
            'report_list': []
        }
        return render_template('reports.html', reports=default_reports)
#def security_reports():
    """Security reports page"""
    # List available reports
#    reports = []
#    if os.path.exists('reports'):
#        for filename in os.listdir('reports'):
#            if filename.endswith('.json'):
#                reports.append({
#                    'name': filename,
#                    'path': f'reports/{filename}',
#                    'modified': datetime.fromtimestamp(
#                        os.path.getmtime(f'reports/{filename}')
#                    ).strftime('%Y-%m-%d %H:%M:%S')
#                })
    
#    return render_template('reports.html', reports=reports)
@app.route('/download-report/<report_id>')
@require_auth
def download_report(report_id):
    """Generate and download a detailed security report"""
    try:
        reports_dir = os.path.join(os.path.dirname(__file__), 'reports')
        
        # Determine report type and load appropriate data
        if report_id.startswith('HIPAA') or report_id.startswith('COMP'):
            report_data = generate_compliance_report_detail(reports_dir, report_id)
            filename = f"hipaa_compliance_report_{report_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        elif report_id.startswith('VULN'):
            report_data = generate_vulnerability_report_detail(reports_dir, report_id)
            filename = f"vulnerability_report_{report_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        else:
            report_data = generate_comprehensive_report(reports_dir, report_id)
            filename = f"security_report_{report_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        json.dump(report_data, temp_file, indent=2, default=str)
        temp_file.close()
        
        # Send file and clean up
        response = send_file(
            temp_file.name,
            as_attachment=True,
            download_name=filename,
            mimetype='application/json'
        )
        
        # Clean up temp file after sending
        @response.call_on_close
        def cleanup():
            try:
                os.unlink(temp_file.name)
            except:
                pass
        
        return response
        
    except Exception as e:
        print(f"Error downloading report {report_id}: {e}")
        return jsonify({'error': 'Failed to generate report'}), 500

def generate_compliance_report_detail(reports_dir, report_id):
    """Generate detailed HIPAA compliance report"""
    compliance_file = os.path.join(reports_dir, 'compliance_report.json')
    
    # Load existing data if available
    base_data = {}
    if os.path.exists(compliance_file):
        with open(compliance_file, 'r') as f:
            base_data = json.load(f)
    
    # Enhanced compliance report
    detailed_report = {
        "report_metadata": {
            "report_id": report_id,
            "report_type": "HIPAA Compliance Assessment",
            "generation_timestamp": datetime.now().isoformat(),
            "version": "2.1",
            "assessor": "Medical IoT Security Scanner",
            "scope": "Comprehensive HIPAA Security Rule Assessment"
        },
        "executive_summary": {
            "overall_score": base_data.get('overall_score', 78),
            "compliance_status": "Partial Compliance" if base_data.get('overall_score', 78) < 90 else "Compliant",
            "critical_issues": len([c for c in base_data.get('failed_checks', []) if 'critical' in c.lower()]),
            "total_controls_assessed": 48,
            "controls_passed": 45 - len(base_data.get('failed_checks', [])),
            "controls_failed": len(base_data.get('failed_checks', [])),
            "risk_level": "Medium" if base_data.get('overall_score', 78) > 70 else "High"
        },
        "detailed_assessment": {
            "administrative_safeguards": {
                "score": 85,
                "controls": {
                    "security_officer": {"status": "Pass", "evidence": "Designated security officer assigned"},
                    "workforce_training": {"status": "Pass", "evidence": "Annual security training completed"},
                    "access_management": {"status": "Fail", "evidence": "User access reviews overdue", "remediation": "Conduct quarterly access reviews"},
                    "contingency_plan": {"status": "Pass", "evidence": "Disaster recovery plan in place"}
                }
            },
            "physical_safeguards": {
                "score": base_data.get('categories', {}).get('access_control', 70),
                "controls": {
                    "facility_access": {"status": "Pass", "evidence": "Biometric access controls implemented"},
                    "workstation_use": {"status": "Pass", "evidence": "Workstations secured and monitored"},
                    "device_controls": {"status": "Partial", "evidence": "Some IoT devices lack physical security", "remediation": "Install tamper-evident seals"}
                }
            },
            "technical_safeguards": {
                "score": base_data.get('categories', {}).get('encryption', 85),
                "controls": {
                    "access_control": {"status": "Pass", "evidence": "Role-based access implemented"},
                    "audit_controls": {"status": "Fail", "evidence": base_data.get('failed_checks', ['Missing audit logs'])[0] if base_data.get('failed_checks') else "Audit logging incomplete"},
                    "integrity": {"status": "Pass", "evidence": "Data integrity checks in place"},
                    "person_authentication": {"status": "Pass", "evidence": "Multi-factor authentication enabled"},
                    "transmission_security": {"status": "Fail" if any('encryption' in check.lower() for check in base_data.get('failed_checks', [])) else "Pass", "evidence": "Encryption status varies by system"}
                }
            }
        },
        "vulnerabilities_identified": [
            {
                "id": "HIPAA-001",
                "category": "Technical Safeguards",
                "severity": "High",
                "description": "Weak encryption algorithms detected in patient data transmission",
                "affected_systems": ["Patient Monitor Network", "IV Pump Communications"],
                "risk_impact": "Potential unauthorized access to PHI during transmission",
                "remediation": "Upgrade to AES-256 encryption for all PHI transmissions",
                "timeline": "30 days",
                "responsible_party": "IT Security Team"
            },
            {
                "id": "HIPAA-002", 
                "category": "Administrative Safeguards",
                "severity": "Medium",
                "description": "Incomplete audit logs for patient data access",
                "affected_systems": ["EHR System", "Medical Device Network"],
                "risk_impact": "Inability to track unauthorized PHI access",
                "remediation": "Implement comprehensive audit logging across all systems",
                "timeline": "45 days",
                "responsible_party": "System Administrator"
            }
        ],
        "recommendations": [
            {
                "priority": "High",
                "category": "Encryption",
                "recommendation": "Implement end-to-end encryption for all medical device communications",
                "justification": "Prevents interception of sensitive patient data",
                "estimated_effort": "2-3 weeks",
                "cost_estimate": "Medium"
            },
            {
                "priority": "High", 
                "category": "Audit Logging",
                "recommendation": "Deploy centralized logging solution for all PHI access",
                "justification": "Required for HIPAA compliance and incident response",
                "estimated_effort": "1-2 weeks",
                "cost_estimate": "Low"
            },
            {
                "priority": "Medium",
                "category": "Access Control",
                "recommendation": "Implement quarterly access reviews",
                "justification": "Ensures minimum necessary access principle",
                "estimated_effort": "Ongoing",
                "cost_estimate": "Low"
            }
        ],
        "compliance_roadmap": {
            "immediate_actions": [
                "Enable audit logging on all systems",
                "Review and update encryption policies"
            ],
            "short_term": [
                "Upgrade encryption algorithms",
                "Conduct access review",
                "Update incident response procedures"
            ],
            "long_term": [
                "Implement automated compliance monitoring",
                "Establish regular penetration testing schedule"
            ]
        },
        "appendices": {
            "tested_systems": [
                "Patient Monitoring Network (192.168.1.100-120)",
                "Medical Device Management System",
                "Electronic Health Records System",
                "Infusion Pump Network"
            ],
            "compliance_framework": "HIPAA Security Rule (45 CFR §164.300-318)",
            "assessment_methodology": "NIST Cybersecurity Framework mapping to HIPAA requirements",
            "tools_used": ["Medical IoT Security Scanner", "Network Analysis Tools", "Compliance Assessment Framework"]
        }
    }
    
    return detailed_report

def generate_vulnerability_report_detail(reports_dir, report_id):
    """Generate detailed vulnerability assessment report"""
    vuln_file = os.path.join(reports_dir, 'vulnerability_report.json')
    
    # Load existing data
    base_data = {}
    if os.path.exists(vuln_file):
        with open(vuln_file, 'r') as f:
            base_data = json.load(f)
    
    detailed_report = {
        "report_metadata": {
            "report_id": report_id,
            "report_type": "Vulnerability Assessment Report",
            "generation_timestamp": datetime.now().isoformat(),
            "version": "3.2",
            "scanner": "Medical IoT Security Scanner v2.1",
            "target_scope": base_data.get('target', '192.168.1.100') + "/24"
        },
        "executive_summary": {
            "total_vulnerabilities": base_data.get('summary', {}).get('total', 5),
            "critical_count": base_data.get('summary', {}).get('critical', 1),
            "high_count": base_data.get('summary', {}).get('high', 2),
            "medium_count": base_data.get('summary', {}).get('medium', 1),
            "low_count": base_data.get('summary', {}).get('low', 1),
            "overall_risk_score": "8.5/10",
            "compliance_impact": "High - Critical vulnerabilities affect HIPAA compliance"
        },
        "scan_details": {
            "scan_start": base_data.get('timestamp', datetime.now().isoformat()),
            "scan_duration": "45 minutes",
            "hosts_discovered": 15,
            "hosts_scanned": 15,
            "services_identified": 47,
            "scan_coverage": "95%"
        },
        "detailed_vulnerabilities": [
            {
                "vulnerability_id": "VULN-001",
                "cve_id": base_data.get('vulnerabilities', [{}])[0].get('cve_id', 'CVE-2024-1234'),
                "title": "SQL Injection in Medical Device API",
                "severity": "Critical",
                "cvss_score": "9.8",
                "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                "description": "The medical device API endpoint /api/patient-data contains a SQL injection vulnerability that allows unauthenticated attackers to extract sensitive patient information from the database.",
                "affected_system": {
                    "ip_address": base_data.get('target', '192.168.1.100'),
                    "hostname": "medical-device-01.hospital.local",
                    "service": "HTTP API",
                    "port": base_data.get('vulnerabilities', [{}])[0].get('port', 8080),
                    "device_type": "Patient Monitoring System"
                },
                "technical_details": {
                    "vulnerable_parameter": "patient_id",
                    "payload": "' OR '1'='1' UNION SELECT username,password FROM users--",
                    "evidence": "SQL error messages revealed database structure",
                    "request_example": "GET /api/patient-data?patient_id=' OR 1=1--"
                },
                "business_impact": {
                    "confidentiality": "High - Access to patient medical records",
                    "integrity": "High - Potential data modification",
                    "availability": "Medium - Possible database corruption",
                    "hipaa_impact": "Critical - Unauthorized PHI access"
                },
                "remediation": {
                    "immediate": "Disable vulnerable API endpoint",
                    "permanent": "Implement parameterized queries and input validation",
                    "verification": "Re-test after patching",
                    "timeline": "7 days"
                }
            },
            {
                "vulnerability_id": "VULN-002",
                "cve_id": "CVE-2024-5678",
                "title": "Default Credentials on Infusion Pump",
                "severity": "High",
                "cvss_score": "8.1",
                "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N",
                "description": "Infusion pump device accessible via Telnet with default administrator credentials (admin/admin).",
                "affected_system": {
                    "ip_address": "192.168.1.105",
                    "hostname": "infusion-pump-05",
                    "service": "Telnet",
                    "port": 23,
                    "device_type": "B. Braun Infusion Pump"
                },
                "technical_details": {
                    "authentication_method": "Username/Password",
                    "default_credentials": "admin/admin",
                    "access_level": "Administrative",
                    "exposed_functions": ["Drug dosage configuration", "Patient data access", "System settings"]
                },
                "business_impact": {
                    "confidentiality": "High - Patient medication data exposed",
                    "integrity": "Critical - Drug dosage manipulation possible",
                    "availability": "Medium - Device disruption possible",
                    "patient_safety": "Critical - Potential medication errors"
                },
                "remediation": {
                    "immediate": "Change default passwords on all infusion pumps",
                    "permanent": "Implement strong password policy and disable Telnet",
                    "verification": "Scan for default credentials monthly",
                    "timeline": "3 days"
                }
            }
        ],
        "network_analysis": {
            "open_ports_summary": {
                "total_open_ports": 47,
                "high_risk_ports": ["23 (Telnet)", "135 (RPC)", "445 (SMB)"],
                "medical_device_ports": ["8080 (Device API)", "502 (Modbus)", "2404 (Device Management)"]
            },
            "service_inventory": [
                {"service": "HTTP", "port": 80, "hosts": 8, "version": "Various"},
                {"service": "HTTPS", "port": 443, "hosts": 6, "version": "Various"},
                {"service": "Telnet", "port": 23, "hosts": 3, "version": "Various"},
                {"service": "Device API", "port": 8080, "hosts": 5, "version": "Custom"}
            ]
        },
        "risk_assessment": {
            "overall_risk": "High",
            "key_risk_factors": [
                "Critical vulnerabilities in patient-facing systems",
                "Default credentials on medical devices",
                "Unencrypted communications",
                "Insufficient access controls"
            ],
            "regulatory_implications": "HIPAA violations likely due to PHI exposure risk",
            "patient_safety_impact": "High - Direct impact on patient care systems"
        },
        "remediation_priority": [
            {
                "priority": 1,
                "vulnerability": "SQL Injection (VULN-001)",
                "justification": "Critical severity with direct PHI access",
                "timeline": "Immediate (24-48 hours)"
            },
            {
                "priority": 2, 
                "vulnerability": "Default Credentials (VULN-002)",
                "justification": "High risk to patient safety",
                "timeline": "3 days"
            }
        ],
        "testing_methodology": {
            "scan_types": ["Port Scan", "Vulnerability Scan", "Authentication Testing", "Web Application Testing"],
            "tools_used": ["Nmap", "OpenVAS", "Custom Medical Device Scanner"],
            "limitations": "Testing performed during maintenance window to avoid disruption"
        }
    }
    
    return detailed_report

def generate_comprehensive_report(reports_dir, report_id):
    """Generate comprehensive security report combining all assessments"""
    # This combines vulnerability and compliance data into one report
    vuln_data = generate_vulnerability_report_detail(reports_dir, f"VULN-{report_id}")
    comp_data = generate_compliance_report_detail(reports_dir, f"HIPAA-{report_id}")
    
    comprehensive_report = {
        "report_metadata": {
            "report_id": report_id,
            "report_type": "Comprehensive Security Assessment",
            "generation_timestamp": datetime.now().isoformat(),
            "version": "1.0",
            "scope": "Medical IoT Infrastructure Security Review"
        },
        "executive_summary": {
            "vulnerability_summary": vuln_data["executive_summary"],
            "compliance_summary": comp_data["executive_summary"],
            "overall_security_posture": "Needs Improvement",
            "critical_actions_required": 3
        },
        "vulnerability_assessment": vuln_data,
        "compliance_assessment": comp_data,
        "integrated_recommendations": [
            "Immediate patching of critical vulnerabilities",
            "Comprehensive audit logging implementation", 
            "Encryption upgrade across all systems",
            "Regular security assessments"
        ]
    }
    
    return comprehensive_report
@app.route('/compliance')
@login_required
def compliance():
    """HIPAA compliance page"""
    compliance_data = dashboard.get_compliance_data()
    return render_template('compliance.html', data=compliance_data)

@app.route('/traffic-analysis')
@login_required
def traffic_analysis():
    """Traffic analysis page"""
    traffic_data = dashboard.get_traffic_data()
    return render_template('traffic.html', data=traffic_data)

@app.route('/start-scan', methods=['POST'])
@login_required
def start_scan():
    """Start security scan"""
    target_ip = request.form.get('target_ip', '127.0.0.1')
    scan_type = request.form.get('scan_type', 'vulnerability')
    
    def run_scan():
        if scan_type == 'vulnerability':
            subprocess.run([
                'python3', 'security_testing/vulnerability_scanner.py',
                '--target', target_ip
            ])
        elif scan_type == 'compliance':
            subprocess.run([
                'python3', 'compliance/hipaa_compliance_checker.py',
                '--target', target_ip
            ])
    
    # Run scan in background
    scan_thread = threading.Thread(target=run_scan)
    scan_thread.daemon = True
    scan_thread.start()
    
    flash(f'{scan_type.title()} scan started for {target_ip}', 'success')
    return redirect(url_for('index'))

@app.route('/download-report/<filename>')
@login_required
def download_report(filename):
    """Download report file"""
    try:
        with open(f'reports/{filename}', 'r') as f:
            content = f.read()
        
        response = app.response_class(
            response=content,
            status=200,
            mimetype='application/json',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )
        return response
    except Exception as e:
        flash(f'Error downloading report: {e}', 'error')
        return redirect(url_for('security_reports'))

# Error handlers (fixed)
@app.errorhandler(404)
def not_found_error(error):
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head><title>404 - Page Not Found</title></head>
    <body>
        <h1>Page Not Found</h1>
        <p>The page you requested could not be found.</p>
        <a href="{{ url_for('index') }}">Return to Dashboard</a>
    </body>
    </html>
    '''), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head><title>500 - Internal Server Error</title></head>
    <body>
        <h1>Internal Server Error</h1>
        <p>An internal error occurred. Please try again later.</p>
        <a href="{{ url_for('index') }}">Return to Dashboard</a>
    </body>
    </html>
    '''), 500

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('reports', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    # Create sample reports if they don't exist
    def create_sample_reports():
        sample_vuln_report = {
            "scan_id": "VULN-2025-001",
            "timestamp": datetime.now().isoformat(),
            "target": "192.168.1.100",
            "summary": {
                "total": 5,
                "critical": 1,
                "high": 2,
                "medium": 1,
                "low": 1
            },
            "vulnerabilities": [
                {
                    "cve_id": "CVE-2024-1234",
                    "severity": "critical",
                    "description": "SQL Injection in medical device API",
                    "port": 8080,
                    "service": "HTTP"
                }
            ]
        }
        
        sample_compliance_report = {
            "scan_id": "HIPAA-2025-001",
            "timestamp": datetime.now().isoformat(),
            "overall_score": 78,
            "categories": {
                "encryption": 85,
                "authentication": 90,
                "access_control": 70,
                "audit_logging": 65,
                "data_integrity": 80
            },
            "failed_checks": [
                "Weak encryption algorithm detected",
                "Missing audit logs for patient data access"
            ]
        }
        
        if not os.path.exists('reports/vulnerability_report.json'):
            with open('reports/vulnerability_report.json', 'w') as f:
                json.dump(sample_vuln_report, f, indent=2)
                
        if not os.path.exists('reports/compliance_report.json'):
            with open('reports/compliance_report.json', 'w') as f:
                json.dump(sample_compliance_report, f, indent=2)
    
    create_sample_reports()
    
    print("🌐 Starting Medical IoT Security Dashboard...")
    print("📊 Dashboard available at: http://localhost:5000")
    print("🔐 Default login: admin / admin123")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
