#!/usr/bin/env python3
"""
Medical IoT Device Controller
Manages all medical device simulators
"""
import subprocess
import time
import threading
import requests
import json
from datetime import datetime
import signal
import sys

class DeviceController:
    def __init__(self):
        self.devices = {
            "infusion_pump": {
                "name": "Infusion Pump",
                "script": "simulators/infusion_pump/pump_simulator.py",
                "port": 8080,
                "process": None,
                "status": "stopped"
            },
            "patient_monitor": {
                "name": "Patient Monitor", 
                "script": "simulators/patient_monitor/monitor_simulator.py",
                "port": 8081,
                "process": None,
                "status": "stopped"
            },
            "imaging_device": {
                "name": "Medical Imaging (CT)",
                "script": "simulators/medical_imaging/imaging_simulator.py", 
                "port": 8082,
                "process": None,
                "status": "stopped"
            }
        }
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print("\n🛑 Shutting down all devices...")
        self.stop_all_devices()
        sys.exit(0)
    
    def start_device(self, device_id):
        """Start a specific device"""
        if device_id not in self.devices:
            print(f"❌ Device {device_id} not found")
            return False
        
        device = self.devices[device_id]
        
        if device["process"] is not None and device["process"].poll() is None:
            print(f"⚠️  {device['name']} is already running")
            return False
        
        try:
            print(f"🚀 Starting {device['name']}...")
            device["process"] = subprocess.Popen(
                ["python3", device["script"]],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=None
            )
            
            # Give device time to start
            time.sleep(3)
            
            # Check if device is responding
            if self.check_device_health(device_id):
                device["status"] = "running"
                print(f"✅ {device['name']} started successfully on port {device['port']}")
                return True
            else:
                print(f"❌ {device['name']} failed to start properly")
                device["status"] = "failed"
                return False
                
        except Exception as e:
            print(f"❌ Error starting {device['name']}: {e}")
            device["status"] = "failed"
            return False
    
    def stop_device(self, device_id):
        """Stop a specific device"""
        if device_id not in self.devices:
            print(f"❌ Device {device_id} not found")
            return False
        
        device = self.devices[device_id]
        
        if device["process"] is None or device["process"].poll() is not None:
            print(f"⚠️  {device['name']} is not running")
            device["status"] = "stopped"
            return False
        
        try:
            print(f"🛑 Stopping {device['name']}...")
            device["process"].terminate()
            
            # Wait for graceful shutdown
            try:
                device["process"].wait(timeout=10)
            except subprocess.TimeoutExpired:
                print(f"⚠️  Force killing {device['name']}...")
                device["process"].kill()
                device["process"].wait()
            
            device["process"] = None
            device["status"] = "stopped"
            print(f"✅ {device['name']} stopped")
            return True
            
        except Exception as e:
            print(f"❌ Error stopping {device['name']}: {e}")
            return False
    
    def check_device_health(self, device_id):
        """Check if device is responding"""
        if device_id not in self.devices:
            return False
        
        device = self.devices[device_id]
        
        try:
            response = requests.get(
                f"http://localhost:{device['port']}/api/status",
                timeout=5
            )
            return response.status_code == 200
        except:
            return False
    
    def get_device_status(self, device_id):
        """Get detailed device status"""
        if device_id not in self.devices:
            return None
        
        device = self.devices[device_id]
        
        # Check process status
        if device["process"] is not None and device["process"].poll() is None:
            process_status = "running"
        else:
            process_status = "stopped"
        
        # Check API health
        api_healthy = self.check_device_health(device_id)
        
        status = {
            "device_id": device_id,
            "name": device["name"],
            "port": device["port"],
            "process_status": process_status,
            "api_healthy": api_healthy,
            "last_check": datetime.now().isoformat()
        }
        
        # Get device-specific data if available
        if api_healthy:
            try:
                response = requests.get(
                    f"http://localhost:{device['port']}/api/status",
                    timeout=3
                )
                status["device_data"] = response.json()
            except:
                pass
        
        return status
    
    def start_all_devices(self):
        """Start all devices"""
        print("🚀 Starting all medical devices...")
        
        for device_id in self.devices:
            self.start_device(device_id)
            time.sleep(2)  # Stagger startup
        
        print("\n📊 Device Status Summary:")
        for device_id in self.devices:
            status = self.get_device_status(device_id)
            if status:
                health_icon = "✅" if status["api_healthy"] else "❌"
                print(f"  {health_icon} {status['name']}: http://localhost:{status['port']}")
        
        print("\n🌐 Access URLs:")
        print("  💉 Infusion Pump: http://localhost:8080")  
        print("  📊 Patient Monitor: http://localhost:8081")
        print("  🏥 Medical Imaging: http://localhost:8082")
        print("  📡 DICOM Server: Port 4242")
    
    def stop_all_devices(self):
        """Stop all devices"""
        print("🛑 Stopping all devices...")
        
        for device_id in self.devices:
            self.stop_device(device_id)
    
    def restart_device(self, device_id):
        """Restart a specific device"""
        print(f"🔄 Restarting {self.devices[device_id]['name']}...")
        self.stop_device(device_id)
        time.sleep(2)
        self.start_device(device_id)
    
    def monitor_devices(self):
        """Monitor device health continuously"""
        print("\n👁️  Device monitoring started (Ctrl+C to stop)...")
        
        try:
            while True:
                print(f"\n📊 Device Health Check - {datetime.now().strftime('%H:%M:%S')}")
                print("-" * 60)
                
                for device_id in self.devices:
                    status = self.get_device_status(device_id)
                    if status:
                        health_icon = "🟢" if status["api_healthy"] else "🔴"
                        process_icon = "▶️" if status["process_status"] == "running" else "⏹️"
                        
                        print(f"  {health_icon} {process_icon} {status['name']:<20} Port: {status['port']}")
                        
                        # Show device-specific info if available
                        if "device_data" in status:
                            device_data = status["device_data"]
                            if "status" in device_data:
                                print(f"    Status: {device_data['status']}")
                            if "alarms" in device_data and device_data["alarms"]:
                                print(f"    🚨 Alarms: {len(device_data['alarms'])}")
                
                time.sleep(30)  # Check every 30 seconds
                
        except KeyboardInterrupt:
            print("\n👁️  Monitoring stopped")
    
    def interactive_menu(self):
        """Interactive device management menu"""
        while True:
            print("\n" + "="*60)
            print("🏥 MEDICAL IOT DEVICE CONTROLLER")
            print("="*60)
            print("1. Start All Devices")
            print("2. Stop All Devices") 
            print("3. Device Status")
            print("4. Start Individual Device")
            print("5. Stop Individual Device")
            print("6. Restart Individual Device")
            print("7. Monitor Devices")
            print("8. Exit")
            print("-"*60)
            
            try:
                choice = input("Select option (1-8): ").strip()
                
                if choice == "1":
                    self.start_all_devices()
                
                elif choice == "2":
                    self.stop_all_devices()
                
                elif choice == "3":
                    print("\n📊 Device Status:")
                    print("-"*40)
                    for device_id in self.devices:
                        status = self.get_device_status(device_id)
                        if status:
                            health = "Healthy" if status["api_healthy"] else "Unhealthy"
                            process = status["process_status"].title()
                            print(f"  {status['name']:<20} Process: {process:<8} API: {health}")
                
                elif choice == "4":
                    print("\nAvailable devices:")
                    for i, (device_id, device) in enumerate(self.devices.items(), 1):
                        print(f"  {i}. {device['name']}")
                    
                    try:
                        device_num = int(input("Select device number: ")) - 1
                        device_id = list(self.devices.keys())[device_num]
                        self.start_device(device_id)
                    except (ValueError, IndexError):
                        print("❌ Invalid selection")
                
                elif choice == "5":
                    print("\nRunning devices:")
                    running_devices = []
                    for device_id, device in self.devices.items():
                        if device["status"] == "running":
                            running_devices.append((device_id, device))
                            print(f"  {len(running_devices)}. {device['name']}")
                    
                    if not running_devices:
                        print("  No devices running")
                    else:
                        try:
                            device_num = int(input("Select device number: ")) - 1
                            device_id = running_devices[device_num][0]
                            self.stop_device(device_id)
                        except (ValueError, IndexError):
                            print("❌ Invalid selection")
                
                elif choice == "6":
                    print("\nAvailable devices:")
                    for i, (device_id, device) in enumerate(self.devices.items(), 1):
                        print(f"  {i}. {device['name']}")
                    
                    try:
                        device_num = int(input("Select device number: ")) - 1
                        device_id = list(self.devices.keys())[device_num]
                        self.restart_device(device_id)
                    except (ValueError, IndexError):
                        print("❌ Invalid selection")
                
                elif choice == "7":
                    self.monitor_devices()
                
                elif choice == "8":
                    self.stop_all_devices()
                    print("👋 Goodbye!")
                    break
                
                else:
                    print("❌ Invalid option")
                    
            except KeyboardInterrupt:
                print("\n\n🛑 Shutting down...")
                self.stop_all_devices()
                break
            except EOFError:
                break

if __name__ == "__main__":
    controller = DeviceController()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "start":
            controller.start_all_devices()
            print("\n👁️  All devices started. Press Ctrl+C to stop all devices.")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                controller.stop_all_devices()
        
        elif command == "stop":
            controller.stop_all_devices()
        
        elif command == "status":
            print("📊 Device Status:")
            for device_id in controller.devices:
                status = controller.get_device_status(device_id)
                if status:
                    print(f"  {status['name']}: {status['process_status']} (Port {status['port']})")
        
        elif command == "monitor":
            controller.start_all_devices()
            controller.monitor_devices()
        
        else:
            print("Usage: python3 device_controller.py [start|stop|status|monitor]")
    else:
        controller.interactive_menu()
