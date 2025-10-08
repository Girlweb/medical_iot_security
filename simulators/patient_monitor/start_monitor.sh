#!/bin/bash
echo "🏥 Starting Patient Monitor Simulator..."
echo "📊 Patient Monitor will be available at: http://localhost:8081"
echo "⚠️  This simulator contains intentional vulnerabilities for security testing"
echo ""

cd "$(dirname "$0")"
python3 monitor_simulator.py
