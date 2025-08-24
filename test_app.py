#!/usr/bin/env python3
"""
Simple test script to check if the Flask app starts correctly
"""

import os
import sys

# Add current directory to Python path
sys.path.insert(0, '.')

# Set environment variables
os.environ['FLASK_DEBUG'] = 'True'
os.environ['FLASK_PORT'] = '5000'
os.environ['FLASK_HOST'] = '127.0.0.1'
os.environ['WHISPER_PROVIDER'] = 'faster-whisper'

print("🔧 Environment variables set:")
print(f"  FLASK_DEBUG: {os.environ.get('FLASK_DEBUG')}")
print(f"  FLASK_PORT: {os.environ.get('FLASK_PORT')}")
print(f"  WHISPER_PROVIDER: {os.environ.get('WHISPER_PROVIDER')}")

print("\n📦 Testing imports...")
try:
    from src.models.project import ProjectStatus
    print("✅ Models imported successfully")
except Exception as e:
    print(f"❌ Models import failed: {e}")

try:
    from src.utils.asr_local import transcribe_local
    print("✅ ASR utils imported successfully")
except Exception as e:
    print(f"❌ ASR utils import failed: {e}")

try:
    from src.utils.video_utils import build_srt_file_callable
    print("✅ Video utils imported successfully")
except Exception as e:
    print(f"❌ Video utils import failed: {e}")

print("\n🚀 Starting Flask application...")
try:
    # Import and run the Flask app
    from src.app import app
    print("✅ Flask app imported successfully")
    
    # Run the app
    if __name__ == '__main__':
        app.run(host='127.0.0.1', port=5000, debug=True)
        
except Exception as e:
    print(f"❌ Flask app failed to start: {e}")
    import traceback
    traceback.print_exc()
