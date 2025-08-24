#!/usr/bin/env python3
"""
Simplified Flask app for testing
"""

import os
import sys
from flask import Flask, jsonify

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Creating Flask app...")
app = Flask(__name__)

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'message': 'Simple Flask app is running'})

@app.route('/')
def index():
    return jsonify({'message': 'Audio Transcription Service', 'status': 'running'})

if __name__ == '__main__':
    print("Starting Flask server...")
    app.run(host='127.0.0.1', port=5000, debug=True)
