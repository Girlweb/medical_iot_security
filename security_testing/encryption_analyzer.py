#!/usr/bin/env python3
"""
Medical Device Encryption Security Analyzer
Analyzes encryption implementation in medical IoT devices
⚠️ FOR SECURITY TESTING ONLY
"""

import ssl
import socket
import requests
import json
import hashlib
import base64
from datetime import datetime, timedelta
from cryptography import x509
from cryptography.hazmat.backends import default_backend
import warnings

warnings.filterwarnings('ignore', message='Unverified HTTPS request')
requests.packages.urllib3.disable_warnings()

class EncryptionAnalyzer:
    def __init__(self, config_path="../config/security_config.json"):
        self.load_config(config_path)
        self.analysis_results = {
            'analysis_start_time': datetime.now().isoformat(),
            'ssl_tls_analysis': [],
            'certificate_analysis': [],
            'cipher_analysis': [],
            'encryption_findings': []
        }
    
    def load_config(self, config_path):
        """Load configuration"""
        try:
            with open(config_path, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            print(f"⚠️ Config file not found: {config_path}")
            self.config = {'scan_targets': {}}
    
    def analyze_ssl_tls(self, target_ip, port):
        """Comprehensive SSL/TLS analysis"""
        print(f"🔒 Analyzing SSL/TLS on {target_ip}:{port}...")
        
        if port not in [443, 8443, 8444, 8445]:
            print(f"  ⚠️ Port {port} is not typically SSL/TLS enabled")
            return []
        
        ssl_findings = []
        
        try:
            # Test SSL/TLS connection
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            with socket.create_connection((target_ip, port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=target_ip) as ssock:
                    # Get SSL information
                    ssl_info = {
                        'protocol': ssock.version(),
                        'cipher': ssock.cipher(),
                        'cert': ssock.getpeercert(binary_form=True),
                        'cert_text': ssock.getpeercert()
                    }
                    
                    # Analyze protocol version
                    protocol_findings = self._analyze_protocol_version(ssl_info['protocol'])
                    ssl_findings.extend(protocol_findings)
                    
                    # Analyze cipher suites
                    cipher_findings = self._analyze_cipher_suite(ssl_info['cipher'])
                    ssl_findings.extend(cipher_findings)
                    
                    # Analyze certificate
                    cert_findings = self._analyze_certificate(ssl_info['cert'], ssl_info['cert_text'])
                    ssl_findings.extend(cert_findings)
                    
                    print(f"  ✅ SSL/TLS connection successful")
                    print(f"    Protocol: {ssl_info['protocol']}")
                    print(f"    Cipher: {ssl_info['cipher'][0] if ssl_info['cipher'] else 'Unknown'}")
        
        except ssl.SSLError as e:
            ssl_findings.append({
                'type': 'SSL Connection Error',
                'severity': 'HIGH',
                'error': str(e),
                'description': f'SSL/TLS connection failed: {str(e)}'
            })
            print(f"  ❌ SSL Error: {e}")
        
        except socket.timeout:
            ssl_findings.append({
                'type': 'SSL Timeout',
                'severity': 'MEDIUM',
                'description': 'SSL/TLS connection timed out'
            })
            print(f"  ⏱️ SSL connection timed out")
        
        except Exception as e:
            ssl_findings.append({
                'type': 'SSL Analysis Error',
                'severity': 'LOW',
                'error': str(e),
                'description': f'SSL analysis failed: {str(e)}'
            })
            print(f"  ⚠️ SSL analysis error: {e}")
        
        return ssl_findings
    
    def _analyze_protocol_version(self, protocol):
        """Analyze SSL/TLS protocol version security"""
        print(f"  🔍 Analyzing protocol: {protocol}")
        protocol_findings = []
        
        if not protocol:
            protocol_findings.append({
                'type': 'Unknown Protocol',
                'severity': 'MEDIUM',
                'description': 'Unable to determine SSL/TLS protocol version'
            })
            return protocol_findings
        
        # Check for insecure protocols
        insecure_protocols = ['SSLv2', 'SSLv3', 'TLSv1', 'TLSv1.1']
        
        if any(insecure in protocol for insecure in insecure_protocols):
            protocol_findings.append({
                'type': 'Insecure Protocol',
                'severity': 'HIGH',
                'protocol': protocol,
                'description': f'Insecure SSL/TLS protocol in use: {protocol}'
            })
            print(f"    ❌ Insecure protocol: {protocol}")
        
        elif 'TLSv1.2' in protocol:
            protocol_findings.append({
                'type': 'Acceptable Protocol',
                'severity': 'INFO',
                'protocol': protocol,
                'description': f'TLS 1.2 in use - consider upgrading to TLS 1.3'
            })
            print(f"    ⚠️ TLS 1.2 in use - consider TLS 1.3")
        
        elif 'TLSv1.3' in protocol:
            print(f"    ✅ Secure protocol: {protocol}")
        
        else:
            protocol_findings.append({
                'type': 'Unknown Protocol Version',
                'severity': 'MEDIUM',
                'protocol': protocol,
                'description': f'Unknown or unrecognized protocol version: {protocol}'
            })
        
        return protocol_findings
    
    def _analyze_cipher_suite(self, cipher_info):
        """Analyze cipher suite security"""
        cipher_findings = []
        
        if not cipher_info or len(cipher_info) < 3:
            cipher_findings.append({
                'type': 'Unknown Cipher',
                'severity': 'MEDIUM',
                'description': 'Unable to determine cipher suite information'
            })
            return cipher_findings
        
        cipher_name = cipher_info[0]
        protocol = cipher_info[1]
        key_length = cipher_info[2]
        
        print(f"  🔍 Analyzing cipher: {cipher_name} ({key_length} bits)")
        
        # Check for weak ciphers
        weak_ciphers = ['RC4', 'DES', '3DES', 'NULL', 'EXPORT', 'ANON']
        
        if any(weak in cipher_name for weak in weak_ciphers):
            cipher_findings.append({
                'type': 'Weak Cipher',
                'severity': 'HIGH',
                'cipher': cipher_name,
                'key_length': key_length,
                'description': f'Weak cipher suite in use: {cipher_name}'
            })
            print(f"    ❌ Weak cipher: {cipher_name}")
        
        # Check key length
        if key_length < 128:
            cipher_findings.append({
                'type': 'Weak Key Length',
                'severity': 'HIGH',
                'cipher': cipher_name,
                'key_length': key_length,
                'description': f'Weak key length: {key_length} bits (minimum 128 recommended)'
            })
            print(f"    ❌ Weak key length: {key_length} bits")
        
        elif key_length < 256:
            cipher_findings.append({
                'type': 'Moderate Key Length',
                'severity': 'MEDIUM',
                'cipher': cipher_name,
                'key_length': key_length,
                'description': f'Moderate key length: {key_length} bits (256+ recommended)'
            })
            print(f"    ⚠️ Consider stronger key length: {key_length} bits")
        
        else:
            print(f"    ✅ Strong key length: {key_length} bits")
        
        # Check for Perfect Forward Secrecy
        pfs_indicators = ['ECDHE', 'DHE']
        if not any(pfs in cipher_name for pfs in pfs_indicators):
            cipher_findings.append({
                'type': 'No Perfect Forward Secrecy',
                'severity': 'MEDIUM',
                'cipher': cipher_name,
                'description': 'Cipher suite does not provide Perfect Forward Secrecy'
            })
            print(f"    ⚠️ No Perfect Forward Secrecy")
        else:
            print(f"    ✅ Perfect Forward Secrecy supported")
        
        return cipher_findings
    
    def _analyze_certificate(self, cert_binary, cert_text):
        """Analyze SSL certificate security"""
        print(f"  🔍 Analyzing SSL certificate...")
        cert_findings = []
        
        try:
            # Parse certificate with cryptography library
            cert = x509.load_der_x509_certificate(cert_binary, default_backend())
            
            # Check certificate validity
            now = datetime.now()
            not_before = cert.not_valid_before
            not_after = cert.not_valid_after
            
            if now < not_before:
                cert_findings.append({
                    'type': 'Certificate Not Yet Valid',
                    'severity': 'HIGH',
                    'not_before': not_before.isoformat(),
                    'description': f'Certificate not valid until {not_before}'
                })
                print(f"    ❌ Certificate not yet valid (valid from {not_before})")
            
            elif now > not_after:
                cert_findings.append({
                    'type': 'Certificate Expired',
                    'severity': 'CRITICAL',
                    'not_after': not_after.isoformat(),
                    'description': f'Certificate expired on {not_after}'
                })
                print(f"    ❌ Certificate EXPIRED ({not_after})")
            
            else:
                days_to_expiry = (not_after - now).days
                if days_to_expiry < 30:
                    cert_findings.append({
                        'type': 'Certificate Expiring Soon',
                        'severity': 'MEDIUM',
                        'days_to_expiry': days_to_expiry,
                        'expires_on': not_after.isoformat(),
                        'description': f'Certificate expires in {days_to_expiry} days'
                    })
                    print(f"    ⚠️ Certificate expires soon ({days_to_expiry} days)")
                else:
                    print(f"    ✅ Certificate valid until {not_after}")
            
            # Check key algorithm and size
            public_key = cert.public_key()
            key_size = public_key.key_size
            key_type = type(public_key).__name__
            
            print(f"    Key Type: {key_type}, Size: {key_size} bits")
            
            if 'RSA' in key_type and key_size < 2048:
                cert_findings.append({
                    'type': 'Weak RSA Key',
                    'severity': 'HIGH',
                    'key_type': key_type,
                    'key_size': key_size,
                    'description': f'RSA key too small: {key_size} bits (minimum 2048)'
                })
                print(f"    ❌ Weak RSA key: {key_size} bits")
            
            elif 'RSA' in key_type and key_size < 4096:
                cert_findings.append({
                    'type': 'Moderate RSA Key',
                    'severity': 'MEDIUM',
                    'key_type': key_type,
                    'key_size': key_size,
                    'description': f'RSA key could be stronger: {key_size} bits (4096+ recommended)'
                })
                print(f"    ⚠️ Consider stronger RSA key: {key_size} bits")
            
            # Check signature algorithm
            signature_algorithm = cert.signature_algorithm_oid._name
            print(f"    Signature Algorithm: {signature_algorithm}")
            
            weak_signatures = ['md5', 'sha1']
            if any(weak in signature_algorithm.lower() for weak in weak_signatures):
                cert_findings.append({
                    'type': 'Weak Signature Algorithm',
                    'severity': 'HIGH',
                    'algorithm': signature_algorithm,
                    'description': f'Weak signature algorithm: {signature_algorithm}'
                })
                print(f"    ❌ Weak signature algorithm: {signature_algorithm}")
            
            # Check Subject Alternative Names
            try:
                san_extension = cert.extensions.get_extension_for_oid(x509.oid.ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
                san_names = [name.value for name in san_extension.value]
                print(f"    SAN: {', '.join(san_names)}")
                
                # Check for wildcard certificates
                if any('*' in name for name in san_names):
                    cert_findings.append({
                        'type': 'Wildcard Certificate',
                        'severity': 'MEDIUM',
                        'san_names': san_names,
                        'description': 'Wildcard certificate in use - consider specific certificates'
                    })
                    print(f"    ⚠️ Wildcard certificate detected")
                    
            except x509.ExtensionNotFound:
                cert_findings.append({
                    'type': 'No Subject Alternative Names',
                    'severity': 'LOW',
                    'description': 'Certificate lacks Subject Alternative Names extension'
                })
                print(f"    ⚠️ No Subject Alternative Names")
            
        except Exception as e:
            cert_findings.append({
                'type': 'Certificate Analysis Error',
                'severity': 'LOW',
                'error': str(e),
                'description': f'Certificate analysis failed: {str(e)}'
            })
            print(f"    ⚠️ Certificate analysis error: {e}")
        
        return cert_findings
    
    def test_supported_protocols(self, target_ip, port):
        """Test which SSL/TLS protocols are supported"""
        print(f"🔍 Testing supported SSL/TLS protocols on {target_ip}:{port}...")
        protocol_support = {}
        
        protocols_to_test = [
            ('SSLv2', ssl.PROTOCOL_SSLv23),
            ('SSLv3', ssl.PROTOCOL_SSLv23),
            ('TLSv1', ssl.PROTOCOL_TLSv1 if hasattr(ssl, 'PROTOCOL_TLSv1') else None),
            ('TLSv1.1', ssl.PROTOCOL_TLSv1_1 if hasattr(ssl, 'PROTOCOL_TLSv1_1') else None),
            ('TLSv1.2', ssl.PROTOCOL_TLSv1_2 if hasattr(ssl, 'PROTOCOL_TLSv1_2') else None),
            ('TLSv1.3', ssl.PROTOCOL_TLS if hasattr(ssl, 'PROTOCOL_TLS') else None)
        ]
        
        for protocol_name, protocol_const in protocols_to_test:
            if protocol_const is None:
                continue
                
            try:
                context = ssl.SSLContext(protocol_const)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                
                with socket.create_connection((target_ip, port), timeout=5) as sock:
                    with context.wrap_socket(sock) as ssock:
                        protocol_support[protocol_name] = {
                            'supported': True,
                            'version': ssock.version(),
                            'cipher': ssock.cipher()
                        }
                        print(f"  ✅ {protocol_name} supported")
                        
            except (ssl.SSLError, socket.error, OSError):
                protocol_support[protocol_name] = {'supported': False}
                print(f"  ❌ {protocol_name} not supported")
        
        return protocol_support
    
    def test_cipher_suites(self, target_ip, port):
        """Test supported cipher suites"""
        print(f"🔍 Testing cipher suites on {target_ip}:{port}...")
        
        # Common weak cipher suites to test
        weak_ciphers = [
            'RC4-MD5', 'RC4-SHA', 'DES-CBC-SHA', 'DES-CBC3-SHA',
            'NULL-MD5', 'NULL-SHA', 'EXPORT', 'ANON'
        ]
        
        cipher_results = {
            'weak_ciphers_supported': [],
            'strong_ciphers_supported': [],
            'all_supported_ciphers': []
        }
        
        try:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            # Test with default cipher list
            with socket.create_connection((target_ip, port), timeout=10) as sock:
                with context.wrap_socket(sock) as ssock:
                    cipher_info = ssock.cipher()
                    if cipher_info:
                        cipher_results['all_supported_ciphers'].append(cipher_info)
                        
                        # Check if it's a weak cipher
                        cipher_name = cipher_info[0]
                        if any(weak in cipher_name for weak in weak_ciphers):
                            cipher_results['weak_ciphers_supported'].append(cipher_info)
                            print(f"  ❌ Weak cipher supported: {cipher_name}")
                        else:
                            cipher_results['strong_ciphers_supported'].append(cipher_info)
                            print(f"  ✅ Strong cipher: {cipher_name}")
        
        except Exception as e:
            print(f"  ⚠️ Cipher suite testing failed: {e}")
        
        return cipher_results
    
    def test_http_encryption(self, target_ip, port):
        """Test HTTP encryption and security headers"""
        print(f"🌐 Testing HTTP encryption on {target_ip}:{port}...")
        http_findings = []
        
        protocol = "https" if port in [443, 8443, 8444, 8445] else "http"
        base_url = f"{protocol}://{target_ip}:{port}"
        
        try:
            response = requests.get(
                base_url,
                timeout=10,
                verify=False,
                allow_redirects=False
            )
            
            # Check if HTTP redirects to HTTPS
            if protocol == "http":
                if response.status_code in [301, 302, 307, 308]:
                    location = response.headers.get('Location', '')
                    if location.startswith('https://'):
                        print(f"  ✅ HTTP redirects to HTTPS")
                    else:
                        http_findings.append({
                            'type': 'No HTTPS Redirect',
                            'severity': 'MEDIUM',
                            'description': 'HTTP does not redirect to HTTPS'
                        })
                        print(f"  ⚠️ HTTP does not redirect to HTTPS")
                else:
                    http_findings.append({
                        'type': 'HTTP Accessible',
                        'severity': 'HIGH',
                        'description': 'Service accessible over unencrypted HTTP'
                    })
                    print(f"  ❌ Service accessible over unencrypted HTTP")
            
            # Check security headers
            security_headers = self._check_security_headers(response.headers)
            http_findings.extend(security_headers)
            
        except requests.exceptions.SSLError as e:
            http_findings.append({
                'type': 'HTTPS SSL Error',
                'severity': 'HIGH',
                'error': str(e),
                'description': f'HTTPS connection failed with SSL error: {str(e)}'
            })
            print(f"  ❌ HTTPS SSL error: {e}")
        
        except Exception as e:
            print(f"  ⚠️ HTTP encryption test failed: {e}")
        
        return http_findings
    
    def _check_security_headers(self, headers):
        """Check for security-related HTTP headers"""
        print(f"  🔍 Checking security headers...")
        header_findings = []
        
        # Required security headers
        security_headers_check = {
            'Strict-Transport-Security': {
                'present': 'Strict-Transport-Security' in headers,
                'severity': 'HIGH' if 'Strict-Transport-Security' not in headers else None,
                'description': 'HSTS header missing - connections may be downgraded to HTTP'
            },
            'X-Frame-Options': {
                'present': 'X-Frame-Options' in headers,
                'severity': 'MEDIUM' if 'X-Frame-Options' not in headers else None,
                'description': 'X-Frame-Options header missing - vulnerable to clickjacking'
            },
            'X-Content-Type-Options': {
                'present': 'X-Content-Type-Options' in headers,
                'severity': 'MEDIUM' if 'X-Content-Type-Options' not in headers else None,
                'description': 'X-Content-Type-Options header missing - MIME sniffing attacks possible'
            },
            'X-XSS-Protection': {
                'present': 'X-XSS-Protection' in headers,
                'severity': 'MEDIUM' if 'X-XSS-Protection' not in headers else None,
                'description': 'X-XSS-Protection header missing'
            },
            'Content-Security-Policy': {
                'present': 'Content-Security-Policy' in headers,
                'severity': 'MEDIUM' if 'Content-Security-Policy' not in headers else None,
                'description': 'Content-Security-Policy header missing - XSS protection reduced'
            }
        }
        
        for header_name, check_info in security_headers_check.items():
            if not check_info['present'] and check_info['severity']:
                header_findings.append({
                    'type': 'Missing Security Header',
                    'severity': check_info['severity'],
                    'header': header_name,
                    'description': check_info['description']
                })
                print(f"    ❌ Missing: {header_name}")
            elif check_info['present']:
                print(f"    ✅ Present: {header_name}")
        
        # Check for information disclosure headers
        disclosure_headers = ['Server', 'X-Powered-By', 'X-AspNet-Version']
        for header in disclosure_headers:
            if header in headers:
                header_findings.append({
                    'type': 'Information Disclosure Header',
                    'severity': 'LOW',
                    'header': header,
                    'value': headers[header],
                    'description': f'Server information disclosed in {header} header'
                })
                print(f"    ⚠️ Information disclosure: {header}: {headers[header]}")
        
        return header_findings
    
    def analyze_device_encryption(self, device_name, device_config):
        """Complete encryption analysis for a medical device"""
        print(f"\n🔒 Analyzing Encryption: {device_name.upper()}")
        print("=" * 60)
        
        target_ip = device_config['ip']
        ports = device_config['ports']
        
        all_encryption_findings = []
        
        for port in ports:
            print(f"\n🔍 Analyzing port {port}...")
            
            # SSL/TLS analysis for HTTPS ports
            if port in [443, 8443, 8444, 8445]:
                ssl_findings = self.analyze_ssl_tls(target_ip, port)
                all_encryption_findings.extend(ssl_findings)
                
                # Test supported protocols
                protocol_support = self.test_supported_protocols(target_ip, port)
                
                # Test cipher suites
                cipher_results = self.test_cipher_suites(target_ip, port)
                
                # Add weak protocol findings
                for protocol, info in protocol_support.items():
                    if info.get('supported') and protocol in ['SSLv2', 'SSLv3', 'TLSv1', 'TLSv1.1']:
                        all_encryption_findings.append({
                            'type': 'Insecure Protocol Supported',
                            'severity': 'HIGH',
                            'protocol': protocol,
                            'port': port,
                            'description': f'Insecure protocol {protocol} supported on port {port}'
                        })
                
                # Add weak cipher findings
                for weak_cipher in cipher_results.get('weak_ciphers_supported', []):
                    all_encryption_findings.append({
                        'type': 'Weak Cipher Supported',
                        'severity': 'HIGH',
                        'cipher': weak_cipher[0],
                        'port': port,
                        'description': f'Weak cipher {weak_cipher[0]} supported on port {port}'
                    })
            
            # HTTP encryption analysis
            if port in [80, 8080, 8081, 8082, 443, 8443, 8444, 8445]:
                http_findings = self.test_http_encryption(target_ip, port)
                all_encryption_findings.extend(http_findings)
        
        self.analysis_results['encryption_findings'].extend(all_encryption_findings)
        
        print(f"\n📊 Encryption Analysis Summary for {device_name}:")
        print(f"  Total Findings: {len(all_encryption_findings)}")
        critical = len([f for f in all_encryption_findings if f.get('severity') == 'CRITICAL'])
        high = len([f for f in all_encryption_findings if f.get('severity') == 'HIGH'])
        medium = len([f for f in all_encryption_findings if f.get('severity') == 'MEDIUM'])
        print(f"  🔴 Critical: {critical}")
        print(f"  🟡 High: {high}")
        print(f"  🟠 Medium: {medium}")
        
        return all_encryption_findings
    
    def test_data_encryption_at_rest(self, device_name, device_config):
        """Test for data encryption at rest indicators"""
        print(f"💾 Testing data encryption at rest for {device_name}...")
        rest_encryption_findings = []
        
        target_ip = device_config['ip']
        
        # Check for database files or backups accessible via web
        test_files = [
            '/database.db', '/backup.sql', '/data.sqlite',
            '/config.db', '/patients.db', '/medical_records.db',
            '/backup/database.sql', '/exports/data.csv'
        ]
        
        for port in [80, 8080, 8081, 8082, 443, 8443, 8444, 8445]:
            protocol = "https" if port in [443, 8443, 8444, 8445] else "http"
            base_url = f"{protocol}://{target_ip}:{port}"
            
            for test_file in test_files:
                try:
                    response = requests.get(
                        f"{base_url}{test_file}",
                        timeout=5,
                        verify=False
                    )
                    
                    if response.status_code == 200 and len(response.content) > 100:
                        # Check if data appears to be encrypted
                        content_sample = response.content[:1000]
                        
                        # Simple heuristic: if data contains mostly printable ASCII, likely unencrypted
                        printable_ratio = sum(32 <= byte <= 126 for byte in content_sample) / len(content_sample)
                        
                        if printable_ratio > 0.7:  # Likely unencrypted
                            rest_encryption_findings.append({
                                'type': 'Unencrypted Data File',
                                'severity': 'CRITICAL',
                                'file_path': test_file,
                                'port': port,
                                'description': f'Potentially unencrypted data file accessible: {test_file}'
                            })
                            print(f"  ❌ Unencrypted data file found: {test_file}")
                        else:
                            print(f"  ✅ Data file appears encrypted: {test_file}")
                            
                except:
                    pass
        
        return rest_encryption_findings
    
    def generate_encryption_report(self, output_file=None):
        """Generate encryption analysis report"""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"../reports/encryption_analysis_{timestamp}.json"
        
        self.analysis_results['analysis_end_time'] = datetime.now().isoformat()
        
        # Calculate statistics
        total_findings = len(self.analysis_results['encryption_findings'])
        critical_findings = len([f for f in self.analysis_results['encryption_findings'] if f.get('severity') == 'CRITICAL'])
        high_findings = len([f for f in self.analysis_results['encryption_findings'] if f.get('severity') == 'HIGH'])
        medium_findings = len([f for f in self.analysis_results['encryption_findings'] if f.get('severity') == 'MEDIUM'])
        
        self.analysis_results['statistics'] = {
            'total_findings': total_findings,
            'critical_findings': critical_findings,
            'high_findings': high_findings,
            'medium_findings': medium_findings
        }
        
        # Save report
        try:
            with open(output_file, 'w') as f:
                json.dump(self.analysis_results, f, indent=2)
            print(f"\n📄 Encryption analysis report saved to: {output_file}")
        except Exception as e:
            print(f"❌ Error saving report: {e}")
        
        # Print summary
        print(f"\n📊 ENCRYPTION ANALYSIS REPORT")
        print("=" * 40)
        print(f"Total Encryption Findings: {total_findings}")
        print(f"🔴 Critical Issues: {critical_findings}")
        print(f"🟡 High Issues: {high_findings}")
        print(f"🟠 Medium Issues: {medium_findings}")
        
        if critical_findings > 0:
            print("\n⚠️ CRITICAL ENCRYPTION VULNERABILITIES FOUND!")
        
        return output_file

def main():
    """Main execution function"""
    print("🔒 Medical Device Encryption Security Analyzer")
    print("=" * 50)
    
    analyzer = EncryptionAnalyzer()
    
    # Load targets from config
    for device_name, device_config in analyzer.config.get('scan_targets', {}).items():
        analyzer.analyze_device_encryption(device_name, device_config)
        
        # Test data encryption at rest
        rest_findings = analyzer.test_data_encryption_at_rest(device_name, device_config)
        analyzer.analysis_results['encryption_findings'].extend(rest_findings)
    
    report_file = analyzer.generate_encryption_report()
    print(f"\nEncryption analysis complete! Check {report_file} for detailed results.")

if __name__ == "__main__":
    main()
