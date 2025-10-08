#!/usr/bin/env python3
"""
HL7 (Health Level Seven) Protocol Implementation
Used for medical device communication
"""
import hl7
import socket
import threading
import time
import random
from datetime import datetime

class HL7Handler:
    def __init__(self):
        self.field_separator = "|"
        self.component_separator = "^"
        self.repetition_separator = "~"
        self.escape_character = "\\"
        self.subcomponent_separator = "&"
    
    def create_msh_segment(self, sending_app="MONITOR", receiving_app="HIS", message_type="ORU^R01"):
        """Create MSH (Message Header) segment"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        message_id = f"MSG{random.randint(10000, 99999)}"
        return f"MSH|^~\\&|{sending_app}|HOSPITAL|{receiving_app}|SYSTEM|{timestamp}||{message_type}|{message_id}|P|2.5"
    
    def create_pid_segment(self, patient_id="PAT001", patient_name="DOE^JOHN", dob="19800101"):
        """Create PID (Patient Identification) segment"""
        return f"PID|1||{patient_id}|||{patient_name}||{dob}|M|||123 MAIN ST^^CITY^ST^12345"
    
    def create_obx_segment(self, sequence, observation_id, value, units="", value_type="NM"):
        """Create OBX (Observation/Result) segment"""
        return f"OBX|{sequence}|{value_type}|{observation_id}^{observation_id}||{value}|{units}||||F"
    
    def create_vitals_message(self, device_id, patient_id, vitals):
        """Create complete HL7 message for vital signs"""
        segments = []
        
        # MSH segment
        segments.append(self.create_msh_segment("MONITOR", "HIS"))
        
        # PID segment
        segments.append(self.create_pid_segment(patient_id))
        
        # OBX segments for each vital sign
        seq = 1
        
        if 'heart_rate' in vitals:
            segments.append(self.create_obx_segment(seq, "HR", str(vitals['heart_rate']), "BPM"))
            seq += 1
        
        if 'blood_pressure' in vitals:
            segments.append(self.create_obx_segment(seq, "BP", str(vitals['blood_pressure']), "mmHg"))
            seq += 1
            
        if 'oxygen_saturation' in vitals:
            segments.append(self.create_obx_segment(seq, "SpO2", str(vitals['oxygen_saturation']), "%"))
            seq += 1
            
        if 'temperature' in vitals:
            segments.append(self.create_obx_segment(seq, "TEMP", str(vitals['temperature']), "F"))
            seq += 1
            
        if 'respiratory_rate' in vitals:
            segments.append(self.create_obx_segment(seq, "RR", str(vitals['respiratory_rate']), "/min"))
            seq += 1
        
        return "\r".join(segments)
    
    def parse_hl7_message(self, message_text):
        """Parse HL7 message using hl7 library"""
        try:
            return hl7.parse(message_text)
        except Exception as e:
            print(f"❌ Error parsing HL7 message: {e}")
            return None

class HL7Server:
    def __init__(self, host="localhost", port=2575):
        self.host = host
        self.port = port
        self.running = False
        self.clients = []
        
    def start_server(self):
        """Start HL7 MLLP server"""
        self.running = True
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind((self.host, self.port))
            server_socket.listen(5)
            print(f"🏥 HL7 Server started on {self.host}:{self.port}")
            
            while self.running:
                try:
                    client_socket, address = server_socket.accept()
                    print(f"📡 HL7 client connected from {address}")
                    
                    client_thread = threading.Thread(
                        target=self.handle_client, 
                        args=(client_socket, address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except Exception as e:
                    if self.running:
                        print(f"❌ HL7 Server error: {e}")
                    
        except Exception as e:
            print(f"❌ Failed to start HL7 server: {e}")
        finally:
            server_socket.close()
    
    def handle_client(self, client_socket, address):
        """Handle HL7 client connection"""
        try:
            while self.running:
                # Receive HL7 message (MLLP protocol)
                data = client_socket.recv(4096)
                if not data:
                    break
                
                message = data.decode('utf-8').strip()
                print(f"📨 Received HL7 message from {address}: {message[:100]}...")
                
                # Send ACK response
                ack_message = "MSH|^~\\&|SYSTEM|HOSPITAL|SENDER|CLINIC|20240101000000||ACK|12345|P|2.5\rMSA|AA|12345|Message accepted"
                mllp_ack = f"\x0b{ack_message}\x1c\r"
                client_socket.send(mllp_ack.encode('utf-8'))
                
        except Exception as e:
            print(f"❌ HL7 client handler error: {e}")
        finally:
            client_socket.close()
            print(f"📡 HL7 client {address} disconnected")

# Global HL7 server instance
hl7_server = None

def start_hl7_server():
    """Start the global HL7 server"""
    global hl7_server
    if hl7_server is None:
        hl7_server = HL7Server()
        server_thread = threading.Thread(target=hl7_server.start_server)
        server_thread.daemon = True
        server_thread.start()
        time.sleep(1)  # Give server time to start
        
    return hl7_server
