#!/bin/bash
# Stop all Medical IoT Security Dashboard services

echo "🛑 Stopping Medical IoT Security Dashboard Services"
echo "================================================="

# Stop Docker services if running
if command -v docker &> /dev/null && [ -f "docker-compose.yml" ]; then
    echo "🐳 Stopping Docker services..."
    docker-compose down
    echo "✅ Docker services stopped"
fi

# Kill any running Flask processes
echo "🔍 Stopping Flask development servers..."
pkill -f "python.*app.py" && echo "✅ Flask servers stopped" || echo "ℹ️ No Flask servers running"

# Stop honeypot services
echo "🍯 Stopping honeypot services..."
pkill -f "medical_honeypot.py" && echo "✅ Honeypot services stopped" || echo "ℹ️ No honeypot services running"

# Stop traffic analysis
echo "📊 Stopping traffic analysis..."
pkill -f "traffic_analyzer.py" && echo "✅ Traffic analysis stopped" || echo "ℹ️ No traffic analysis running"

echo ""
echo "🎯 All Medical IoT Security Dashboard services have been stopped"
echo "💡 To restart, use:"
echo "   Development: ./start_development.sh"
echo "   Production:  ./start_production.sh"
