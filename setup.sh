# setup.sh - Setup script for the project
#!/bin/bash

echo "🚀 Setting up SMS Verification Chatbot..."

# Check if Python 3.8+ is installed
python_version=$(python3 --version 2>/dev/null | cut -d' ' -f2 | cut -d'.' -f1-2)
if [[ -z "$python_version" ]] || [[ $(echo "$python_version < 3.8" | bc -l) -eq 1 ]]; then
    echo "❌ Python 3.8+ is required. Please install Python 3.8 or higher."
    exit 1
fi

# Check if Ollama is running
echo "🔍 Checking if Ollama is running..."
if ! curl -s http://localhost:11434/api/version > /dev/null; then
    echo "❌ Ollama is not running. Please start Ollama first:"
    echo "   ollama serve"
    exit 1
fi

# Check if llama2:7b model is available
echo "🔍 Checking if llama2:7b model is available..."
if ! curl -s -X POST http://localhost:11434/api/show -d '{"name":"llama2:7b"}' | grep -q "llama2:7b"; then
    echo "📥 llama2:7b model not found. Downloading..."
    ollama pull llama2:7b
fi

# Create virtual environment
echo "🐍 Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✏️  Please edit .env file with your Twilio credentials!"
fi

# Initialize database
echo "🗄️  Initializing database..."
python3 -c "
from app import Base, engine
Base.metadata.create_all(bind=engine)
print('Database initialized successfully!')
"

echo "✅ Setup completed!"
echo ""
echo "🔧 Next steps:"
echo "1. Edit .env file with your Twilio credentials"
echo "2. Run the server: python3 app.py"
echo "3. Open frontend: open index.html in your browser"
echo ""
echo "📝 To run without Twilio (development mode):"
echo "   - Leave Twilio variables empty in .env"
echo "   - Verification codes will be printed to console"

---

# run.sh - Script to start the application
#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/version > /dev/null; then
    echo "❌ Ollama is not running. Starting Ollama..."
    ollama serve &
    sleep 5
fi

# Start the FastAPI server
echo "🚀 Starting SMS Verification Chatbot server..."
python3 app.py

---

# requirements.txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
pydantic==2.5.0
PyJWT==2.8.0
twilio==8.10.0
requests==2.31.0
python-multipart==0.0.6
python-dotenv==1.0.0