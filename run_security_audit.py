#!/usr/bin/env python3
"""
Medical IoT Security Auditor - Main Launcher
Complete security auditing system for medical IoT devices
"""

import subprocess
import threading
import time
import sys
import os
import signal

class SecurityAuditorLauncher:
    def __init__(self):
        self.processes = []
        
    def start_honeypot(self):
        """Start honeypot services"""
        print("🍯 Starting medical device honeypot services...")
        try:
            process = subprocess.Popen([sys.executable, 'honeypot_system.py'])
            self.processes.append(process)
            return True
        except Exception as e:
            print(f"❌ Failed to start honeypot: {e}")
            return False

    def start_traffic_analysis(self):
        """Start traffic analysis"""
        print("📊 Starting advanced traffic analysis...")
        try:
            process = subprocess.Popen([sys.executable, 'traffic_analyzer_advanced.py'])
            self.processes.append(process)
            return True
        except Exception as e:
            print(f"❌ Failed to start traffic analysis: {e}")
            return False

    def start_dashboard(self):
        """Start web dashboard"""
        print("🌐 Starting security dashboard...")
        try:
            subprocess.run([sys.executable, 'app.py'])
            return True
        except Exception as e:
            print(f"❌ Failed to start dashboard: {e}")
            return False

    def run_security_scan(self, target_ip='127.0.0.1'):
        """Run comprehensive security scan"""
        print(f"🔒 Running comprehensive security assessment...")
        
        try:
            # Run complete security framework
            result = subprocess.run([sys.executable, 'test_security_framework.py', target_ip])
            return result.returncode == 0
        except Exception as e:
            print(f"❌ Security scan failed: {e}")
            return False

    def cleanup_processes(self):
        """Clean up background processes"""
        print("🧹 Cleaning up background processes...")
        for process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                try:
                    process.kill()
                except:
                    pass

    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print("\n⏹️ Shutdown signal received...")
        self.cleanup_processes()
        sys.exit(0)

def main():
    launcher = SecurityAuditorLauncher()
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, launcher.signal_handler)
    signal.signal(signal.SIGTERM, launcher.signal_handler)
    
    print("🏥 Medical IoT Security Auditor")
    print("=" * 50)
    print("Advanced security assessment toolkit for medical devices")
    print("Focuses on patient safety and regulatory compliance")
    print()
    print("1. 🚀 Start Complete Security Suite")
    print("2. 🔍 Run Security Assessment Only") 
    print("3. 🌐 Start Dashboard Only")
    print("4. 🍯 Start Honeypot Services Only")
    print("5. 📊 Start Traffic Analysis Only")
    print("6. 📋 Run HIPAA Compliance Check")
    print("7. ❌ Exit")
    print()
    
    try:
        choice = input("Select option (1-7): ")
        
        if choice == '1':
            print("\n🚀 Starting Complete Security Suite...")
            print("=" * 40)
            
            # Get target for scanning
            target = input("Enter target IP for assessment (default: 127.0.0.1): ") or '127.0.0.1'
            
            # Start background services
            print("Starting background services...")
            honeypot_success = launcher.start_honeypot()
            traffic_success = launcher.start_traffic_analysis()
            
            if honeypot_success:
                print("✅ Honeypot services started")
            if traffic_success:
                print("✅ Traffic analysis started")
            
            # Give services time to initialize
            time.sleep(3)
            
            # Run initial security assessment
            print(f"\n🔒 Running security assessment on {target}...")
            scan_thread = threading.Thread(target=launcher.run_security_scan, args=(target,))
            scan_thread.daemon = True
            scan_thread.start()
            
            # Start dashboard (blocking)
            print("\n🌐 Starting dashboard...")
            print(f"📊 Dashboard will be available at: http://localhost:5000")
            print(f"👤 Default credentials: admin / admin123")
            print("⏹️ Press Ctrl+C to stop all services")
            
            launcher.start_dashboard()
            
        elif choice == '2':
            target = input("Enter target IP for assessment (default: 127.0.0.1): ") or '127.0.0.1'
            success = launcher.run_security_scan(target)
            if success:
                print("✅ Security assessment completed successfully")
            else:
                print("❌ Security assessment encountered issues")
                
        elif choice == '3':
            print("\n🌐 Starting Dashboard...")
            print("📊 Dashboard will be available at: http://localhost:5000")
            print("👤 Default credentials: admin / admin123")
            launcher.start_dashboard()
            
        elif choice == '4':
            print("\n🍯 Starting Honeypot Services...")
            if launcher.start_honeypot():
                print("✅ Honeypot services started successfully")
                print("🔍 Monitoring ports: 8080, 8081, 8082")
                print("⏹️ Press Ctrl+C to stop")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    pass
            else:
                print("❌ Failed to start honeypot services")
                
        elif choice == '5':
            print("\n📊 Starting Traffic Analysis...")
            if launcher.start_traffic_analysis():
                print("✅ Traffic analysis started successfully")
                print("🔍 Monitoring network traffic and detecting anomalies")
                print("⏹️ Press Ctrl+C to stop")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    pass
            else:
                print("❌ Failed to start traffic analysis")
                
        elif choice == '6':
            target = input("Enter target IP for HIPAA compliance check (default: 127.0.0.1): ") or '127.0.0.1'
            print(f"\n📋 Running HIPAA compliance assessment on {target}...")
            try:
                subprocess.run([sys.executable, 'compliance/hipaa_checker.py', target])
            except Exception as e:
                print(f"❌ Compliance check failed: {e}")
                
        elif choice == '7':
            print("👋 Thank you for using Medical IoT Security Auditor!")
            sys.exit(0)
            
        else:
            print("❌ Invalid choice. Please select 1-7.")
            main()
            
    except KeyboardInterrupt:
        print("\n⏹️ Operation cancelled by user")
    except Exception as e:
        print(f"❌ An error occurred: {e}")
    finally:
        launcher.cleanup_processes()

if __name__ == "__main__":
    main()
