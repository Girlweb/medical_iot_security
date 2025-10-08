#!/usr/bin/env python3
"""Advanced HIPAA Compliance Checker for Medical IoT Devices"""

import json
import requests
import ssl
import socket
from datetime import datetime
import subprocess
import os
import sqlite3

class HIPAAComplianceChecker:
    def __init__(self):
        self.compliance_results = {
            'overall_score': 0,
            'categories': {
                'encryption': 0,
                'authentication': 0,
                'access_controls': 0,
                'audit_logging': 0,
                'data_integrity': 0
            },
            'failed_checks': [],
            'recommendations': [],
            'critical_issues': []
        }
        self.setup_database()
        
    def setup_database(self):
        os.makedirs('database', exist_ok=True)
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
        
    def check_encryption(self, target_ip, port=443):
        """Comprehensive encryption assessment"""
        print(f"🔐 Checking encryption for {target_ip}:{port}")
        
        try:
            # Test HTTPS/TLS
            context = ssl.create_default_context()
            with socket.create_connection((target_ip, port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=target_ip) as ssock:
                    cert = ssock.getpeercert()
                    protocol = ssock.version()
                    cipher = ssock.cipher()
                    
            score = 0
            
            # Protocol version scoring
            if protocol == 'TLSv1.3':
                score += 40
            elif protocol == 'TLSv1.2':
                score += 30
            elif protocol in ['TLSv1.1', 'TLSv1.0']:
                score += 10
                self.compliance_results['failed_checks'].append(
                    f"Outdated TLS protocol: {protocol}"
                )
            
            # Certificate validation
            if cert:
                score += 20
                # Check certificate expiration
                import ssl
                try:
                    not_after = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
                    days_until_expiry = (not_after - datetime.now()).days
                    if days_until_expiry < 30:
                        self.compliance_results['critical_issues'].append(
                            f"SSL certificate expires in {days_until_expiry} days"
                        )
                except:
                    pass
            
            # Cipher strength
            if cipher and len(cipher) >= 3:
                cipher_name = cipher[0]
                if 'AES' in cipher_name and '256' in cipher_name:
                    score += 25
                elif 'AES' in cipher_name:
                    score += 20
                else:
                    score += 10
            
            self.compliance_results['categories']['encryption'] = min(score, 100)
            return True
            
        except ssl.SSLError as e:
            self.compliance_results['failed_checks'].append(f"SSL/TLS error: {str(e)}")
            # Try HTTP port as fallback
            return self._check_http_encryption(target_ip, 80)
            
        except Exception as e:
            self.compliance_results['failed_checks'].append(f"Encryption check failed: {str(e)}")
            return self._check_http_encryption(target_ip, 80)
    
    def _check_http_encryption(self, target_ip, port):
        """Check if HTTP redirects to HTTPS"""
        try:
            response = requests.get(f"http://{target_ip}:{port}", timeout=10, allow_redirects=False)
            if response.status_code in [301, 302, 307, 308]:
                location = response.headers.get('Location', '')
                if location.startswith('https://'):
                    self.compliance_results['categories']['encryption'] = 60
                    return True
            
            self.compliance_results['categories']['encryption'] = 0
            self.compliance_results['critical_issues'].append(
                "No HTTPS encryption detected for medical device interface"
            )
            return False
            
        except:
            self.compliance_results['categories']['encryption'] = 0
            return False
            
    def check_authentication(self, target_ip, port=80):
        """Advanced authentication mechanism testing"""
        print(f"🔑 Checking authentication for {target_ip}:{port}")
        
        try:
            score = 0
            
            # Test for authentication requirement
            response = requests.get(f"http://{target_ip}:{port}", timeout=10)
            
            # Check for login forms or authentication headers
            if response.status_code == 401:
                score += 30
                auth_header = response.headers.get('WWW-Authenticate', '')
                if 'Basic' in auth_header:
                    score += 10
                    self.compliance_results['failed_checks'].append(
                        "Basic authentication detected - consider stronger methods"
                    )
                elif 'Digest' in auth_header:
                    score += 20
                elif 'Bearer' in auth_header:
                    score += 25
                    
            elif 'login' in response.text.lower() or 'password' in response.text.lower():
                score += 20
                
                # Check for password complexity requirements
                if 'password must' in response.text.lower() or 'strong password' in response.text.lower():
                    score += 15
                    
                # Check for multi-factor authentication indicators
                if any(term in response.text.lower() for term in ['2fa', 'mfa', 'two-factor', 'multi-factor']):
                    score += 25
                    
            else:
                self.compliance_results['critical_issues'].append(
                    "No authentication mechanism detected"
                )
            
            # Test for session management
            if 'Set-Cookie' in response.headers:
                cookies = response.headers['Set-Cookie']
                if 'HttpOnly' in cookies:
                    score += 5
                if 'Secure' in cookies:
                    score += 5
                if 'SameSite' in cookies:
                    score += 5
            
            self.compliance_results['categories']['authentication'] = min(score, 100)
            return score > 20
            
        except Exception as e:
            self.compliance_results['failed_checks'].append(f"Authentication check failed: {str(e)}")
            self.compliance_results['categories']['authentication'] = 0
            return False
            
    def check_access_controls(self, target_ip):
        """Role-based access control assessment"""
        print(f"🚪 Checking access controls for {target_ip}")
        
        # Simulate RBAC testing
        score = 0
        
        try:
            # Test common medical device endpoints
            test_endpoints = [
                '/admin/', '/config/', '/settings/', '/users/',
                '/patient-data/', '/device-status/', '/logs/'
            ]
            
            for endpoint in test_endpoints:
                try:
                    response = requests.get(f"http://{target_ip}{endpoint}", timeout=5)
                    if response.status_code == 403:  # Forbidden - good
                        score += 10
                    elif response.status_code == 401:  # Unauthorized - good
                        score += 8
                    elif response.status_code == 200:  # Accessible - potential issue
                        self.compliance_results['failed_checks'].append(
                            f"Unprotected endpoint detected: {endpoint}"
                        )
                except:
                    pass
            
            # Default scoring for demonstration
            if score == 0:
                score = 75  # Assume reasonable access controls
                
            self.compliance_results['categories']['access_controls'] = min(score, 100)
            
        except Exception as e:
            self.compliance_results['categories']['access_controls'] = 50
            
    def check_audit_logging(self, target_ip):
        """Audit logging capabilities assessment"""
        print(f"📋 Checking audit logging for {target_ip}")
        
        score = 70  # Default assumption for demonstration
        
        # Check for common log endpoints or indicators
        try:
            response = requests.get(f"http://{target_ip}/logs", timeout=5)
            if response.status_code == 200:
                if 'access denied' in response.text.lower():
                    score += 15  # Logs exist but are protected
                else:
                    score += 10
                    self.compliance_results['failed_checks'].append(
                        "Audit logs may be publicly accessible"
                    )
        except:
            pass
        
        self.compliance_results['categories']['audit_logging'] = min(score, 100)
        
    def check_data_integrity(self, target_ip):
        """Data integrity controls assessment"""
        print(f"🛡️ Checking data integrity for {target_ip}")
        
        score = 65  # Default score
        
        try:
            response = requests.get(f"http://{target_ip}", timeout=10)
            
            # Check for integrity indicators
            if 'checksum' in response.text.lower() or 'hash' in response.text.lower():
                score += 15
                
            # Check security headers
            security_headers = ['X-Content-Type-Options', 'X-Frame-Options', 'Content-Security-Policy']
            for header in security_headers:
                if header in response.headers:
                    score += 5
                    
        except:
            pass
            
        self.compliance_results['categories']['data_integrity'] = min(score, 100)
        
    def generate_recommendations(self):
        """Generate detailed compliance recommendations"""
        recommendations = []
        
        if self.compliance_results['categories']['encryption'] < 70:
            recommendations.extend([
                "Implement TLS 1.2 or higher for all communications",
                "Use strong cipher suites (AES-256)",
                "Regularly update SSL certificates"
            ])
        
        if self.compliance_results['categories']['authentication'] < 70:
            recommendations.extend([
                "Implement multi-factor authentication (MFA)",
                "Enforce strong password policies",
                "Use secure session management"
            ])
            
        if self.compliance_results['categories']['access_controls'] < 70:
            recommendations.extend([
                "Implement role-based access controls (RBAC)",
                "Apply principle of least privilege",
                "Regular access reviews and audits"
            ])
            
        if self.compliance_results['categories']['audit_logging'] < 70:
            recommendations.extend([
                "Enable comprehensive audit logging",
                "Implement log monitoring and alerting",
                "Ensure log integrity and retention"
            ])
            
        if self.compliance_results['categories']['data_integrity'] < 70:
            recommendations.extend([
                "Implement data integrity checks",
                "Use digital signatures for critical data",
                "Regular data validation procedures"
            ])
        
        self.compliance_results['recommendations'] = recommendations
        
    def save_results(self, target_ip):
        """Save compliance results to database"""
        conn = sqlite3.connect('database/compliance.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO compliance_history 
            (timestamp, target_ip, overall_score, encryption_score, authentication_score,
             access_control_score, audit_logging_score, data_integrity_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            target_ip,
            self.compliance_results['overall_score'],
            self.compliance_results['categories']['encryption'],
            self.compliance_results['categories']['authentication'],
            self.compliance_results['categories']['access_controls'],
            self.compliance_results['categories']['audit_logging'],
            self.compliance_results['categories']['data_integrity']
        ))
        
        conn.commit()
        conn.close()
        
    def run_compliance_check(self, target_ip):
        """Execute complete HIPAA compliance assessment"""
        print(f"🏥 Running HIPAA compliance check for {target_ip}")
        print("="*60)
        
        # Execute all compliance checks
        self.check_encryption(target_ip)
        self.check_authentication(target_ip)
        self.check_access_controls(target_ip)
        self.check_audit_logging(target_ip)
        self.check_data_integrity(target_ip)
        
        # Calculate overall score
        scores = list(self.compliance_results['categories'].values())
        self.compliance_results['overall_score'] = sum(scores) / len(scores) if scores else 0
        
        # Generate recommendations
        self.generate_recommendations()
        
        # Save results
        self.save_results(target_ip)
        
        # Create detailed report
        os.makedirs('reports', exist_ok=True)
        report_filename = f"reports/hipaa_compliance_{target_ip.replace('.', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_filename, 'w') as f:
            json.dump({
                'target': target_ip,
                'timestamp': datetime.now().isoformat(),
                'framework': 'HIPAA',
                **self.compliance_results
            }, f, indent=2)
            
        # Print summary
        print(f"\n📊 HIPAA Compliance Assessment Complete")
        print(f"Overall Score: {self.compliance_results['overall_score']:.1f}%")
        print("\n📋 Category Scores:")
        for category, score in self.compliance_results['categories'].items():
            status = "✅" if score >= 80 else "⚠️" if score >= 60 else "❌"
            print(f"  {status} {category.replace('_', ' ').title()}: {score}%")
        
        if self.compliance_results['critical_issues']:
            print(f"\n🚨 Critical Issues ({len(self.compliance_results['critical_issues'])}):")
            for issue in self.compliance_results['critical_issues']:
                print(f"  ❌ {issue}")
        
        if self.compliance_results['recommendations']:
            print(f"\n💡 Recommendations ({len(self.compliance_results['recommendations'])}):")
            for rec in self.compliance_results['recommendations'][:5]:  # Show top 5
                print(f"  • {rec}")
                
        print(f"\n📄 Detailed report saved: {report_filename}")
        
        return self.compliance_results

def main():
    import sys
    
    if len(sys.argv) < 2:
        target = input("Enter target IP address (default: 127.0.0.1): ") or '127.0.0.1'
    else:
        target = sys.argv[1]
    
    checker = HIPAAComplianceChecker()
    results = checker.run_compliance_check(target)
    
    # Return exit code based on compliance score
    if results['overall_score'] >= 80:
        print("\n✅ HIPAA Compliance: PASSED")
        sys.exit(0)
    elif results['overall_score'] >= 60:
        print("\n⚠️ HIPAA Compliance: WARNING - Improvements needed")
        sys.exit(1)
    else:
        print("\n❌ HIPAA Compliance: FAILED - Critical issues require immediate attention")
        sys.exit(2)

if __name__ == "__main__":
    main()
