"""
Test configuration and fixtures
"""

import pytest
import os
import tempfile
import shutil
from unittest.mock import patch


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Set up test environment"""
    # Set test environment
    os.environ['ENV_FILE'] = 'test.env'
    os.environ['WHISPER_PROVIDER'] = 'faster-whisper'
    
    # Create test directories
    test_upload_dir = tempfile.mkdtemp(prefix='test_uploads_')
    test_output_dir = tempfile.mkdtemp(prefix='test_outputs_')
    
    os.environ['UPLOAD_FOLDER'] = test_upload_dir
    os.environ['OUTPUT_FOLDER'] = test_output_dir
    
    yield
    
    # Cleanup
    if os.path.exists(test_upload_dir):
        shutil.rmtree(test_upload_dir)
    if os.path.exists(test_output_dir):
        shutil.rmtree(test_output_dir)


@pytest.fixture
def mock_ffmpeg():
    """Mock ffmpeg for testing"""
    with patch('subprocess.run') as mock_run:
        mock_run.return_value.returncode = 0
        mock_run.return_value.stderr = ""
        yield mock_run
