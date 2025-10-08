#!/usr/bin/env python3
"""
DICOM (Digital Imaging and Communications in Medicine) Protocol Handler
Simulates medical imaging device communication
"""
import os
import json
import time
import socket
import threading
from datetime import datetime, timedelta
import random

try:
    import pydicom
    from pydicom.dataset import Dataset
    from pydicom.uid import generate_uid
    DICOM_AVAILABLE = True
except ImportError:
    DICOM_AVAILABLE = False
    print("⚠️  PyDICOM not available - using mock DICOM implementation")

import numpy as np
from PIL import Image

class DICOMHandler:
    def __init__(self):
        self.ae_title = "MEDISIM_PACS"
        self.port = 4242  # Standard DICOM port
        self.studies = {}
        self.series = {}
        self.instances = {}
        
    def create_mock_dicom_dataset(self, modality="CT", patient_id="PAT001", study_description="Chest CT"):
        """Create a mock DICOM dataset"""
        if not DICOM_AVAILABLE:
            return self.create_dicom_mock_object(modality, patient_id, study_description)
        
        # Create DICOM dataset
        ds = Dataset()
        
        # Patient Information
        ds.PatientID = patient_id
        ds.PatientName = "DOE^JOHN^MIDDLE^^"
        ds.PatientBirthDate = "19800101"
        ds.PatientSex = "M"
        ds.PatientAge = "044Y"
        
        # Study Information
        ds.StudyDate = datetime.now().strftime("%Y%m%d")
        ds.StudyTime = datetime.now().strftime("%H%M%S")
        ds.StudyInstanceUID = generate_uid()
        ds.StudyDescription = study_description
        ds.StudyID = f"ST{random.randint(1000, 9999)}"
        ds.AccessionNumber = f"ACC{random.randint(10000, 99999)}"
        
        # Series Information
        ds.SeriesDate = ds.StudyDate
        ds.SeriesTime = ds.StudyTime
        ds.SeriesInstanceUID = generate_uid()
        ds.SeriesDescription = f"{modality} Series"
        ds.SeriesNumber = "1"
        ds.Modality = modality
        
        # Instance Information
        ds.InstanceNumber = "1"
        ds.SOPInstanceUID = generate_uid()
        ds.SOPClassUID = "1.2.840.10008.5.1.4.1.1.2"  # CT Image Storage
        
        # Image Information
        ds.ImageType = ["ORIGINAL", "PRIMARY", "AXIAL"]
        ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
        ds.ImagePositionPatient = [0, 0, 0]
        ds.SliceThickness = "5.0"
        ds.SliceLocation = "0.0"
        
        # Equipment Information
        ds.Manufacturer = "MediSim Corp"
        ds.ManufacturerModelName = f"SimScan {modality}-2024"
        ds.SoftwareVersions = "1.0.0"
        ds.InstitutionName = "Medical IoT Security Lab"
        ds.StationName = f"SIM_{modality}_001"
        
        # Technical Parameters
        ds.KVP = "120"
        ds.XRayTubeCurrent = "200"
        ds.ExposureTime = "1000"
        ds.FilterType = "AL"
        ds.ConvolutionKernel = "STANDARD"
        
        # Image Data (create a simple test pattern)
        rows, cols = 512, 512
        pixel_array = self.generate_medical_image(modality, rows, cols)
        ds.PixelData = pixel_array.tobytes()
        ds.Rows = rows
        ds.Columns = cols
        ds.BitsAllocated = 16
        ds.BitsStored = 12
        ds.HighBit = 11
        ds.PixelRepresentation = 0
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        
        return ds
    
    def create_dicom_mock_object(self, modality, patient_id, study_description):
        """Create a mock DICOM object when PyDICOM is not available"""
        return {
            "PatientID": patient_id,
            "PatientName": "DOE^JOHN^MIDDLE^^",
            "StudyDate": datetime.now().strftime("%Y%m%d"),
            "StudyTime": datetime.now().strftime("%H%M%S"),
            "StudyInstanceUID": f"1.2.3.{random.randint(1000, 9999)}",
            "StudyDescription": study_description,
            "Modality": modality,
            "SeriesInstanceUID": f"1.2.3.{random.randint(1000, 9999)}.1",
            "SOPInstanceUID": f"1.2.3.{random.randint(1000, 9999)}.1.1",
            "Manufacturer": "MediSim Corp",
            "InstitutionName": "Medical IoT Security Lab",
            "Rows": 512,
            "Columns": 512
        }
    
    def generate_medical_image(self, modality, rows, cols):
        """Generate realistic medical image patterns"""
        # Create base image
        image = np.zeros((rows, cols), dtype=np.uint16)
        
        if modality == "CT":
            # CT scan pattern - circular structures with varying densities
            center_x, center_y = cols // 2, rows // 2
            
            # Body outline
            y, x = np.ogrid[:rows, :cols]
            body_mask = (x - center_x) ** 2 + (y - center_y) ** 2 < (min(rows, cols) // 3) ** 2
            image[body_mask] = 1000  # Soft tissue density
            
            # Organs (darker/lighter regions)
            organ_mask = (x - center_x) ** 2 + (y - center_y) ** 2 < (min(rows, cols) // 6) ** 2
            image[organ_mask] = 800
            
            # Bones (high density)
            bone_mask = (x - center_x) ** 2 + (y - center_y) ** 2 < (min(rows, cols) // 12) ** 2
            image[bone_mask] = 2000
            
        elif modality == "MR":
            # MRI pattern - different tissue contrasts
            center_x, center_y = cols // 2, rows // 2
            y, x = np.ogrid[:rows, :cols]
            
            # Brain-like structure
            brain_mask = (x - center_x) ** 2 + (y - center_y) ** 2 < (min(rows, cols) // 3) ** 2
            image[brain_mask] = 800
            
            # Gray matter
            gray_mask = (x - center_x) ** 2 + (y - center_y) ** 2 < (min(rows, cols) // 4) ** 2
            image[gray_mask] = 1200
            
            # White matter
            white_mask = (x - center_x) ** 2 + (y - center_y) ** 2 < (min(rows, cols) // 6) ** 2
            image[white_mask] = 1500
            
        elif modality == "XR":
            # X-ray pattern - bones and soft tissue
            # Chest X-ray simulation
            image[:, :] = 500  # Lung tissue
            
            # Ribs
            for i in range(6):
                y_pos = rows // 4 + i * rows // 8
                image[y_pos:y_pos+5, cols//6:cols*5//6] = 2000
            
            # Spine
            image[rows//4:rows*3//4, center_x-10:center_x+10] = 2500
        
        # Add noise for realism
        noise = np.random.normal(0, 50, (rows, cols))
        image = np.clip(image + noise, 0, 4095).astype(np.uint16)
        
        return image
    
    def create_study(self, patient_id, modality, study_description):
        """Create a new DICOM study"""
        study_uid = f"1.2.3.{random.randint(1000, 9999)}"
        study_data = {
            "StudyInstanceUID": study_uid,
            "PatientID": patient_id,
            "StudyDate": datetime.now().strftime("%Y%m%d"),
            "StudyTime": datetime.now().strftime("%H%M%S"),
            "StudyDescription": study_description,
            "Modality": modality,
            "AccessionNumber": f"ACC{random.randint(10000, 99999)}",
            "Series": [],
            "Created": datetime.now().isoformat()
        }
        
        self.studies[study_uid] = study_data
        
        # Create initial series
        series_uid = self.create_series(study_uid, modality)
        
        return study_uid, series_uid
    
    def create_series(self, study_uid, modality, series_description=None):
        """Create a new DICOM series within a study"""
        if study_uid not in self.studies:
            return None
        
        series_uid = f"{study_uid}.{len(self.studies[study_uid]['Series']) + 1}"
        series_data = {
            "SeriesInstanceUID": series_uid,
            "StudyInstanceUID": study_uid,
            "SeriesNumber": str(len(self.studies[study_uid]['Series']) + 1),
            "SeriesDate": datetime.now().strftime("%Y%m%d"),
            "SeriesTime": datetime.now().strftime("%H%M%S"),
            "SeriesDescription": series_description or f"{modality} Series",
            "Modality": modality,
            "Instances": [],
            "Created": datetime.now().isoformat()
        }
        
        self.series[series_uid] = series_data
        self.studies[study_uid]['Series'].append(series_uid)
        
        return series_uid
    
    def create_instance(self, series_uid):
        """Create a new DICOM instance within a series"""
        if series_uid not in self.series:
            return None
        
        series_data = self.series[series_uid]
        study_uid = series_data['StudyInstanceUID']
        
        instance_uid = f"{series_uid}.{len(series_data['Instances']) + 1}"
        
        # Create DICOM dataset
        patient_id = self.studies[study_uid]['PatientID']
        modality = series_data['Modality']
        study_description = self.studies[study_uid]['StudyDescription']
        
        dicom_dataset = self.create_mock_dicom_dataset(modality, patient_id, study_description)
        
        instance_data = {
            "SOPInstanceUID": instance_uid,
            "SeriesInstanceUID": series_uid,
            "InstanceNumber": str(len(series_data['Instances']) + 1),
            "Dataset": dicom_dataset,
            "Created": datetime.now().isoformat()
        }
        
        self.instances[instance_uid] = instance_data
        self.series[series_uid]['Instances'].append(instance_uid)
        
        return instance_uid
    
    def query_studies(self, patient_id=None, study_date=None):
        """Query DICOM studies (C-FIND equivalent)"""
        results = []
        for study_uid, study_data in self.studies.items():
            if patient_id and study_data['PatientID'] != patient_id:
                continue
            if study_date and study_data['StudyDate'] != study_date:
                continue
            results.append(study_data)
        return results
    
    def retrieve_study(self, study_uid):
        """Retrieve DICOM study (C-GET/C-MOVE equivalent)"""
        if study_uid in self.studies:
            return self.studies[study_uid]
        return None
    
    def store_dicom(self, dicom_dataset):
        """Store DICOM dataset (C-STORE equivalent)"""
        try:
            if DICOM_AVAILABLE and hasattr(dicom_dataset, 'StudyInstanceUID'):
                study_uid = dicom_dataset.StudyInstanceUID
                series_uid = dicom_dataset.SeriesInstanceUID
                instance_uid = dicom_dataset.SOPInstanceUID
            else:
                # Mock object
                study_uid = dicom_dataset.get('StudyInstanceUID')
                series_uid = dicom_dataset.get('SeriesInstanceUID')
                instance_uid = dicom_dataset.get('SOPInstanceUID')
            
            # Store in our local registry
            if study_uid not in self.studies:
                self.studies[study_uid] = {
                    "StudyInstanceUID": study_uid,
                    "PatientID": dicom_dataset.get('PatientID', 'Unknown'),
                    "StudyDate": dicom_dataset.get('StudyDate', datetime.now().strftime("%Y%m%d")),
                    "StudyDescription": dicom_dataset.get('StudyDescription', 'Imported Study'),
                    "Series": []
                }
            
            if series_uid not in self.series:
                self.series[series_uid] = {
                    "SeriesInstanceUID": series_uid,
                    "StudyInstanceUID": study_uid,
                    "Modality": dicom_dataset.get('Modality', 'OT'),
                    "Instances": []
                }
                self.studies[study_uid]['Series'].append(series_uid)
            
            self.instances[instance_uid] = {
                "SOPInstanceUID": instance_uid,
                "SeriesInstanceUID": series_uid,
                "Dataset": dicom_dataset,
                "Stored": datetime.now().isoformat()
            }
            
            self.series[series_uid]['Instances'].append(instance_uid)
            
            return True
            
        except Exception as e:
            print(f"❌ Error storing DICOM: {e}")
            return False
    
    def export_to_file(self, instance_uid, filename):
        """Export DICOM instance to file"""
        if instance_uid not in self.instances:
            return False
        
        try:
            dataset = self.instances[instance_uid]['Dataset']
            
            if DICOM_AVAILABLE and hasattr(dataset, 'save_as'):
                dataset.save_as(filename)
            else:
                # Save as JSON for mock objects
                with open(filename.replace('.dcm', '.json'), 'w') as f:
                    json.dump(dataset, f, indent=2, default=str)
            
            return True
            
        except Exception as e:
            print(f"❌ Error exporting DICOM: {e}")
            return False

class DICOMServer:
    def __init__(self, ae_title="MEDISIM_PACS", port=4242):
        self.ae_title = ae_title
        self.port = port
        self.running = False
        self.dicom_handler = DICOMHandler()
        
    def start_server(self):
        """Start DICOM server"""
        self.running = True
        print(f"🏥 DICOM Server starting: {self.ae_title} on port {self.port}")
        
        # In a real implementation, this would use pynetdicom
        # For simulation, we'll create a simple socket server
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind(('0.0.0.0', self.port))
            server_socket.listen(5)
            
            print(f"📡 DICOM Server listening on port {self.port}")
            
            while self.running:
                try:
                    client_socket, address = server_socket.accept()
                    print(f"📨 DICOM client connected from {address}")
                    
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except Exception as e:
                    if self.running:
                        print(f"❌ DICOM Server error: {e}")
                        
        except Exception as e:
            print(f"❌ Failed to start DICOM server: {e}")
            
        finally:
            server_socket.close()
    
    def handle_client(self, client_socket, address):
        """Handle DICOM client connection"""
        try:
            while self.running:
                # Simulate DICOM communication
                data = client_socket.recv(1024)
                if not data:
                    break
                
                # Mock DICOM response
                response = b"DICOM OK\n"
                client_socket.send(response)
                
        except Exception as e:
            print(f"❌ DICOM client error: {e}")
        finally:
            client_socket.close()
            print(f"📡 DICOM client {address} disconnected")

# Global DICOM server instance
dicom_server = None

def start_dicom_server():
    """Start the global DICOM server"""
    global dicom_server
    if dicom_server is None:
        dicom_server = DICOMServer()
        server_thread = threading.Thread(target=dicom_server.start_server)
        server_thread.daemon = True
        server_thread.start()
        time.sleep(1)
    return dicom_server
