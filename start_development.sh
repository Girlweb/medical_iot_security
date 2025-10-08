#!/bin/bash
# Start Medical IoT Security Dashboard in development mode

echo "🚀 Starting Medical IoT Security Dashboard (Development Mode)"
echo "============================================================"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup_project.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env file exists, if not copy from example
if [ ! -f ".env" ]; then
    echo "📋 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please review and customize the .env file before production use."
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Set development environment
export FLASK_ENV=development
export FLASK_DEBUG=1

# Initialize databases if they don't exist
if [ ! -f "database/dashboard.db" ]; then
    echo "🗄️ Initializing databases..."
    python3 tools/init_database.py
fi

# Start Flask application
echo "🌐 Starting Flask development server..."
echo "📊 Dashboard will be available at: http://localhost:${PORT:-5000}"
echo "👤 Default login: admin / admin123"
echo "⏹️ Press Ctrl+C to stop the server"
echo ""

python3 app.py
