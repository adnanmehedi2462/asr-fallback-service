#!/bin/bash

# Audio Transcription Service - Development Setup Script

set -e

echo "🎵 Setting up Audio Transcription Service with ASR Fallback..."

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed. Please install Python 3.8 or later."
    exit 1
fi

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is required but not installed. Please install pip3."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📚 Installing Python dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p uploads
mkdir -p outputs
mkdir -p test_uploads
mkdir -p test_outputs

# Copy environment file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️ Creating environment configuration..."
    cp dev.env .env
    echo "📝 Please edit .env file to add your OpenAI API key"
fi

# Check for FFmpeg
if command -v ffmpeg &> /dev/null; then
    echo "✅ FFmpeg is installed"
else
    echo "⚠️ FFmpeg is not installed. This is required for video file processing."
    echo "   Install instructions:"
    echo "   - Ubuntu/Debian: sudo apt install ffmpeg"
    echo "   - macOS: brew install ffmpeg"
    echo "   - Windows: Download from https://ffmpeg.org/"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your OpenAI API key (if using OpenAI provider)"
echo "2. Run the application: python src/app.py"
echo "3. Run tests: pytest -q"
echo ""
echo "The service will be available at http://127.0.0.1:5000"
echo ""
echo "ASR Providers configured:"
echo "- OpenAI Whisper API (requires OPENAI_API_KEY)"
echo "- Local faster-whisper (automatically downloaded on first use)"
echo "- Auto fallback (tries OpenAI first, falls back to local)"
