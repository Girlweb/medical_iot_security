#!/bin/bash
# Start Medical IoT Security Dashboard in production mode with Docker

echo "🚀 Starting Medical IoT Security Dashboard (Production Mode)"
echo "==========================================================="

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is available
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not available. Please install Docker Compose."
    exit 1
fi

# Create Docker Compose file
cat > docker-compose.yml << 'DOCKER_EOF'
version: '3.8'

services:
  medical-iot-dashboard:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
    volumes:
      - ./database:/app/database
      - ./logs:/app/logs
      - ./reports:/app/reports
    depends_on:
      - redis
      - mqtt-broker
    networks:
      - medical-iot-network

  mqtt-broker:
    image: eclipse-mosquitto:2.0
    ports:
      - "1883:1883"
      - "8883:8883"
    volumes:
      - ./config/mosquitto.conf:/mosquitto/config/mosquitto.conf
    networks:
      - medical-iot-network

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    networks:
      - medical-iot-network

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./config/nginx.conf:/etc/nginx/nginx.conf
      - ./certificates:/etc/nginx/ssl
    depends_on:
      - medical-iot-dashboard
    networks:
      - medical-iot-network

networks:
  medical-iot-network:
    driver: bridge
DOCKER_EOF

# Create Dockerfile
cat > Dockerfile << 'DOCKER_EOF'
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p database logs reports

# Initialize databases
RUN python3 tools/init_database.py

EXPOSE 5000

CMD ["python3", "app.py"]
DOCKER_EOF

# Start services with Docker Compose
echo "🐳 Starting services with Docker Compose..."
docker-compose up -d

# Wait a moment for services to start
sleep 5

echo ""
echo "✅ Medical IoT Security Dashboard is now running!"
echo "================================================="
echo "📊 Main Dashboard: http://localhost"
echo "🔒 HTTPS Dashboard: https://localhost (if SSL configured)"
echo "🍯 Honeypot Services:"
echo "   - Infusion Pump: http://localhost:8080"
echo "   - Patient Monitor: http://localhost:8081"
echo "   - Imaging Device: http://localhost:8082"
echo "📡 MQTT Broker: mqtt://localhost:1883"
echo "💾 Redis Cache: redis://localhost:6379"
echo ""
echo "👤 Default login credentials:"
echo "   Username: admin"
echo "   Password: admin123"
echo ""
echo "🔧 Management commands:"
echo "   View logs: docker-compose logs -f"
echo "   Stop services: docker-compose down"
echo "   Restart: docker-compose restart"
