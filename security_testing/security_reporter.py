#!/usr/bin/env python3
"""
Medical IoT Security Reporter
Generates comprehensive security assessment reports for medical devices
"""

import json
import datetime
import os
import sqlite3
from typing import Dict, List, Any
import jinja2
from pathlib import Path
import logging

class SecurityReporter:
    def __init__(self, config_path: str = "config/security_config.json"):
        """Initialize the Security Reporter"""
        self.config = self.load_config(config_path)
        self.db_path = "reports/security_assessments.db"
        self.reports_dir = Path("reports")
        self.reports_dir.mkdir(exist_ok=True)
        
        # Setup logging
        logging.basicConfig(
            filename='reports/security_reporter.log',
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # Initialize database
        self.init_database()
        
        # Setup Jinja2 for report templates
        self.setup_templates()
    
    def load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning(f"Config file {config_path} not found, using defaults")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            "severity_levels": {
                "CRITICAL": {"score": 10, "color": "#FF0000"},
                "HIGH": {"score": 8, "color": "#FF6600"},
                "MEDIUM": {"score": 5, "color": "#FFCC00"},
                "LOW": {"score": 2, "color": "#CCFF00"},
                "INFO": {"score": 1, "color": "#00CCFF"}
            },
            "compliance_frameworks": ["HIPAA", "FDA", "IEC 62304", "ISO 27001"],
            "report_formats": ["html", "pdf", "json", "csv"]
        }
    
    def init_database(self):
        """Initialize SQLite database for storing assessment results"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create assessments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                device_type TEXT,
                ip_address TEXT,
                assessment_date DATETIME,
                overall_score REAL,
                risk_level TEXT,
                compliance_status TEXT,
                assessment_data JSON
            )
        """)
        
        # Create vulnerabilities table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vulnerabilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_id INTEGER,
                vulnerability_type TEXT,
                severity TEXT,
                cve_id TEXT,
                description TEXT,
                impact TEXT,
                remediation TEXT,
                FOREIGN KEY (assessment_id) REFERENCES assessments (id)
            )
        """)
        
        # Create compliance_checks table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS compliance_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_id INTEGER,
                framework TEXT,
                requirement TEXT,
                status TEXT,
                evidence TEXT,
                notes TEXT,
                FOREIGN KEY (assessment_id) REFERENCES assessments (id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def setup_templates(self):
        """Setup Jinja2 templates for report generation"""
        template_dir = Path("templates")
        template_dir.mkdir(exist_ok=True)
        
        # Create HTML report template if it doesn't exist
        html_template_path = template_dir / "security_report.html"
        if not html_template_path.exists():
            self.create_html_template(html_template_path)
        
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(template_dir))
        )
    
    def create_html_template(self, template_path: Path):
        """Create default HTML report template"""
        html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>Medical IoT Security Assessment Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background: #2c3e50; color: white; padding: 20px; border-radius: 5px; }
        .summary { background: #ecf0f1; padding: 15px; margin: 20px 0; border-radius: 5px; }
        .vulnerability { margin: 10px 0; padding: 10px; border-left: 4px solid; }
        .critical { border-color: #e74c3c; background: #fdf2f2; }
        .high { border-color: #f39c12; background: #fef9e7; }
        .medium { border-color: #f1c40f; background: #fffef7; }
        .low { border-color: #27ae60; background: #eafaf1; }
        .info { border-color: #3498db; background: #ebf3fd; }
        .compliance-table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        .compliance-table th, .compliance-table td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        .compliance-table th { background-color: #34495e; color: white; }
        .pass { color: #27ae60; font-weight: bold; }
        .fail { color: #e74c3c; font-weight: bold; }
        .partial { color: #f39c12; font-weight: bold; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Medical IoT Security Assessment Report</h1>
        <p>Device: {{ device_info.device_id }} ({{ device_info.device_type }})</p>
        <p>Assessment Date: {{ assessment_date }}</p>
        <p>Overall Risk Level: <strong>{{ risk_level }}</strong></p>
    </div>
    
    <div class="summary">
        <h2>Executive Summary</h2>
        <p><strong>Overall Security Score:</strong> {{ overall_score }}/10</p>
        <p><strong>Total Vulnerabilities:</strong> {{ vulnerability_stats.total }}</p>
        <p><strong>Critical:</strong> {{ vulnerability_stats.critical }} | 
           <strong>High:</strong> {{ vulnerability_stats.high }} | 
           <strong>Medium:</strong> {{ vulnerability_stats.medium }} | 
           <strong>Low:</strong> {{ vulnerability_stats.low }}</p>
        <p><strong>Compliance Status:</strong> {{ compliance_summary.overall_status }}</p>
    </div>
    
    <h2>Vulnerabilities Found</h2>
    {% for vuln in vulnerabilities %}
    <div class="vulnerability {{ vuln.severity.lower() }}">
        <h3>{{ vuln.title }}</h3>
        <p><strong>Severity:</strong> {{ vuln.severity }}</p>
        <p><strong>Description:</strong> {{ vuln.description }}</p>
        <p><strong>Impact:</strong> {{ vuln.impact }}</p>
        <p><strong>Remediation:</strong> {{ vuln.remediation }}</p>
        {% if vuln.cve_id %}
        <p><strong>CVE ID:</strong> {{ vuln.cve_id }}</p>
        {% endif %}
    </div>
    {% endfor %}
    
    <h2>Compliance Assessment</h2>
    {% for framework, checks in compliance_results.items() %}
    <h3>{{ framework }} Compliance</h3>
    <table class="compliance-table">
        <thead>
            <tr>
                <th>Requirement</th>
                <th>Status</th>
                <th>Evidence</th>
                <th>Notes</th>
            </tr>
        </thead>
        <tbody>
            {% for check in checks %}
            <tr>
                <td>{{ check.requirement }}</td>
                <td class="{{ check.status.lower() }}">{{ check.status }}</td>
                <td>{{ check.evidence or 'N/A' }}</td>
                <td>{{ check.notes or '' }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    {% endfor %}
    
    <div class="footer" style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd;">
        <p><small>Generated by Medical IoT Security Auditor - {{ generation_time }}</small></p>
    </div>
</body>
</html>
        """
        
        with open(template_path, 'w') as f:
            f.write(html_template)
    
    def store_assessment(self, assessment_data: Dict[str, Any]) -> int:
        """Store assessment results in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Insert main assessment record
        cursor.execute("""
            INSERT INTO assessments (
                device_id, device_type, ip_address, assessment_date,
                overall_score, risk_level, compliance_status, assessment_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            assessment_data['device_info']['device_id'],
            assessment_data['device_info']['device_type'],
            assessment_data['device_info']['ip_address'],
            assessment_data['assessment_date'],
            assessment_data['overall_score'],
            assessment_data['risk_level'],
            assessment_data['compliance_summary']['overall_status'],
            json.dumps(assessment_data)
        ))
        
        assessment_id = cursor.lastrowid
        
        # Insert vulnerabilities
        for vuln in assessment_data.get('vulnerabilities', []):
            cursor.execute("""
                INSERT INTO vulnerabilities (
                    assessment_id, vulnerability_type, severity, cve_id,
                    description, impact, remediation
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                assessment_id,
                vuln.get('type', 'Unknown'),
                vuln.get('severity', 'UNKNOWN'),
                vuln.get('cve_id'),
                vuln.get('description', ''),
                vuln.get('impact', ''),
                vuln.get('remediation', '')
            ))
        
        # Insert compliance checks
        for framework, checks in assessment_data.get('compliance_results', {}).items():
            for check in checks:
                cursor.execute("""
                    INSERT INTO compliance_checks (
                        assessment_id, framework, requirement, status, evidence, notes
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    assessment_id,
                    framework,
                    check.get('requirement', ''),
                    check.get('status', 'UNKNOWN'),
                    check.get('evidence', ''),
                    check.get('notes', '')
                ))
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Stored assessment {assessment_id} for device {assessment_data['device_info']['device_id']}")
        return assessment_id
    
    def calculate_risk_score(self, vulnerabilities: List[Dict[str, Any]]) -> float:
        """Calculate overall risk score based on vulnerabilities"""
        if not vulnerabilities:
            return 10.0  # Perfect score if no vulnerabilities
        
        severity_weights = {
            'CRITICAL': 10,
            'HIGH': 7,
            'MEDIUM': 4,
            'LOW': 1,
            'INFO': 0.1
        }
        
        total_weight = sum(severity_weights.get(v.get('severity', 'LOW'), 1) for v in vulnerabilities)
        max_possible = len(vulnerabilities) * 10
        
        # Invert score so higher is better
        score = max(0, 10 - (total_weight / max(max_possible, 1)) * 10)
        return round(score, 2)
    
    def determine_risk_level(self, score: float) -> str:
        """Determine risk level based on score"""
        if score >= 8.0:
            return "LOW"
        elif score >= 6.0:
            return "MEDIUM"
        elif score >= 4.0:
            return "HIGH"
        else:
            return "CRITICAL"
    
    def calculate_vulnerability_stats(self, vulnerabilities: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate vulnerability statistics"""
        stats = {
            'total': len(vulnerabilities),
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'info': 0
        }
        
        for vuln in vulnerabilities:
            severity = vuln.get('severity', 'LOW').lower()
            if severity in stats:
                stats[severity] += 1
        
        return stats
    
    def generate_compliance_summary(self, compliance_results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Generate compliance summary"""
        total_checks = 0
        passed_checks = 0
        
        framework_status = {}
        
        for framework, checks in compliance_results.items():
            framework_total = len(checks)
            framework_passed = sum(1 for check in checks if check.get('status') == 'PASS')
            
            total_checks += framework_total
            passed_checks += framework_passed
            
            if framework_total > 0:
                framework_percentage = (framework_passed / framework_total) * 100
                if framework_percentage >= 90:
                    framework_status[framework] = 'COMPLIANT'
                elif framework_percentage >= 70:
                    framework_status[framework] = 'PARTIAL'
                else:
                    framework_status[framework] = 'NON-COMPLIANT'
            else:
                framework_status[framework] = 'NOT_ASSESSED'
        
        overall_percentage = (passed_checks / max(total_checks, 1)) * 100
        if overall_percentage >= 90:
            overall_status = 'COMPLIANT'
        elif overall_percentage >= 70:
            overall_status = 'PARTIAL_COMPLIANCE'
        else:
            overall_status = 'NON_COMPLIANT'
        
        return {
            'overall_status': overall_status,
            'overall_percentage': round(overall_percentage, 2),
            'total_checks': total_checks,
            'passed_checks': passed_checks,
            'framework_status': framework_status
        }
    
    def create_assessment_report(self, scan_results: Dict[str, Any], 
                               compliance_results: Dict[str, Any] = None,
                               device_info: Dict[str, Any] = None) -> Dict[str, Any]:
        """Create comprehensive assessment report"""
        
        if device_info is None:
            device_info = {
                'device_id': 'UNKNOWN',
                'device_type': 'Unknown Device',
                'ip_address': scan_results.get('target', 'Unknown')
            }
        
        if compliance_results is None:
            compliance_results = {}
        
        # Extract vulnerabilities from scan results
        vulnerabilities = []
        
        # Process vulnerability scanner results
        if 'vulnerabilities' in scan_results:
            vulnerabilities.extend(scan_results['vulnerabilities'])
        
        # Process authentication test results
        if 'auth_vulnerabilities' in scan_results:
            vulnerabilities.extend(scan_results['auth_vulnerabilities'])
        
        # Process encryption analysis results
        if 'encryption_issues' in scan_results:
            vulnerabilities.extend(scan_results['encryption_issues'])
        
        # Calculate metrics
        overall_score = self.calculate_risk_score(vulnerabilities)
        risk_level = self.determine_risk_level(overall_score)
        vulnerability_stats = self.calculate_vulnerability_stats(vulnerabilities)
        compliance_summary = self.generate_compliance_summary(compliance_results)
        
        # Create comprehensive report
        assessment_report = {
            'device_info': device_info,
            'assessment_date': datetime.datetime.now().isoformat(),
            'overall_score': overall_score,
            'risk_level': risk_level,
            'vulnerability_stats': vulnerability_stats,
            'vulnerabilities': vulnerabilities,
            'compliance_results': compliance_results,
            'compliance_summary': compliance_summary,
            'scan_results': scan_results,
            'generation_time': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return assessment_report
    
    def generate_html_report(self, assessment_data: Dict[str, Any], output_path: str = None) -> str:
        """Generate HTML security report"""
        template = self.jinja_env.get_template('security_report.html')
        html_content = template.render(**assessment_data)
        
        if output_path is None:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            device_id = assessment_data['device_info']['device_id']
            output_path = f"reports/security_report_{device_id}_{timestamp}.html"
        
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        self.logger.info(f"Generated HTML report: {output_path}")
        return output_path
    
    def generate_json_report(self, assessment_data: Dict[str, Any], output_path: str = None) -> str:
        """Generate JSON security report"""
        if output_path is None:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            device_id = assessment_data['device_info']['device_id']
            output_path = f"reports/security_report_{device_id}_{timestamp}.json"
        
        with open(output_path, 'w') as f:
            json.dump(assessment_data, f, indent=2)
        
        self.logger.info(f"Generated JSON report: {output_path}")
        return output_path
    
    def generate_csv_summary(self, assessment_data: Dict[str, Any], output_path: str = None) -> str:
        """Generate CSV vulnerability summary"""
        import csv
        
        if output_path is None:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            device_id = assessment_data['device_info']['device_id']
            output_path = f"reports/vulnerability_summary_{device_id}_{timestamp}.csv"
        
        with open(output_path, 'w', newline='') as csvfile:
            fieldnames = ['Vulnerability_Type', 'Severity', 'Description', 'Impact', 'Remediation', 'CVE_ID']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for vuln in assessment_data.get('vulnerabilities', []):
                writer.writerow({
                    'Vulnerability_Type': vuln.get('type', ''),
                    'Severity': vuln.get('severity', ''),
                    'Description': vuln.get('description', ''),
                    'Impact': vuln.get('impact', ''),
                    'Remediation': vuln.get('remediation', ''),
                    'CVE_ID': vuln.get('cve_id', '')
                })
        
        self.logger.info(f"Generated CSV summary: {output_path}")
        return output_path
    
    def generate_full_report(self, scan_results: Dict[str, Any],
                           compliance_results: Dict[str, Any] = None,
                           device_info: Dict[str, Any] = None,
                           formats: List[str] = None) -> Dict[str, str]:
        """Generate complete security assessment report in multiple formats"""
        
        if formats is None:
            formats = ['html', 'json']
        
        # Create assessment report
        assessment_data = self.create_assessment_report(scan_results, compliance_results, device_info)
        
        # Store in database
        assessment_id = self.store_assessment(assessment_data)
        assessment_data['assessment_id'] = assessment_id
        
        generated_files = {}
        
        # Generate reports in requested formats
        if 'html' in formats:
            generated_files['html'] = self.generate_html_report(assessment_data)
        
        if 'json' in formats:
            generated_files['json'] = self.generate_json_report(assessment_data)
        
        if 'csv' in formats:
            generated_files['csv'] = self.generate_csv_summary(assessment_data)
        
        self.logger.info(f"Generated full report for assessment {assessment_id}")
        
        return generated_files

if __name__ == "__main__":
    # Example usage
    reporter = SecurityReporter()
    
    # Sample scan results
    sample_scan_results = {
        'target': '192.168.1.100',
        'vulnerabilities': [
            {
                'type': 'Default Credentials',
                'severity': 'CRITICAL',
                'description': 'Device uses default administrator credentials',
                'impact': 'Full device compromise possible',
                'remediation': 'Change default credentials immediately',
                'cve_id': None
            },
            {
                'type': 'Unencrypted Communication',
                'severity': 'HIGH',
                'description': 'Device communicates over unencrypted HTTP',
                'impact': 'Patient data exposure risk',
                'remediation': 'Enable HTTPS/TLS encryption',
                'cve_id': 'CVE-2021-1234'
            }
        ]
    }
    
    sample_device_info = {
        'device_id': 'PUMP_001',
        'device_type': 'Infusion Pump',
        'ip_address': '192.168.1.100'
    }
    
    sample_compliance = {
        'HIPAA': [
            {
                'requirement': 'Data Encryption at Rest',
                'status': 'FAIL',
                'evidence': 'No encryption detected',
                'notes': 'Critical HIPAA violation'
            },
            {
                'requirement': 'Access Controls',
                'status': 'PARTIAL',
                'evidence': 'Basic authentication present',
                'notes': 'Weak password policy'
            }
        ]
    }
    
    # Generate reports
    report_files = reporter.generate_full_report(
        sample_scan_results,
        sample_compliance,
        sample_device_info,
        formats=['html', 'json', 'csv']
    )
    
    print("Generated reports:")
    for format_type, file_path in report_files.items():
        print(f"  {format_type.upper()}: {file_path}")
