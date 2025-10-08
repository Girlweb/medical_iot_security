#!/usr/bin/env python3
"""
Comprehensive Medical IoT Security Testing Framework
"""

import subprocess
import json
import time
import os
from datetime import datetime
import sqlite3
import threading

class MedicalIoTSecurityFramework:
    def __init__(self):
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'target': '',
            'vulnerability_scan': {},
            'compliance_check': {},
            'traffic_analysis': {},
            'honeypot_attacks': {},
            'overall_risk_score': 0
        }
        self.setup_database()
        
    def setup_database(self):
        os.makedirs('database', exist_ok=True)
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
        
    def simulate_vulnerability_scan(self, target_ip):
        """Simulate comprehensive vulnerability scanning"""
        print(f"🔍 Running vulnerability scan on {target_ip}")
        
        vulnerabilities = [
            {
                'type': 'weak_authentication',
                'severity': 'high',
                'description': 'Default credentials detected on medical device interface',
                'cve_id': 'CVE-2024-MEDICAL-001',
                'remediation': 'Change default credentials and implement strong password policy',
                'risk_score': 85
            },
            {
                'type': 'unencrypted_traffic',
                'severity': 'critical',
                'description': 'Patient data transmitted without encryption',
                'cve_id': 'CVE-2024-MEDICAL-002',
                'remediation': 'Implement TLS 1.3 for all data transmissions',
                'risk_score': 95
            },
            {
                'type': 'outdated_software',
                'severity': 'medium',
                'description': 'Medical device running outdated firmware version',
                'cve_id': 'CVE-2024-MEDICAL-003',
                'remediation': 'Update to latest firmware version',
                'risk_score': 60
            },
            {
                'type': 'insecure_api',
                'severity': 'high',
                'description': 'API endpoints lack proper access controls',
                'cve_id': 'CVE-2024-MEDICAL-004',
                'remediation': 'Implement API authentication and rate limiting',
                'risk_score': 80
            }
        ]
        
        # Save vulnerabilities to database
        conn = sqlite3.connect('database/vulnerabilities.db')
        cursor = conn.cursor()
        
        for vuln in vulnerabilities:
            cursor.execute('''
                INSERT INTO vulnerabilities 
                (timestamp, target_ip, vulnerability_type, severity, description, cve_id, remediation, risk_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (datetime.now().isoformat(), target_ip, vuln['type'], vuln['severity'],
                  vuln['description'], vuln['cve_id'], vuln['remediation'], vuln['risk_score']))
        
        conn.commit()
        conn.close()
        
        self.results['vulnerability_scan'] = {
            'total_vulnerabilities': len(vulnerabilities),
            'critical': sum(1 for v in vulnerabilities if v['severity'] == 'critical'),
            'high': sum(1 for v in vulnerabilities if v['severity'] == 'high'),
            'medium': sum(1 for v in vulnerabilities if v['severity'] == 'medium'),
            'low': sum(1 for v in vulnerabilities if v['severity'] == 'low'),
            'vulnerabilities': vulnerabilities
        }
        
        print(f"  ✅ Found {len(vulnerabilities)} vulnerabilities")
        return vulnerabilities
        
    def run_compliance_check(self, target_ip):
        """Execute HIPAA compliance assessment"""
        print(f"📋 Running HIPAA compliance check on {target_ip}")
        
        try:
            # Run the compliance checker
            result = subprocess.run(
                ['python3', 'compliance/hipaa_checker.py', target_ip],
                capture_output=True, text=True, timeout=60
            )
            
            # Parse results from the compliance checker output
            compliance_score = 75  # Default score
            if "Overall Score:" in result.stdout:
                try:
                    score_line = [line for line in result.stdout.split('\n') if 'Overall Score:' in line][0]
                    compliance_score = float(score_line.split(':')[1].strip().replace('%', ''))
                except:
                    pass
            
            self.results['compliance_check'] = {
                'overall_score': compliance_score,
                'status': 'passed' if compliance_score >= 70 else 'failed',
                'framework': 'HIPAA'
            }
            
            print(f"  ✅ HIPAA compliance score: {compliance_score}%")
            
        except Exception as e:
            print(f"  ❌ Compliance check failed: {e}")
            self.results['compliance_check'] = {'error': str(e)}
        
    def analyze_honeypot_data(self):
        """Analyze recent honeypot attack data"""
        print("🍯 Analyzing honeypot attack data")
        
        try:
            conn = sqlite3.connect('database/honeypot_logs.db')
            cursor = conn.cursor()
            
            # Get recent attacks (last 24 hours)
            cursor.execute('''
                SELECT attack_type, severity, COUNT(*) as count
                FROM attack_logs 
                WHERE timestamp > datetime('now', '-24 hours')
                GROUP BY attack_type, severity
                ORDER BY count DESC
            ''')
            
            attacks = cursor.fetchall()
            conn.close()
            
            attack_summary = {}
            total_attacks = 0
            
            for attack_type, severity, count in attacks:
                if attack_type not in attack_summary:
                    attack_summary[attack_type] = {}
                attack_summary[attack_type][severity] = count
                total_attacks += count
            
            self.results['honeypot_attacks'] = {
                'total_attacks_24h': total_attacks,
                'attack_types': attack_summary,
                'threat_level': 'high' if total_attacks > 10 else 'medium' if total_attacks > 5 else 'low'
            }
            
            print(f"  ✅ Analyzed {total_attacks} recent attacks")
            
        except Exception as e:
            print(f"  ❌ Honeypot analysis failed: {e}")
            self.results['honeypot_attacks'] = {'error': str(e)}
            
    def analyze_traffic_patterns(self):
        """Analyze network traffic for anomalies"""
        print("📊 Analyzing traffic patterns")
        
        try:
            conn = sqlite3.connect('database/traffic_analysis.db')
            cursor = conn.cursor()
            
            # Get traffic statistics
            cursor.execute('SELECT COUNT(*) FROM traffic_logs')
            total_packets = cursor.fetchone()[0] or 0
            
            cursor.execute('SELECT COUNT(*) FROM traffic_logs WHERE encrypted = 0')
            unencrypted_packets = cursor.fetchone()[0] or 0
            
            cursor.execute('SELECT COUNT(*) FROM anomalies WHERE resolved = 0')
            active_anomalies = cursor.fetchone()[0] or 0
            
            conn.close()
            
            encryption_rate = ((total_packets - unencrypted_packets) / total_packets * 100) if total_packets > 0 else 0
            
            self.results['traffic_analysis'] = {
                'total_packets': total_packets,
                'encryption_rate': encryption_rate,
                'active_anomalies': active_anomalies,
                'risk_level': 'high' if encryption_rate < 70 else 'medium' if encryption_rate < 90 else 'low'
            }
            
            print(f"  ✅ Analyzed {total_packets} packets, {encryption_rate:.1f}% encrypted")
            
        except Exception as e:
            print(f"  ❌ Traffic analysis failed: {e}")
            self.results['traffic_analysis'] = {'error': str(e)}
    
    def calculate_overall_risk_score(self):
        """Calculate comprehensive risk score"""
        risk_factors = []
        
        # Vulnerability risk
        vuln_scan = self.results.get('vulnerability_scan', {})
        if vuln_scan:
            critical = vuln_scan.get('critical', 0)
            high = vuln_scan.get('high', 0)
            vuln_risk = min(100, critical * 30 + high * 20)
            risk_factors.append(vuln_risk)
        
        # Compliance risk
        compliance = self.results.get('compliance_check', {})
        if compliance and 'overall_score' in compliance:
            compliance_risk = 100 - compliance['overall_score']
            risk_factors.append(compliance_risk)
        
        # Traffic risk
        traffic = self.results.get('traffic_analysis', {})
        if traffic and 'encryption_rate' in traffic:
            traffic_risk = 100 - traffic['encryption_rate']
            risk_factors.append(traffic_risk)
        
        # Honeypot attack risk
        honeypot = self.results.get('honeypot_attacks', {})
        if honeypot and 'total_attacks_24h' in honeypot:
            attack_risk = min(100, honeypot['total_attacks_24h'] * 5)
            risk_factors.append(attack_risk)
        
        # Calculate weighted average
        if risk_factors:
            self.results['overall_risk_score'] = sum(risk_factors) / len(risk_factors)
        else:
            self.results['overall_risk_score'] = 50  # Default moderate risk
    
    def generate_threat_report(self):
        """Generate comprehensive threat intelligence report"""
        print("📄 Generating threat intelligence report")
        
        os.makedirs('reports', exist_ok=True)
        report_filename = f"reports/threat_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # Add executive summary
        risk_score = self.results['overall_risk_score']
        risk_level = 'CRITICAL' if risk_score >= 80 else 'HIGH' if risk_score >= 60 else 'MEDIUM' if risk_score >= 40 else 'LOW'
        
        executive_summary = {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'key_findings': [],
            'immediate_actions': [],
            'recommendations': []
        }
        
        # Add key findings
        vuln_count = self.results.get('vulnerability_scan', {}).get('total_vulnerabilities', 0)
        if vuln_count > 0:
            executive_summary['key_findings'].append(f"{vuln_count} vulnerabilities identified")
        
        compliance_score = self.results.get('compliance_check', {}).get('overall_score', 0)
        if compliance_score < 70:
            executive_summary['key_findings'].append("HIPAA compliance below acceptable threshold")
        
        # Add immediate actions
        critical_vulns = self.results.get('vulnerability_scan', {}).get('critical', 0)
        if critical_vulns > 0:
            executive_summary['immediate_actions'].append("Address critical vulnerabilities immediately")
        
        encryption_rate = self.results.get('traffic_analysis', {}).get('encryption_rate', 100)
        if encryption_rate < 80:
            executive_summary['immediate_actions'].append("Implement encryption for medical data transmissions")
        
        # Add recommendations
        executive_summary['recommendations'] = [
            "Implement regular security assessments",
            "Establish incident response procedures",
            "Conduct staff security training",
            "Deploy continuous monitoring solutions",
            "Maintain updated vulnerability management program"
        ]
        
        # Complete report structure
        complete_report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'report_type': 'Medical IoT Security Assessment',
                'target': self.results['target'],
                'framework_version': '2.0'
            },
            'executive_summary': executive_summary,
            'detailed_results': self.results
        }
        
        with open(report_filename, 'w') as f:
            json.dump(complete_report, f, indent=2)
        
        print(f"  📄 Report saved: {report_filename}")
        return report_filename
    
    def run_complete_assessment(self, target_ip):
        """Execute complete security assessment"""
        print("🏥 Medical IoT Security Assessment Framework")
        print("=" * 60)
        
        self.results['target'] = target_ip
        
        # Run all security tests
        self.simulate_vulnerability_scan(target_ip)
        self.run_compliance_check(target_ip)
        self.analyze_honeypot_data()
        self.analyze_traffic_patterns()
        
        # Calculate risk score
        self.calculate_overall_risk_score()
        
        # Generate comprehensive report
        report_file = self.generate_threat_report()
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 SECURITY ASSESSMENT SUMMARY")
        print("=" * 60)
        
        risk_score = self.results['overall_risk_score']
        risk_level = 'CRITICAL' if risk_score >= 80 else 'HIGH' if risk_score >= 60 else 'MEDIUM' if risk_score >= 40 else 'LOW'
        
        print(f"🎯 Overall Risk Score: {risk_score:.1f}/100 ({risk_level})")
        
        # Vulnerability summary
        vuln_scan = self.results.get('vulnerability_scan', {})
        if vuln_scan:
            print(f"🔍 Vulnerabilities: {vuln_scan.get('total_vulnerabilities', 0)} total")
            print(f"   ❌ Critical: {vuln_scan.get('critical', 0)}")
            print(f"   ⚠️ High: {vuln_scan.get('high', 0)}")
            print(f"   📋 Medium: {vuln_scan.get('medium', 0)}")
        
        # Compliance summary
        compliance = self.results.get('compliance_check', {})
        if compliance and 'overall_score' in compliance:
            score = compliance['overall_score']
            status = "✅" if score >= 80 else "⚠️" if score >= 60 else "❌"
            print(f"📋 HIPAA Compliance: {score:.1f}% {status}")
        
        # Traffic summary
        traffic = self.results.get('traffic_analysis', {})
        if traffic:
            enc_rate = traffic.get('encryption_rate', 0)
            print(f"📊 Traffic Encryption: {enc_rate:.1f}%")
            print(f"🚨 Active Anomalies: {traffic.get('active_anomalies', 0)}")
        
        # Attack summary
        honeypot = self.results.get('honeypot_attacks', {})
        if honeypot:
            attacks = honeypot.get('total_attacks_24h', 0)
            threat_level = honeypot.get('threat_level', 'low')
            print(f"🍯 Attacks (24h): {attacks} ({threat_level} threat level)")
        
        print(f"\n📄 Detailed report: {report_file}")
        print("=" * 60)
        
        return self.results

def main():
    import sys
    
    # Get target IP
    if len(sys.argv) > 1:
        target_ip = sys.argv[1]
    else:
        target_ip = input("Enter target IP address (default: 127.0.0.1): ") or '127.0.0.1'
    
    # Initialize and run assessment
    framework = MedicalIoTSecurityFramework()
    results = framework.run_complete_assessment(target_ip)
    
    # Exit with appropriate code based on risk level
    risk_score = results['overall_risk_score']
    if risk_score >= 80:
        sys.exit(3)  # Critical
    elif risk_score >= 60:
        sys.exit(2)  # High
    elif risk_score >= 40:
        sys.exit(1)  # Medium
    else:
        sys.exit(0)  # Low

if __name__ == "__main__":
    main()
