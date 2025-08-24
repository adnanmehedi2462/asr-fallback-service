"""
Integration tests for the Flask application
"""

import pytest
import json
import os
import tempfile
import sys
from unittest.mock import patch, MagicMock

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

try:
    from app import app
except ImportError:
    from working_app import app
from models.project import ProjectStatus


@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
    app.config['OUTPUT_FOLDER'] = tempfile.mkdtemp()
    
    with app.test_client() as client:
        with app.app_context():
            yield client


@pytest.fixture
def sample_audio_file():
    """Create a sample audio file for testing"""
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        # Write some dummy audio data
        f.write(b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x08\x00\x00\x00\x00\x00\x00\x00\x00')
        return f.name


class TestBasicEndpoints:
    """Test basic API endpoints"""
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get('/health')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'timestamp' in data
        assert 'whisper_provider' in data
    
    def test_create_project(self, client):
        """Test project creation"""
        project_data = {'name': 'Test Project'}
        response = client.post('/projects', 
                             data=json.dumps(project_data),
                             content_type='application/json')
        
        assert response.status_code == 201
        
        data = json.loads(response.data)
        assert 'project_id' in data
        assert data['name'] == 'Test Project'
        assert data['status'] == 'created'
        assert data['message'] == 'Project created successfully'
    
    def test_project_not_found(self, client):
        """Test accessing non-existent project"""
        response = client.get('/projects/non-existent-id/status')
        assert response.status_code == 404
        
        data = json.loads(response.data)
        assert data['error'] == 'Project not found'


class TestFileUpload:
    """Test file upload functionality"""
    
    def test_upload_audio_file(self, client, sample_audio_file):
        """Test uploading an audio file"""
        # First create a project
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'Upload Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        # Upload file
        with open(sample_audio_file, 'rb') as f:
            response = client.post(f'/projects/{project_id}/upload',
                                 data={'file': (f, 'test.wav')},
                                 content_type='multipart/form-data')
        
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['project_id'] == project_id
        assert 'filename' in data
        assert data['status'] == 'media_uploaded'
        
        # Clean up
        os.unlink(sample_audio_file)
    
    def test_upload_without_file(self, client):
        """Test upload endpoint without file"""
        # Create project first
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        response = client.post(f'/projects/{project_id}/upload')
        assert response.status_code == 400
        
        data = json.loads(response.data)
        assert data['error'] == 'No file provided'
    
    def test_upload_unsupported_format(self, client):
        """Test uploading unsupported file format"""
        # Create project
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        # Try to upload a text file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            f.write(b'This is not an audio file')
            f.flush()
            
            with open(f.name, 'rb') as upload_file:
                response = client.post(f'/projects/{project_id}/upload',
                                     data={'file': (upload_file, 'test.txt')},
                                     content_type='multipart/form-data')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['error'] == 'File type not supported'
        
        os.unlink(f.name)


class TestSRTGeneration:
    """Test SRT file generation with ASR fallback"""
    
    @patch.dict(os.environ, {'WHISPER_PROVIDER': 'faster-whisper'})
    @patch('utils.asr_local.transcribe_local')
    @patch('utils.video_utils.extract_audio_from_video')
    def test_build_srt_with_local_asr(self, mock_extract_audio, mock_transcribe_local, client, sample_audio_file):
        """Test SRT generation using local ASR"""
        # Mock transcription result
        mock_transcribe_local.return_value = {
            "text": "This is a test transcription.",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": " This is a test transcription."
                }
            ]
        }
        
        # Mock audio extraction to return dummy data
        mock_extract_audio.return_value = b"dummy audio data"
        
        # Create project and upload file
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'SRT Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        with open(sample_audio_file, 'rb') as f:
            upload_response = client.post(f'/projects/{project_id}/upload',
                                        data={'file': (f, 'test.wav')},
                                        content_type='multipart/form-data')
        
        assert upload_response.status_code == 200
        
        # Generate SRT
        srt_response = client.post(f'/build_srt_file/{project_id}',
                                 data=json.dumps({'language': 'en'}),
                                 content_type='application/json')
        
        assert srt_response.status_code == 200
        
        data = json.loads(srt_response.data)
        assert data['status'] == 'media_srt_created'
        assert 'srt_file' in data
        assert data['provider_used'] == 'faster-whisper'
        
        # Verify the SRT file was created
        assert os.path.exists(data['srt_file'])
        
        # Check SRT content
        with open(data['srt_file'], 'r') as f:
            srt_content = f.read()
            assert "# Generated with faster-whisper" in srt_content
            assert "This is a test transcription" in srt_content
        
        # Clean up
        os.unlink(sample_audio_file)
        os.unlink(data['srt_file'])
    
    def test_build_srt_without_media(self, client):
        """Test SRT generation without uploaded media"""
        # Create project but don't upload file
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'No Media Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        # Try to generate SRT
        response = client.post(f'/build_srt_file/{project_id}')
        assert response.status_code == 400
        
        data = json.loads(response.data)
        assert data['error'] == 'Project media not uploaded yet'
    
    @patch.dict(os.environ, {'WHISPER_PROVIDER': 'auto'})
    @patch('utils.video_utils._transcribe_with_openai')
    @patch('utils.asr_local.transcribe_local')
    def test_auto_provider_fallback(self, mock_transcribe_local, mock_transcribe_openai, client, sample_audio_file):
        """Test auto provider with OpenAI failure and local fallback"""
        # Mock OpenAI to fail
        mock_transcribe_openai.side_effect = Exception("OpenAI API error")
        
        # Mock local to succeed
        mock_transcribe_local.return_value = {
            "text": "Fallback transcription works.",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": " Fallback transcription works."
                }
            ]
        }
        
        # Create project and upload file
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'Fallback Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        with open(sample_audio_file, 'rb') as f:
            upload_response = client.post(f'/projects/{project_id}/upload',
                                        data={'file': (f, 'test.wav')},
                                        content_type='multipart/form-data')
        
        # Generate SRT
        srt_response = client.post(f'/build_srt_file/{project_id}')
        
        assert srt_response.status_code == 200
        
        data = json.loads(srt_response.data)
        assert data['status'] == 'media_srt_created'
        assert data['provider_used'] == 'faster-whisper'  # Should fallback to local
        
        # Clean up
        os.unlink(sample_audio_file)
        if 'srt_file' in data and os.path.exists(data['srt_file']):
            os.unlink(data['srt_file'])


class TestProjectStatus:
    """Test project status tracking"""
    
    def test_project_status_progression(self, client, sample_audio_file):
        """Test that project status progresses correctly"""
        # Create project
        project_response = client.post('/projects',
                                     data=json.dumps({'name': 'Status Test'}),
                                     content_type='application/json')
        project_data = json.loads(project_response.data)
        project_id = project_data['project_id']
        
        # Check initial status
        status_response = client.get(f'/projects/{project_id}/status')
        status_data = json.loads(status_response.data)
        assert status_data['status'] == 'created'
        
        # Upload file
        with open(sample_audio_file, 'rb') as f:
            upload_response = client.post(f'/projects/{project_id}/upload',
                                        data={'file': (f, 'test.wav')},
                                        content_type='multipart/form-data')
        
        # Check status after upload
        status_response = client.get(f'/projects/{project_id}/status')
        status_data = json.loads(status_response.data)
        assert status_data['status'] == 'media_uploaded'
        assert status_data['media_file'] is not None
        
        # Clean up
        os.unlink(sample_audio_file)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
