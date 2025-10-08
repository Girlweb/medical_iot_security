#!/bin/bash
echo "🏥 Starting Medical Imaging Device..."
echo "📊 Imaging device will be available at: http://localhost:8082"
echo "📡 DICOM server will start on port 4242"
echo "⚠️  This simulator contains intentional vulnerabilities for security testing"
echo ""

cd "$(dirname "$0")"
python3 imaging_simulator.py
