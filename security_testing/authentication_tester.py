#!/usr/bin/env python3
"""
Medical Device Authentication Security Tester
Tests authentication mechanisms and session management
⚠️ FOR SECURITY TESTING ONLY
"""

import requests
import json
import time
import base64
import hashlib
import random
import string
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore', message='Unverified HTTPS request')
requests.packages.urllib3.disable_warnings()

class AuthenticationTester:
    def __init__(self, config_path="../config/security_config.json"):
        self.load_config(config_path)
        self.test_results = {
            'test_start_time': datetime.now().isoformat(),
            'authentication_tests': [],
            'session_tests': [],
            'authorization_tests': [],
            'findings': []
        }
    
    def load_config(self, config_path):
        """Load configuration"""
        try:
            with open(config_path, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            print(f"⚠️ Config file not found: {config_path}")
            self.config = {'scan_targets': {}}
    
    def test_authentication_bypass(self, base_url):
        """Test for authentication bypass vulnerabilities"""
        print(f"🔐 Testing authentication bypass on {base_url}...")
        bypass_attempts = []
        
        # Test direct access to protected resources
        protected_paths = [
            '/admin', '/dashboard', '/config', '/settings',
            '/api/patients', '/api/devices', '/management',
            '/reports', '/logs', '/backup'
        ]
        
        for path in protected_paths:
            try:
                response = requests.get(
                    f"{base_url}{path}",
                    timeout=10,
                    verify=False,
                    allow_redirects=False
                )
                
                if response.status_code == 200:
                    bypass_attempts.append({
                        'type': 'Direct Access Bypass',
                        'severity': 'CRITICAL',
                        'path': path,
                        'status_code': response.status_code,
                        'description': f'Protected resource accessible without authentication: {path}'
                    })
                    print(f"  ❌ BYPASS: {path} accessible without auth (200)")
                
                elif response.status_code == 302:
                    # Check if redirect is to login
                    location = response.headers.get('Location', '')
                    if 'login' not in location.lower():
                        bypass_attempts.append({
                            'type': 'Redirect Bypass',
                            'severity': 'HIGH',
                            'path': path,
                            'redirect_to': location,
                            'description': f'Suspicious redirect from protected resource'
                        })
                        print(f"  ⚠️ SUSPICIOUS: {path} redirects to {location}")
                    
            except Exception as e:
                pass
        
        # Test HTTP header manipulation
        header_bypass_tests = self._test_header_bypass(base_url)
        bypass_attempts.extend(header_bypass_tests)
        
        # Test parameter tampering
        param_bypass_tests = self._test_parameter_bypass(base_url)
        bypass_attempts.extend(param_bypass_tests)
        
        return bypass_attempts
    
    def _test_header_bypass(self, base_url):
        """Test authentication bypass via header manipulation"""
        print("  🔍 Testing header-based bypass...")
        bypass_tests = []
        
        bypass_headers = [
            {'X-Forwarded-For': '127.0.0.1'},
            {'X-Real-IP': '127.0.0.1'},
            {'X-Originating-IP': '127.0.0.1'},
            {'X-Remote-IP': '127.0.0.1'},
            {'X-Client-IP': '127.0.0.1'},
            {'Client-IP': '127.0.0.1'},
            {'X-Forwarded-Host': 'localhost'},
            {'X-Admin': 'true'},
            {'X-Authenticated': 'true'},
            {'X-User-Role': 'admin'},
            {'Authorization': 'Bearer fake-token'},
            {'X-API-Key': 'admin-key'}
        ]
        
        test_path = '/admin'
        
        for headers in bypass_headers:
            try:
                response = requests.get(
                    f"{base_url}{test_path}",
                    headers=headers,
                    timeout=10,
                    verify=False,
                    allow_redirects=False
                )
                
                if response.status_code == 200:
                    bypass_tests.append({
                        'type': 'Header Bypass',
                        'severity': 'CRITICAL',
                        'headers': headers,
                        'description': f'Authentication bypass via headers: {headers}'
                    })
                    print(f"    ❌ Header bypass successful: {headers}")
                    
            except Exception as e:
                pass
        
        return bypass_tests
    
    def _test_parameter_bypass(self, base_url):
        """Test authentication bypass via parameter manipulation"""
        print("  🔍 Testing parameter-based bypass...")
        bypass_tests = []
        
        bypass_params = [
            {'admin': '1'},
            {'admin': 'true'},
            {'authenticated': '1'},
            {'authenticated': 'true'},
            {'role': 'admin'},
            {'user_role': 'administrator'},
            {'is_admin': '1'},
            {'debug': '1'},
            {'bypass': '1'},
            {'auth': 'skip'}
        ]
        
        test_path = '/admin'
        
        for params in bypass_params:
            try:
                response = requests.get(
                    f"{base_url}{test_path}",
                    params=params,
                    timeout=10,
                    verify=False,
                    allow_redirects=False
                )
                
                if response.status_code == 200:
                    bypass_tests.append({
                        'type': 'Parameter Bypass',
                        'severity': 'CRITICAL',
                        'parameters': params,
                        'description': f'Authentication bypass via parameters: {params}'
                    })
                    print(f"    ❌ Parameter bypass successful: {params}")
                    
            except Exception as e:
                pass
        
        return bypass_tests
    
    def test_brute_force_protection(self, base_url):
        """Test for brute force protection mechanisms"""
        print(f"🔨 Testing brute force protection on {base_url}...")
        brute_force_tests = []
        
        login_endpoints = ['/login', '/api/login', '/auth', '/signin']
        
        for endpoint in login_endpoints:
            login_url = f"{base_url}{endpoint}"
            
            # Test multiple failed login attempts
            failed_attempts = 0
            locked_out = False
            
            print(f"  🔍 Testing {endpoint}...")
            
            for attempt in range(15):  # Try 15 failed attempts
                try:
                    login_data = {
                        'username': 'admin',
                        'password': f'wrongpassword{attempt}',
                        'user': 'admin',
                        'pass': f'wrongpassword{attempt}'
                    }
                    
                    start_time = time.time()
                    response = requests.post(
                        login_url,
                        data=login_data,
                        timeout=10,
                        verify=False,
                        allow_redirects=False
                    )
                    response_time = time.time() - start_time
                    
                    # Check for account lockout indicators
                    lockout_indicators = [
                        'account locked', 'too many attempts', 'temporarily disabled',
                        'rate limit', 'please wait', 'try again later'
                    ]
                    
                    if any(indicator in response.text.lower() for indicator in lockout_indicators):
                        locked_out = True
                        brute_force_tests.append({
                            'type': 'Brute Force Protection',
                            'severity': 'GOOD',
                            'endpoint': endpoint,
                            'attempts_before_lockout': attempt + 1,
                            'description': f'Account lockout after {attempt + 1} attempts'
                        })
                        print(f"    ✅ Account locked after {attempt + 1} attempts")
                        break
                    
                    # Check for response time delays (rate limiting)
                    if response_time > 5:
                        brute_force_tests.append({
                            'type': 'Rate Limiting',
                            'severity': 'GOOD',
                            'endpoint': endpoint,
                            'response_time': response_time,
                            'description': f'Rate limiting detected (response time: {response_time:.2f}s)'
                        })
                        print(f"    ✅ Rate limiting detected ({response_time:.2f}s delay)")
                        break
                    
                    failed_attempts += 1
                    time.sleep(0.5)  # Brief delay between attempts
                    
                except Exception as e:
                    break
            
            if not locked_out and failed_attempts >= 10:
                brute_force_tests.append({
                    'type': 'No Brute Force Protection',
                    'severity': 'HIGH',
                    'endpoint': endpoint,
                    'attempts_tested': failed_attempts,
                    'description': f'No brute force protection detected after {failed_attempts} attempts'
                })
                print(f"    ❌ No brute force protection after {failed_attempts} attempts")
        
        return brute_force_tests
    
    def test_session_management(self, base_url, username='admin', password='admin'):
        """Test session management security"""
        print(f"🍪 Testing session management on {base_url}...")
        session_tests = []
        
        # Try to establish a session
        session = requests.Session()
        session.verify = False
        
        login_endpoints = ['/login', '/api/login', '/auth']
        authenticated = False
        
        for endpoint in login_endpoints:
            try:
                login_response = session.post(
                    f"{base_url}{endpoint}",
                    data={'username': username, 'password': password},
                    timeout=10,
                    allow_redirects=False
                )
                
                if login_response.status_code in [200, 302]:
                    authenticated = True
                    print(f"  ✅ Authentication successful at {endpoint}")
                    break
                    
            except:
                continue
        
        if not authenticated:
            print("  ⚠️ Could not authenticate - testing basic session features")
        
        # Test session fixation
        session_fixation_tests = self._test_session_fixation(base_url, session)
        session_tests.extend(session_fixation_tests)
        
        # Test session timeout
        timeout_tests = self._test_session_timeout(base_url, session)
        session_tests.extend(timeout_tests)
        
        # Test session hijacking protection
        hijacking_tests = self._test_session_hijacking_protection(base_url, session)
        session_tests.extend(hijacking_tests)
        
        return session_tests
    
    def _test_session_fixation(self, base_url, session):
        """Test for session fixation vulnerabilities"""
        print("  🔍 Testing session fixation...")
        fixation_tests = []
        
        try:
            # Get initial session
            initial_response = session.get(f"{base_url}/", timeout=10)
            initial_cookies = session.cookies.get_dict()
            
            # Attempt login
            login_response = session.post(
                f"{base_url}/login",
                data={'username': 'admin', 'password': 'admin'},
                timeout=10
            )
            
            # Check if session ID changed after login
            post_login_cookies = session.cookies.get_dict()
            
            session_id_changed = False
            for cookie_name in initial_cookies:
                if cookie_name in post_login_cookies:
                    if initial_cookies[cookie_name] != post_login_cookies[cookie_name]:
                        session_id_changed = True
                        break
            
            if not session_id_changed and initial_cookies:
                fixation_tests.append({
                    'type': 'Session Fixation',
                    'severity': 'HIGH',
                    'description': 'Session ID does not change after authentication',
                    'initial_cookies': initial_cookies,
                    'post_login_cookies': post_login_cookies
                })
                print("    ❌ Session fixation vulnerability detected")
            else:
                print("    ✅ Session ID changes after authentication")
                
        except Exception as e:
            print(f"    ⚠️ Session fixation test failed: {e}")
        
        return fixation_tests
    
    def _test_session_timeout(self, base_url, session):
        """Test session timeout configuration"""
        print("  🔍 Testing session timeout...")
        timeout_tests = []
        
        try:
            # Test if authenticated endpoint is accessible
            auth_response = session.get(f"{base_url}/admin", timeout=10)
            
            if auth_response.status_code == 200:
                print("    ⏱️ Waiting to test session timeout (30 seconds)...")
                time.sleep(30)  # Wait 30 seconds
                
                # Test again
                timeout_response = session.get(f"{base_url}/admin", timeout=10)
                
                if timeout_response.status_code == 200:
                    timeout_tests.append({
                        'type': 'Long Session Timeout',
                        'severity': 'MEDIUM',
                        'description': 'Session remains valid after 30 seconds of inactivity',
                        'timeout_tested': '30 seconds'
                    })
                    print("    ⚠️ Session still valid after 30 seconds")
                else:
                    print("    ✅ Session timed out appropriately")
            else:
                print("    ⚠️ Could not test session timeout - no authenticated session")
                
        except Exception as e:
            print(f"    ⚠️ Session timeout test failed: {e}")
        
        return timeout_tests
    
    def _test_session_hijacking_protection(self, base_url, session):
        """Test protection against session hijacking"""
        print("  🔍 Testing session hijacking protection...")
        hijacking_tests = []
        
        try:
            # Check secure flag on cookies
            session.get(f"{base_url}/", timeout=10)
            
            for cookie in session.cookies:
                if not cookie.secure and base_url.startswith('https'):
                    hijacking_tests.append({
                        'type': 'Insecure Cookie',
                        'severity': 'MEDIUM',
                        'cookie_name': cookie.name,
                        'description': f'Cookie {cookie.name} missing Secure flag on HTTPS site'
                    })
                    print(f"    ⚠️ Cookie {cookie.name} missing Secure flag")
                
                if not cookie.has_nonstandard_attr('HttpOnly'):
                    hijacking_tests.append({
                        'type': 'Missing HttpOnly',
                        'severity': 'MEDIUM',
                        'cookie_name': cookie.name,
                        'description': f'Cookie {cookie.name} missing HttpOnly flag'
                    })
                    print(f"    ⚠️ Cookie {cookie.name} missing HttpOnly flag")
            
            # Test CSRF protection
            csrf_tests = self._test_csrf_protection(base_url, session)
            hijacking_tests.extend(csrf_tests)
            
        except Exception as e:
            print(f"    ⚠️ Session hijacking test failed: {e}")
        
        return hijacking_tests
    
    def _test_csrf_protection(self, base_url, session):
        """Test Cross-Site Request Forgery protection"""
        print("    🔍 Testing CSRF protection...")
        csrf_tests = []
        
        try:
            # Test state-changing operations without CSRF tokens
            csrf_endpoints = [
                {'path': '/api/device/stop', 'method': 'POST'},
                {'path': '/admin/delete', 'method': 'POST'},
                {'path': '/settings/update', 'method': 'POST'},
                {'path': '/api/patient/delete', 'method': 'DELETE'}
            ]
            
            for endpoint in csrf_endpoints:
                try:
                    if endpoint['method'] == 'POST':
                        response = session.post(
                            f"{base_url}{endpoint['path']}",
                            data={'test': 'data'},
                            timeout=5
                        )
                    elif endpoint['method'] == 'DELETE':
                        response = session.delete(
                            f"{base_url}{endpoint['path']}",
                            timeout=5
                        )
                    
                    if response.status_code == 200:
                        csrf_tests.append({
                            'type': 'Missing CSRF Protection',
                            'severity': 'HIGH',
                            'endpoint': endpoint['path'],
                            'method': endpoint['method'],
                            'description': f'State-changing operation allowed without CSRF token'
                        })
                        print(f"      ❌ CSRF vulnerability at {endpoint['path']}")
                        
                except:
                    pass
            
        except Exception as e:
            pass
        
        return csrf_tests
    
    def test_password_policy(self, base_url):
        """Test password policy enforcement"""
        print(f"🔑 Testing password policy on {base_url}...")
        password_tests = []
        
        # Test weak passwords
        weak_passwords = [
            '123', '1234', '12345', '123456',
            'password', 'admin', 'test', 'guest',
            'a', 'aa', 'aaa', '111'
        ]
        
        registration_endpoints = [
            '/register', '/signup', '/api/users', '/create_user'
        ]
        
        for endpoint in registration_endpoints:
            for weak_password in weak_passwords:
                try:
                    user_data = {
                        'username': f'testuser_{random.randint(1000, 9999)}',
                        'password': weak_password,
                        'email': 'test@example.com'
                    }
                    
                    response = requests.post(
                        f"{base_url}{endpoint}",
                        data=user_data,
                        timeout=10,
                        verify=False
                    )
                    
                    # Check if weak password was accepted
                    if response.status_code in [200, 201]:
                        password_tests.append({
                            'type': 'Weak Password Accepted',
                            'severity': 'MEDIUM',
                            'endpoint': endpoint,
                            'weak_password': weak_password,
                            'description': f'Weak password "{weak_password}" accepted at {endpoint}'
                        })
                        print(f"    ❌ Weak password '{weak_password}' accepted")
                        break  # Don't test more weak passwords for this endpoint
                    
                except:
                    pass
        
        return password_tests
    
    def run_authentication_tests(self, device_name, device_config):
        """Run complete authentication security tests"""
        print(f"\n🔐 Testing Authentication Security: {device_name.upper()}")
        print("=" * 60)
        
        target_ip = device_config['ip']
        ports = device_config['ports']
        
        all_auth_tests = []
        
        for port in ports:
            if port in [80, 8080, 8081, 8082, 443, 8443, 8444, 8445]:
                protocol = "https" if port in [443, 8443, 8444, 8445] else "http"
                base_url = f"{protocol}://{target_ip}:{port}"
                
                print(f"\n🔍 Testing {base_url}...")
                
                # Authentication bypass tests
                bypass_tests = self.test_authentication_bypass(base_url)
                all_auth_tests.extend(bypass_tests)
                
                # Brute force protection tests
                brute_force_tests = self.test_brute_force_protection(base_url)
                all_auth_tests.extend(brute_force_tests)
                
                # Session management tests
                session_tests = self.test_session_management(base_url)
                all_auth_tests.extend(session_tests)
                
                # Password policy tests
                password_tests = self.test_password_policy(base_url)
                all_auth_tests.extend(password_tests)
        
        self.test_results['authentication_tests'].extend(all_auth_tests)
        
        print(f"\n📊 Authentication Test Summary for {device_name}:")
        print(f"  Total Tests: {len(all_auth_tests)}")
        critical = len([t for t in all_auth_tests if t.get('severity') == 'CRITICAL'])
        high = len([t for t in all_auth_tests if t.get('severity') == 'HIGH'])
        medium = len([t for t in all_auth_tests if t.get('severity') == 'MEDIUM'])
        print(f"  🔴 Critical: {critical}")
        print(f"  🟡 High: {high}")
        print(f"  🟠 Medium: {medium}")
        
        return all_auth_tests
    
    def generate_authentication_report(self, output_file=None):
        """Generate authentication security report"""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"../reports/authentication_test_{timestamp}.json"
        
        self.test_results['test_end_time'] = datetime.now().isoformat()
        
        # Calculate statistics
        total_tests = len(self.test_results['authentication_tests'])
        critical_issues = len([t for t in self.test_results['authentication_tests'] if t.get('severity') == 'CRITICAL'])
        high_issues = len([t for t in self.test_results['authentication_tests'] if t.get('severity') == 'HIGH'])
        medium_issues = len([t for t in self.test_results['authentication_tests'] if t.get('severity') == 'MEDIUM'])
        
        self.test_results['statistics'] = {
            'total_tests': total_tests,
            'critical_issues': critical_issues,
            'high_issues': high_issues,
            'medium_issues': medium_issues
        }
        
        # Save report
        try:
            with open(output_file, 'w') as f:
                json.dump(self.test_results, f, indent=2)
            print(f"\n📄 Authentication report saved to: {output_file}")
        except Exception as e:
            print(f"❌ Error saving report: {e}")
        
        # Print summary
        print(f"\n📊 AUTHENTICATION SECURITY REPORT")
        print("=" * 40)
        print(f"Total Authentication Tests: {total_tests}")
        print(f"🔴 Critical Issues: {critical_issues}")
        print(f"🟡 High Issues: {high_issues}")
        print(f"🟠 Medium Issues: {medium_issues}")
        
        if critical_issues > 0:
            print("\n⚠️ CRITICAL AUTHENTICATION VULNERABILITIES FOUND!")
        
        return output_file

def main():
    """Main execution function"""
    print("🔐 Medical Device Authentication Security Tester")
    print("=" * 50)
    
    tester = AuthenticationTester()
    
    # Load targets from config
    for device_name, device_config in tester.config.get('scan_targets', {}).items():
        tester.run_authentication_tests(device_name, device_config)
    
    report_file = tester.generate_authentication_report()
    print(f"\nAuthentication testing complete! Check {report_file} for detailed results.")

if __name__ == "__main__":
    main()
