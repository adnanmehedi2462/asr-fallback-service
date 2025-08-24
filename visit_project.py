#!/usr/bin/env python3
"""
How to Visit and Use Your ASR Fallback Project
"""

import os
import sys

print("🎯 HOW TO VISIT YOUR ASR FALLBACK PROJECT")
print("=" * 60)

# Show project location
project_path = "/home/adnan/recorde audia"
print(f"\n📁 Your Project Location:")
print(f"   {project_path}")

print(f"\n🚀 HOW TO START YOUR PROJECT:")
print("   1. Open terminal")
print("   2. Navigate to project:")
print(f"      cd \"{project_path}\"")
print("   3. Activate virtual environment:")
print("      source venv/bin/activate")
print("   4. Start the server:")
print("      python working_app.py")

print(f"\n🌐 AVAILABLE URLs (when server is running):")
print("   ✅ Health Check:")
print("      http://127.0.0.1:5000/health")
print("   ✅ Create Project:")
print("      http://127.0.0.1:5000/projects (POST)")
print("   ✅ Upload Audio:")
print("      http://127.0.0.1:5000/projects/<project_id>/upload (POST)")
print("   ✅ Generate SRT:")
print("      http://127.0.0.1:5000/build_srt_file/<project_id> (POST)")

print(f"\n⚠️  WHY YOU GET 'Endpoint not found' ERROR:")
print("   - Your app is an API server (not a website)")
print("   - Going to http://127.0.0.1:5000/ shows 'Endpoint not found'")
print("   - You need to visit specific endpoints like /health")

print(f"\n🔍 TRY THESE COMMANDS:")
print("   # Test if server is working:")
print("   curl http://127.0.0.1:5000/health")
print("")
print("   # Create a new project:")
print("   curl -X POST http://127.0.0.1:5000/projects \\")
print("        -H 'Content-Type: application/json' \\")
print("        -d '{\"name\": \"My Project\"}'")

print(f"\n📱 EASY WAY TO TEST:")
print("   Run this script while server is running:")
print("   python demo.py")

print(f"\n🎬 COMPLETE WORKFLOW:")
print("   Run this for full demonstration:")
print("   python example_usage.py")

if os.path.exists("working_app.py"):
    print(f"\n✅ Your main app file found: working_app.py")
else:
    print(f"\n❌ Main app file not found!")

if os.path.exists("venv"):
    print(f"✅ Virtual environment found: venv/")
else:
    print(f"❌ Virtual environment not found!")

print(f"\n🏆 YOUR PROJECT IS READY!")
print("   Just start the server and use the correct endpoints!")
