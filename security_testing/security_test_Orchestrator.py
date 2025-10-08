#!/usr/bin/env python3
"""
Medical IoT Security Test Orchestrator
Coordinates all security testing modules and generates comprehensive reports
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import argparse
import sys
import os

# Import our security testing modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from vulnerability_scanner import MedicalVulnerabilityScanner
    from authentication_tester import AuthenticationTester
    from encryption_analyzer import EncryptionAnalyzer
    from protocol_fuzzer import ProtocolFuzzer
    from security_reporter import SecurityReporter
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure all security testing modules are in the same directory")
    sys.exit(1)

class SecurityTestOrchestrator:
    """
    Main orchestrator class that coordinates all security testing activities
    """
    
    def __init__(self, config_file: str = "config/security_config.json"):
        self.config_file = config_file
        self.config = self.load_config()
        self.setup_logging()
        
        # Initialize testing modules
        self.vulnerability_scanner = MedicalVulnerabilityScanner(config_file)
        self.auth_tester = AuthenticationTester(config_file)
        self.encryption_analyzer = EncryptionAnalyzer(config_file)
        self.protocol_fuzzer = ProtocolFuzzer(config_file)
        self.security_reporter = SecurityReporter(config_file)
        
        self.logger = logging.getLogger(__name__)
        
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            return config
        except FileNotFoundError:
            self.logger.warning(f"Config file {self.config_file} not found, using defaults")
            return self.get_default_config()
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing config file: {e}")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            "scan_timeouts": {
                "port_scan": 300,
                "vulnerability_scan": 600,
                "auth_test": 180,
                "encryption_test": 120,
                "protocol_fuzz": 300
            },
            "parallel_scans": True,
            "max_concurrent_scans": 3,
            "retry_attempts": 2,
            "report_formats": ["html", "json"],
            "compliance_frameworks": ["HIPAA", "FDA"],
            "device_profiles": {
                "infusion_pump": {
                    "common_ports": [80, 443, 22, 23, 8080, 8443],
                    "protocols": ["http", "https", "ssh", "telnet"],
                    "critical_services": ["medication_delivery", "patient_data"]
                },
                "patient_monitor": {
                    "common_ports": [80, 443, 8080, 104, 2404],
                    "protocols": ["http", "https", "hl7", "dicom"],
                    "critical_services": ["vital_signs", "alarms", "data_export"]
                },
                "ventilator": {
                    "common_ports": [80, 443, 22, 502, 8080],
                    "protocols": ["http", "https", "ssh", "modbus"],
                    "critical_services": ["respiratory_control", "patient_monitoring"]
                }
            }
        }
    
    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'logs/orchestrator_{datetime.now().strftime("%Y%m%d")}.log'),
                logging.StreamHandler()
            ]
        )
    
    async def discover_devices(self, target_range: str) -> List[Dict[str, Any]]:
        """
        Discover medical devices on the network
        """
        self.logger.info(f"Starting device discovery for range: {target_range}")
        
        discovered_devices = []
        
        try:
            # Use vulnerability scanner's discovery functionality
            devices = await self.vulnerability_scanner.discover_medical_devices(target_range)
            
            for device in devices:
                device_info = {
                    'ip_address': device.get('ip'),
                    'hostname': device.get('hostname', 'Unknown'),
                    'mac_address': device.get('mac', 'Unknown'),
                    'open_ports': device.get('ports', []),
                    'detected_services': device.get('services', []),
                    'device_type': self.identify_device_type(device),
                    'discovery_time': datetime.now().isoformat()
                }
                discovered_devices.append(device_info)
        
        except Exception as e:
            self.logger.error(f"Error during device discovery: {e}")
        
        self.logger.info(f"Discovered {len(discovered_devices)} devices")
        return discovered_devices
    
    def identify_device_type(self, device: Dict[str, Any]) -> str:
        """
        Identify device type based on discovered characteristics
        """
        ports = device.get('ports', [])
        services = device.get('services', [])
        hostname = device.get('hostname', '').lower()
        
        # Check for common medical device indicators
        if any(keyword in hostname for keyword in ['pump', 'infusion']):
            return 'infusion_pump'
        elif any(keyword in hostname for keyword in ['monitor', 'vital']):
            return 'patient_monitor'
        elif any(keyword in hostname for keyword in ['ventilator', 'respiratory']):
            return 'ventilator'
        elif any(keyword in hostname for keyword in ['mri', 'scanner', 'imaging']):
            return 'imaging_device'
        
        # Check by port patterns
        if 104 in ports or 2404 in ports:  # HL7 ports
            return 'patient_monitor'
        elif 502 in ports:  # Modbus
            return 'ventilator'
        elif 8080 in ports and 443 in ports:
            return 'infusion_pump'
        
        return 'unknown_medical_device'
    
    async def run_security_assessment(self, target: str, device_type: str = None, 
                                    assessment_profile: str = "comprehensive") -> Dict[str, Any]:
        """
        Run comprehensive security assessment on a target device
        """
        self.logger.info(f"Starting security assessment for {target}")
        
        assessment_start_time = time.time()
        results = {
            'target': target,
            'device_type': device_type or 'unknown',
            'assessment_profile': assessment_profile,
            'start_time': datetime.now().isoformat(),
            'vulnerabilities': [],
            'auth_vulnerabilities': [],
            'encryption_issues': [],
            'protocol_vulnerabilities': [],
            'compliance_results': {},
            'test_results': {}
        }
        
        try:
            if self.config.get('parallel_scans', True):
                # Run tests in parallel for faster execution
                await self.run_parallel_assessment(target, device_type, results)
            else:
                # Run tests sequentially
                await self.run_sequential_assessment(target, device_type, results)
            
            # Calculate assessment duration
            assessment_duration = time.time() - assessment_start_time
            results['duration_seconds'] = round(assessment_duration, 2)
            results['end_time'] = datetime.now().isoformat()
            
            self.logger.info(f"Completed security assessment for {target} in {assessment_duration:.2f} seconds")
            
        except Exception as e:
            self.logger.error(f"Error during security assessment of {target}: {e}")
            results['error'] = str(e)
            results['status'] = 'FAILED'
        else:
            results['status'] = 'COMPLETED'
        
        return results
    
    async def run_parallel_assessment(self, target: str, device_type: str, results: Dict[str, Any]):
        """Run security tests in parallel"""
        self.logger.info(f"Running parallel assessment on {target}")
        
        # Create tasks for different test types
        tasks = []
        
        # Vulnerability scanning
        tasks.append(self.run_vulnerability_scan(target, device_type))
        
        # Authentication testing
        tasks.append(self.run_authentication_tests(target, device_type))
        
        # Encryption analysis
        tasks.append(self.run_encryption_analysis(target, device_type))
        
        # Protocol fuzzing (if enabled)
        if self.config.get('enable_protocol_fuzzing', False):
            tasks.append(self.run_protocol_fuzzing(target, device_type))
        
        # Execute all tasks concurrently
        try:
            test_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for i, result in enumerate(test_results):
                if isinstance(result, Exception):
                    self.logger.error(f"Test {i} failed: {result}")
                    continue
                
                # Merge results based on test type
                if i == 0:  # Vulnerability scan
                    results['vulnerabilities'].extend(result.get('vulnerabilities', []))
                    results['test_results']['vulnerability_scan'] = result
                elif i == 1:  # Auth tests
                    results['auth_vulnerabilities'].extend(result.get('vulnerabilities', []))
                    results['test_results']['authentication'] = result
                elif i == 2:  # Encryption analysis
                    results['encryption_issues'].extend(result.get('issues', []))
                    results['test_results']['encryption'] = result
                elif i == 3:  # Protocol fuzzing
                    results['protocol_vulnerabilities'].extend(result.get('vulnerabilities', []))
                    results['test_results']['protocol_fuzzing'] = result
        
        except Exception as e:
            self.logger.error(f"Error in parallel assessment: {e}")
            raise
    
    async def run_sequential_assessment(self, target: str, device_type: str, results: Dict[str, Any]):
        """Run security tests sequentially"""
        self.logger.info(f"Running sequential assessment on {target}")
        
        try:
            # 1. Vulnerability scanning
            self.logger.info("Starting vulnerability scan...")
            vuln_results = await self.run_vulnerability_scan(target, device_type)
            results['vulnerabilities'].extend(vuln_results.get('vulnerabilities', []))
            results['test_results']['vulnerability_scan'] = vuln_results
            
            # 2. Authentication testing
            self.logger.info("Starting authentication tests...")
            auth_results = await self.run_authentication_tests(target, device_type)
            results['auth_vulnerabilities'].extend(auth_results.get('vulnerabilities', []))
            results['test_results']['authentication'] = auth_results
            
            # 3. Encryption analysis
            self.logger.info("Starting encryption analysis...")
            enc_results = await self.run_encryption_analysis(target, device_type)
            results['encryption_issues'].extend(enc_results.get('issues', []))
            results['test_results']['encryption'] = enc_results
            
            # 4. Protocol fuzzing (if enabled)
            if self.config.get('enable_protocol_fuzzing', False):
                self.logger.info("Starting protocol fuzzing...")
                fuzz_results = await self.run_protocol_fuzzing(target, device_type)
                results['protocol_vulnerabilities'].extend(fuzz_results.get('vulnerabilities', []))
                results['test_results']['protocol_fuzzing'] = fuzz_results
        
        except Exception as e:
            self.logger.error(f"Error in sequential assessment: {e}")
            raise
    
    async def run_vulnerability_scan(self, target: str, device_type: str) -> Dict[str, Any]:
        """Run vulnerability scanning"""
        try:
            timeout = self.config.get('scan_timeouts', {}).get('vulnerability_scan', 600)
            scan_results = await asyncio.wait_for(
                self.vulnerability_scanner.scan_target(target, device_type),
                timeout=timeout
            )
            return scan_results
        except asyncio.TimeoutError:
            self.logger.warning(f"Vulnerability scan timed out for {target}")
            return {'vulnerabilities': [], 'error': 'Scan timeout'}
        except Exception as e:
            self.logger.error(f"Vulnerability scan failed for {target}: {e}")
            return {'vulnerabilities': [], 'error': str(e)}
    
    async def run_authentication_tests(self, target: str, device_type: str) -> Dict[str, Any]:
        """Run authentication security tests"""
        try:
            timeout = self.config.get('scan_timeouts', {}).get('auth_test', 180)
            auth_results = await asyncio.wait_for(
                self.auth_tester.test_authentication_security(target, device_type),
                timeout=timeout
            )
            return auth_results
        except asyncio.TimeoutError:
            self.logger.warning(f"Authentication test timed out for {target}")
            return {'vulnerabilities': [], 'error': 'Auth test timeout'}
        except Exception as e:
            self.logger.error(f"Authentication test failed for {target}: {e}")
            return {'vulnerabilities': [], 'error': str(e)}
    
    async def run_encryption_analysis(self, target: str, device_type: str) -> Dict[str, Any]:
        """Run encryption analysis"""
        try:
            timeout = self.config.get('scan_timeouts', {}).get('encryption_test', 120)
            enc_results = await asyncio.wait_for(
                self.encryption_analyzer.analyze_encryption(target, device_type),
                timeout=timeout
            )
            return enc_results
        except asyncio.TimeoutError:
            self.logger.warning(f"Encryption analysis timed out for {target}")
            return {'issues': [], 'error': 'Encryption analysis timeout'}
        except Exception as e:
            self.logger.error(f"Encryption analysis failed for {target}: {e}")
            return {'issues': [], 'error': str(e)}
    
    async def run_protocol_fuzzing(self, target: str, device_type: str) -> Dict[str, Any]:
        """Run protocol fuzzing tests"""
        try:
            timeout = self.config.get('scan_timeouts', {}).get('protocol_fuzz', 300)
            fuzz_results = await asyncio.wait_for(
                self.protocol_fuzzer.fuzz_protocols(target, device_type),
                timeout=timeout
            )
            return fuzz_results
        except asyncio.TimeoutError:
            self.logger.warning(f"Protocol fuzzing timed out for {target}")
            return {'vulnerabilities': [], 'error': 'Fuzzing timeout'}
        except Exception as e:
            self.logger.error(f"Protocol fuzzing failed for {target}: {e}")
            return {'vulnerabilities': [], 'error': str(e)}
    
    async def run_compliance_checks(self, target: str, device_type: str, 
                                  scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """Run compliance checks based on scan results"""
        self.logger.info(f"Running compliance checks for {target}")
        
        compliance_results = {}
        frameworks = self.config.get('compliance_frameworks', ['HIPAA'])
        
        for framework in frameworks:
            try:
                if framework == 'HIPAA':
                    compliance_results[framework] = await self.check_hipaa_compliance(
                        target, device_type, scan_results
                    )
                elif framework == 'FDA':
                    compliance_results[framework] = await self.check_fda_compliance(
                        target, device_type, scan_results
                    )
                # Add more frameworks as needed
                
            except Exception as e:
                self.logger.error(f"Error checking {framework} compliance: {e}")
                compliance_results[framework] = []
        
        return compliance_results
    
    async def check_hipaa_compliance(self, target: str, device_type: str, 
                                   scan_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check HIPAA compliance requirements"""
        checks = []
        
        # Check encryption in transit
        has_https = any(vuln.get('type') == 'HTTPS_Available' for vuln in scan_results.get('vulnerabilities', []))
        checks.append({
            'requirement': 'Data Encryption in Transit (§164.312(e)(1))',
            'status': 'PASS' if has_https else 'FAIL',
            'evidence': 'HTTPS detected' if has_https else 'No HTTPS encryption found',
            'notes': 'HIPAA requires encryption of PHI in transit'
        })
        
        # Check access controls
        has_auth = not any(vuln.get('type') == 'Default_Credentials' for vuln in scan_results.get('auth_vulnerabilities', []))
        checks.append({
            'requirement': 'Access Controls (§164.312(a)(1))',
            'status': 'PASS' if has_auth else 'FAIL',
            'evidence': 'No default credentials' if has_auth else 'Default credentials detected',
            'notes': 'HIPAA requires unique user identification and authentication'
        })
        
        # Check audit controls
        has_logging = any(service.get('name') == 'syslog' for service in scan_results.get('test_results', {}).get('vulnerability_scan', {}).get('services', []))
        checks.append({
            'requirement': 'Audit Controls (§164.312(b))',
            'status': 'PASS' if has_logging else 'PARTIAL',
            'evidence': 'Logging service detected' if has_logging else 'No logging service detected',
            'notes': 'HIPAA requires audit logs for PHI access'
        })
        
        # Check data integrity
        has_integrity_check = not any(vuln.get('type') == 'Data_Integrity' for vuln in scan_results.get('vulnerabilities', []))
        checks.append({
            'requirement': 'Data Integrity (§164.312(c)(1))',
            'status': 'PASS' if has_integrity_check else 'FAIL',
            'evidence': 'No integrity issues' if has_integrity_check else 'Data integrity concerns detected',
            'notes': 'HIPAA requires protection against improper PHI alteration'
        })
        
        return checks
    
    async def check_fda_compliance(self, target: str, device_type: str, 
                                 scan_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check FDA cybersecurity requirements"""
        checks = []
        
        # Check for known vulnerabilities
        has_critical_vulns = any(vuln.get('severity') == 'CRITICAL' for vuln in scan_results.get('vulnerabilities', []))
        checks.append({
            'requirement': 'Cybersecurity Risk Management (FDA Guidance)',
            'status': 'FAIL' if has_critical_vulns else 'PASS',
            'evidence': 'Critical vulnerabilities found' if has_critical_vulns else 'No critical vulnerabilities',
            'notes': 'FDA requires manufacturers to address known cybersecurity vulnerabilities'
        })
        
        # Check secure communication
        has_encryption = not any(issue.get('type') == 'Weak_Encryption' for issue in scan_results.get('encryption_issues', []))
        checks.append({
            'requirement': 'Secure Communications',
            'status': 'PASS' if has_encryption else 'FAIL',
            'evidence': 'Strong encryption detected' if has_encryption else 'Weak or no encryption',
            'notes': 'FDA recommends strong encryption for device communications'
        })
        
        return checks
    
    async def generate_comprehensive_report(self, assessment_results: Dict[str, Any], 
                                          device_info: Dict[str, Any]) -> Dict[str, str]:
        """Generate comprehensive security report"""
        self.logger.info(f"Generating comprehensive report for {device_info.get('device_id', 'Unknown')}")
        
        try:
            # Run compliance checks
            compliance_results = await self.run_compliance_checks(
                assessment_results['target'],
                assessment_results.get('device_type', 'unknown'),
                assessment_results
            )
            
            # Generate reports using SecurityReporter
            report_formats = self.config.get('report_formats', ['html', 'json'])
            
            generated_reports = self.security_reporter.generate_full_report(
                scan_results=assessment_results,
                compliance_results=compliance_results,
                device_info=device_info,
                formats=report_formats
            )
            
            return generated_reports
            
        except Exception as e:
            self.logger.error(f"Error generating comprehensive report: {e}")
            raise
    
    async def run_bulk_assessment(self, target_range: str, 
                                assessment_profile: str = "comprehensive") -> Dict[str, Any]:
        """Run security assessment on multiple devices"""
        self.logger.info(f"Starting bulk assessment for range: {target_range}")
        
        bulk_results = {
            'target_range': target_range,
            'assessment_profile': assessment_profile,
            'start_time': datetime.now().isoformat(),
            'device_assessments': [],
            'summary': {
                'total_devices': 0,
                'successful_assessments': 0,
                'failed_assessments': 0,
                'total_vulnerabilities': 0,
                'critical_vulnerabilities': 0
            }
        }
        
        try:
            # Discover devices
            discovered_devices = await self.discover_devices(target_range)
            bulk_results['summary']['total_devices'] = len(discovered_devices)
            
            # Limit concurrent assessments
            max_concurrent = self.config.get('max_concurrent_scans', 3)
            semaphore = asyncio.Semaphore(max_concurrent)
            
            async def assess_device(device):
                async with semaphore:
                    try:
                        # Run security assessment
                        assessment_results = await self.run_security_assessment(
                            device['ip_address'],
                            device['device_type'],
                            assessment_profile
                        )
                        
                        # Generate device info for reporting
                        device_info = {
                            'device_id': f"{device['device_type'].upper()}_{device['ip_address'].replace('.', '_')}",
                            'device_type': device['device_type'],
                            'ip_address': device['ip_address'],
                            'hostname': device['hostname'],
                            'mac_address': device['mac_address']
                        }
                        
                        # Generate reports
                        generated_reports = await self.generate_comprehensive_report(
                            assessment_results,
                            device_info
                        )
                        
                        device_result = {
                            'device_info': device_info,
                            'assessment_results': assessment_results,
                            'generated_reports': generated_reports,
                            'status': 'SUCCESS'
                        }
                        
                        # Update summary
                        bulk_results['summary']['successful_assessments'] += 1
                        
                        # Count vulnerabilities
                        total_vulns = (
                            len(assessment_results.get('vulnerabilities', [])) +
                            len(assessment_results.get('auth_vulnerabilities', [])) +
                            len(assessment_results.get('encryption_issues', [])) +
                            len(assessment_results.get('protocol_vulnerabilities', []))
                        )
                        bulk_results['summary']['total_vulnerabilities'] += total_vulns
                        
                        # Count critical vulnerabilities
                        critical_vulns = sum(1 for vuln in 
                                           assessment_results.get('vulnerabilities', []) +
                                           assessment_results.get('auth_vulnerabilities', [])
                                           if vuln.get('severity') == 'CRITICAL')
                        bulk_results['summary']['critical_vulnerabilities'] += critical_vulns
                        
                        return device_result
                        
                    except Exception as e:
                        self.logger.error(f"Failed to assess device {device['ip_address']}: {e}")
                        bulk_results['summary']['failed_assessments'] += 1
                        return {
                            'device_info': device,
                            'error': str(e),
                            'status': 'FAILED'
                        }
            
            # Run assessments on all discovered devices
            device_tasks = [assess_device(device) for device in discovered_devices]
            device_results = await asyncio.gather(*device_tasks, return_exceptions=True)
            
            # Process results
            for result in device_results:
                if isinstance(result, Exception):
                    self.logger.error(f"Device assessment exception: {result}")
                    bulk_results['summary']['failed_assessments'] += 1
                else:
                    bulk_results['device_assessments'].append(result)
            
            bulk_results['end_time'] = datetime.now().isoformat()
            bulk_results['status'] = 'COMPLETED'
            
            # Generate bulk summary report
            await self.generate_bulk_summary_report(bulk_results)
            
            self.logger.info(f"Completed bulk assessment: {bulk_results['summary']}")
            
        except Exception as e:
            self.logger.error(f"Error in bulk assessment: {e}")
            bulk_results['error'] = str(e)
            bulk_results['status'] = 'FAILED'
            bulk_results['end_time'] = datetime.now().isoformat()
        
        return bulk_results
    
    async def generate_bulk_summary_report(self, bulk_results: Dict[str, Any]):
        """Generate summary report for bulk assessment"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Generate HTML summary
        summary_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Bulk Security Assessment Summary</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background: #2c3e50; color: white; padding: 20px; border-radius: 5px; }}
                .summary {{ background: #ecf0f1; padding: 15px; margin: 20px 0; border-radius: 5px; }}
                .device {{ margin: 10px 0; padding: 10px; border: 1px solid #ddd; border-radius: 5px; }}
                .success {{ border-color: #27ae60; background: #eafaf1; }}
                .failed {{ border-color: #e74c3c; background: #fdf2f2; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #34495e; color: white; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Bulk Medical IoT Security Assessment Summary</h1>
                <p>Target Range: {bulk_results['target_range']}</p>
                <p>Assessment Time: {bulk_results['start_time']}</p>
            </div>
            
            <div class="summary">
                <h2>Assessment Summary</h2>
                <p><strong>Total Devices:</strong> {bulk_results['summary']['total_devices']}</p>
                <p><strong>Successful Assessments:</strong> {bulk_results['summary']['successful_assessments']}</p>
                <p><strong>Failed Assessments:</strong> {bulk_results['summary']['failed_assessments']}</p>
                <p><strong>Total Vulnerabilities:</strong> {bulk_results['summary']['total_vulnerabilities']}</p>
                <p><strong>Critical Vulnerabilities:</strong> {bulk_results['summary']['critical_vulnerabilities']}</p>
            </div>
            
            <h2>Device Assessment Results</h2>
        """
        
        for assessment in bulk_results['device_assessments']:
            device_info = assessment['device_info']
            status_class = 'success' if assessment['status'] == 'SUCCESS' else 'failed'
            
            summary_html += f"""
            <div class="device {status_class}">
                <h3>{device_info.get('device_id', 'Unknown Device')}</h3>
                <p><strong>Type:</strong> {device_info.get('device_type', 'Unknown')}</p>
                <p><strong>IP Address:</strong> {device_info.get('ip_address', 'Unknown')}</p>
                <p><strong>Status:</strong> {assessment['status']}</p>
            """
            
            if assessment['status'] == 'SUCCESS' and 'generated_reports' in assessment:
                summary_html += "<p><strong>Generated Reports:</strong></p><ul>"
                for format_type, file_path in assessment['generated_reports'].items():
                    summary_html += f"<li>{format_type.upper()}: {file_path}</li>"
                summary_html += "</ul>"
            
            summary_html += "</div>"
        
        summary_html += """
            </body>
            </html>
        """
        
        # Save summary report
        summary_path = f"reports/bulk_assessment_summary_{timestamp}.html"
        with open(summary_path, 'w') as f:
            f.write(summary_html)
        
        self.logger.info(f"Generated bulk summary report: {summary_path}")

def main():
    """Main entry point for the security test orchestrator"""
    parser = argparse.ArgumentParser(description='Medical IoT Security Test Orchestrator')
    parser.add_argument('target', help='Target IP address or range (e.g., 192.168.1.100 or 192.168.1.0/24)')
    parser.add_argument('--config', default='config/security_config.json', 
                       help='Configuration file path')
    parser.add_argument('--device-type', choices=['infusion_pump', 'patient_monitor', 'ventilator', 'unknown'],
                       default='unknown', help='Device type for targeted testing')
    parser.add_argument('--profile', choices=['quick', 'comprehensive', 'compliance'], 
                       default='comprehensive', help='Assessment profile')
    parser.add_argument('--bulk', action='store_true', 
                       help='Run bulk assessment on network range')
    parser.add_argument('--parallel', action='store_true', default=True,
                       help='Run tests in parallel (default: True)')
    parser.add_argument('--formats', nargs='+', choices=['html', 'json', 'csv'],
                       default=['html', 'json'], help='Report formats')
    
    args = parser.parse_args()
    
    async def run_assessment():
        try:
            # Initialize orchestrator
            orchestrator = SecurityTestOrchestrator(args.config)
            
            # Update config based on arguments
            orchestrator.config['parallel_scans'] = args.parallel
            orchestrator.config['report_formats'] = args.formats
            
            if args.bulk:
                # Run bulk assessment
                print(f"Starting bulk security assessment for range: {args.target}")
                results = await orchestrator.run_bulk_assessment(args.target, args.profile)
                
                print("\n=== BULK ASSESSMENT SUMMARY ===")
                print(f"Total Devices: {results['summary']['total_devices']}")
                print(f"Successful: {results['summary']['successful_assessments']}")
                print(f"Failed: {results['summary']['failed_assessments']}")
                print(f"Total Vulnerabilities: {results['summary']['total_vulnerabilities']}")
                print(f"Critical Vulnerabilities: {results['summary']['critical_vulnerabilities']}")
                
            else:
                # Run single device assessment
                print(f"Starting security assessment for device: {args.target}")
                
                # Create device info
                device_info = {
                    'device_id': f"{args.device_type.upper()}_{args.target.replace('.', '_')}",
                    'device_type': args.device_type,
                    'ip_address': args.target
                }
                
                # Run assessment
                assessment_results = await orchestrator.run_security_assessment(
                    args.target, args.device_type, args.profile
                )
                
                # Generate reports
                generated_reports = await orchestrator.generate_comprehensive_report(
                    assessment_results, device_info
                )
                
                print("\n=== ASSESSMENT COMPLETED ===")
                print(f"Status: {assessment_results.get('status', 'Unknown')}")
                print(f"Duration: {assessment_results.get('duration_seconds', 0):.2f} seconds")
                
                total_vulnerabilities = (
                    len(assessment_results.get('vulnerabilities', [])) +
                    len(assessment_results.get('auth_vulnerabilities', [])) +
                    len(assessment_results.get('encryption_issues', [])) +
                    len(assessment_results.get('protocol_vulnerabilities', []))
                )
                print(f"Total Vulnerabilities Found: {total_vulnerabilities}")
                
                print("\nGenerated Reports:")
                for format_type, file_path in generated_reports.items():
                    print(f"  {format_type.upper()}: {file_path}")
        
        except KeyboardInterrupt:
            print("\nAssessment interrupted by user")
        except Exception as e:
            print(f"Error during assessment: {e}")
            return 1
        
        return 0
    
    # Run the assessment
    exit_code = asyncio.run(run_assessment())
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
