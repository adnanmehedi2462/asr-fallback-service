#!/usr/bin/env python3
"""
Example usage script for the Audio Transcription Service
Demonstrates the complete workflow from project creation to SRT download
"""

import requests
import json
import time
import os
import sys

# Configuration
BASE_URL = "http://127.0.0.1:5000"
SAMPLE_AUDIO_FILE = "example_audio.wav"

def create_sample_audio():
    """Create a simple sample audio file for testing"""
    # Create a minimal WAV file header + some data
    wav_header = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x08\x00\x00'
    wav_data = b'\x00\x00' * 1000  # Some audio data
    
    with open(SAMPLE_AUDIO_FILE, 'wb') as f:
        f.write(wav_header + wav_data)
    
    print(f"✅ Created sample audio file: {SAMPLE_AUDIO_FILE}")

def check_service_health():
    """Check if the service is running"""
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Service is healthy (Provider: {data.get('whisper_provider', 'unknown')})")
            return True
        else:
            print(f"❌ Service health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to service. Make sure it's running on http://127.0.0.1:5000")
        return False

def create_project(name):
    """Create a new transcription project"""
    try:
        response = requests.post(
            f"{BASE_URL}/projects",
            json={"name": name},
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✅ Created project: {data['project_id']} ({data['name']})")
            return data['project_id']
        else:
            print(f"❌ Failed to create project: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error creating project: {e}")
        return None

def upload_file(project_id, file_path):
    """Upload audio file to project"""
    try:
        with open(file_path, 'rb') as f:
            files = {'file': (os.path.basename(file_path), f)}
            response = requests.post(f"{BASE_URL}/projects/{project_id}/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Uploaded file: {data['filename']}")
            return True
        else:
            print(f"❌ Failed to upload file: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error uploading file: {e}")
        return False

def generate_srt(project_id, language="en"):
    """Generate SRT file for the project"""
    try:
        response = requests.post(
            f"{BASE_URL}/build_srt_file/{project_id}",
            json={"language": language},
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Generated SRT file using {data.get('provider_used', 'unknown')} provider")
            return True
        else:
            print(f"❌ Failed to generate SRT: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error generating SRT: {e}")
        return False

def check_project_status(project_id):
    """Check project status"""
    try:
        response = requests.get(f"{BASE_URL}/projects/{project_id}/status")
        
        if response.status_code == 200:
            data = response.json()
            print(f"📊 Project status: {data['status']}")
            return data
        else:
            print(f"❌ Failed to get project status: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Error checking status: {e}")
        return None

def download_srt(project_id, output_filename):
    """Download the generated SRT file"""
    try:
        response = requests.get(f"{BASE_URL}/projects/{project_id}/download")
        
        if response.status_code == 200:
            with open(output_filename, 'wb') as f:
                f.write(response.content)
            print(f"✅ Downloaded SRT file: {output_filename}")
            
            # Show a preview of the content
            with open(output_filename, 'r') as f:
                content = f.read()
                print("\n📄 SRT Content Preview:")
                print("-" * 40)
                print(content[:500] + ("..." if len(content) > 500 else ""))
                print("-" * 40)
            
            return True
        else:
            print(f"❌ Failed to download SRT: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error downloading SRT: {e}")
        return False

def main():
    """Main example workflow"""
    print("🎵 Audio Transcription Service - Example Usage")
    print("=" * 50)
    
    # Check if service is running
    if not check_service_health():
        print("\n💡 Start the service with: python src/app.py")
        sys.exit(1)
    
    # Create sample audio if it doesn't exist
    if not os.path.exists(SAMPLE_AUDIO_FILE):
        create_sample_audio()
    
    # Create project
    project_name = f"Example Project {int(time.time())}"
    project_id = create_project(project_name)
    if not project_id:
        sys.exit(1)
    
    # Upload file
    if not upload_file(project_id, SAMPLE_AUDIO_FILE):
        sys.exit(1)
    
    # Check status
    status_data = check_project_status(project_id)
    if not status_data:
        sys.exit(1)
    
    # Generate SRT
    print("\n🔄 Generating SRT file (this may take a moment)...")
    if not generate_srt(project_id):
        sys.exit(1)
    
    # Wait a moment for processing
    time.sleep(2)
    
    # Check final status
    final_status = check_project_status(project_id)
    if final_status and final_status['status'] == 'media_srt_created':
        # Download SRT
        output_file = f"example_output_{project_id}.srt"
        if download_srt(project_id, output_file):
            print(f"\n🎉 Success! Complete workflow finished.")
            print(f"📁 SRT file saved as: {output_file}")
        else:
            print("\n❌ Failed to download SRT file")
    else:
        print(f"\n❌ SRT generation failed. Final status: {final_status['status'] if final_status else 'unknown'}")
    
    # Cleanup
    if os.path.exists(SAMPLE_AUDIO_FILE):
        os.remove(SAMPLE_AUDIO_FILE)
        print(f"🧹 Cleaned up sample audio file")

if __name__ == "__main__":
    main()
