"""
Tests for ASR fallback functionality
"""

import pytest
import json
import os
import tempfile
from unittest.mock import patch, MagicMock, mock_open
import sys

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from utils.asr_local import transcribe_local, _convert_to_openai_format, _create_mock_transcription
from utils.video_utils import get_whisper_srt, _convert_to_srt, _seconds_to_srt_time


class TestASRLocal:
    """Test local ASR functionality"""
    
    def test_mock_transcription_format(self):
        """Test that mock transcription follows OpenAI format"""
        result = _create_mock_transcription()
        
        # Check required top-level keys
        required_keys = ["task", "language", "duration", "text", "segments"]
        for key in required_keys:
            assert key in result, f"Missing key: {key}"
        
        # Check segments format
        assert isinstance(result["segments"], list)
        if result["segments"]:
            segment = result["segments"][0]
            segment_keys = ["id", "start", "end", "text", "words"]
            for key in segment_keys:
                assert key in segment, f"Missing segment key: {key}"
            
            # Check words format
            if segment["words"]:
                word = segment["words"][0]
                word_keys = ["word", "start", "end"]
                for key in word_keys:
                    assert key in word, f"Missing word key: {key}"
    
    @patch('utils.asr_local.FASTER_WHISPER_AVAILABLE', False)
    def test_transcribe_local_mock_fallback(self):
        """Test transcribe_local falls back to mock when faster-whisper unavailable"""
        audio_bytes = b"dummy audio data"
        result = transcribe_local(audio_bytes, language="en")
        
        # Should return mock data
        assert result["task"] == "transcribe"
        assert result["language"] == "en"
        assert "segments" in result
        assert isinstance(result["text"], str)
    
    def test_openai_format_conversion(self):
        """Test conversion to OpenAI format with mock data"""
        # Mock faster-whisper segments
        mock_segments = [
            MagicMock(
                start=0.0,
                end=2.5,
                text=" Hello world",
                words=[
                    MagicMock(word="Hello", start=0.0, end=1.0),
                    MagicMock(word="world", start=1.5, end=2.5)
                ]
            ),
            MagicMock(
                start=2.5,
                end=5.0,
                text=" This is a test",
                words=[
                    MagicMock(word="This", start=2.5, end=3.0),
                    MagicMock(word="is", start=3.0, end=3.2),
                    MagicMock(word="a", start=3.2, end=3.3),
                    MagicMock(word="test", start=3.3, end=5.0)
                ]
            )
        ]
        
        mock_info = MagicMock(language="en")
        
        result = _convert_to_openai_format(mock_segments, mock_info)
        
        # Validate structure
        assert result["language"] == "en"
        assert len(result["segments"]) == 2
        
        # Check first segment
        seg1 = result["segments"][0]
        assert seg1["id"] == 0
        assert seg1["start"] == 0.0
        assert seg1["end"] == 2.5
        assert seg1["text"] == " Hello world"
        assert len(seg1["words"]) == 2
        
        # Check word structure
        word1 = seg1["words"][0]
        assert word1["word"] == "Hello"
        assert word1["start"] == 0.0
        assert word1["end"] == 1.0


class TestVideoUtils:
    """Test video processing utilities"""
    
    def test_seconds_to_srt_time(self):
        """Test SRT timestamp conversion"""
        # Test various time values
        assert _seconds_to_srt_time(0.0) == "00:00:00,000"
        assert _seconds_to_srt_time(1.5) == "00:00:01,500"
        assert _seconds_to_srt_time(61.123) == "00:01:01,123"
        assert _seconds_to_srt_time(3661.999) == "01:01:01,999"
    
    def test_convert_to_srt(self):
        """Test conversion from transcription to SRT format"""
        transcription = {
            "text": "Hello world. This is a test.",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 2.5,
                    "text": " Hello world."
                },
                {
                    "id": 1,
                    "start": 2.5,
                    "end": 5.0,
                    "text": " This is a test."
                }
            ]
        }
        
        srt_content = _convert_to_srt(transcription)
        
        expected_lines = [
            "1",
            "00:00:00,000 --> 00:00:02,500",
            "Hello world.",
            "",
            "2",
            "00:00:02,500 --> 00:00:05,000",
            "This is a test.",
            ""
        ]
        
        assert srt_content == "\n".join(expected_lines)
    
    @patch.dict(os.environ, {'WHISPER_PROVIDER': 'faster-whisper'})
    @patch('utils.video_utils._transcribe_with_local')
    def test_get_whisper_srt_local_provider(self, mock_transcribe_local):
        """Test get_whisper_srt with local provider"""
        # Mock transcription result
        mock_transcribe_local.return_value = {
            "text": "Test transcription",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": " Test transcription"
                }
            ]
        }
        
        audio_bytes = b"dummy audio"
        result = get_whisper_srt("test.wav", audio_bytes)
        
        # Check that local transcription was called
        mock_transcribe_local.assert_called_once_with(audio_bytes, None)
        
        # Check result format
        assert isinstance(result, bytes)
        srt_text = result.decode('utf-8')
        assert "# Generated with faster-whisper" in srt_text
        assert "Test transcription" in srt_text
    
    @patch.dict(os.environ, {'WHISPER_PROVIDER': 'openai', 'OPENAI_API_KEY': 'test_key'})
    @patch('utils.video_utils._transcribe_with_openai')
    def test_get_whisper_srt_openai_provider(self, mock_transcribe_openai):
        """Test get_whisper_srt with OpenAI provider"""
        # Mock OpenAI response
        mock_transcribe_openai.return_value = {
            "text": "OpenAI transcription",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": " OpenAI transcription"
                }
            ]
        }
        
        audio_bytes = b"dummy audio"
        result = get_whisper_srt("test.wav", audio_bytes)
        
        # Check that OpenAI transcription was called
        mock_transcribe_openai.assert_called_once_with(audio_bytes, None)
        
        # Check result format
        assert isinstance(result, bytes)
        srt_text = result.decode('utf-8')
        assert "# Generated with openai" in srt_text
        assert "OpenAI transcription" in srt_text
    
    @patch.dict(os.environ, {'WHISPER_PROVIDER': 'auto'})
    @patch('utils.video_utils._transcribe_with_openai')
    @patch('utils.video_utils._transcribe_with_local')
    def test_get_whisper_srt_auto_fallback(self, mock_transcribe_local, mock_transcribe_openai):
        """Test auto provider with fallback to local"""
        # Mock OpenAI to fail
        mock_transcribe_openai.side_effect = Exception("OpenAI API error")
        
        # Mock local to succeed
        mock_transcribe_local.return_value = {
            "text": "Local fallback transcription",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": " Local fallback transcription"
                }
            ]
        }
        
        audio_bytes = b"dummy audio"
        result = get_whisper_srt("test.wav", audio_bytes)
        
        # Check that both were attempted
        mock_transcribe_openai.assert_called_once()
        mock_transcribe_local.assert_called_once()
        
        # Check result uses local fallback
        srt_text = result.decode('utf-8')
        assert "# Generated with faster-whisper" in srt_text
        assert "Local fallback transcription" in srt_text


class TestErrorHandling:
    """Test error handling scenarios"""
    
    def test_invalid_provider(self):
        """Test handling of invalid provider configuration"""
        with patch.dict(os.environ, {'WHISPER_PROVIDER': 'invalid_provider'}):
            with pytest.raises(ValueError, match="Invalid WHISPER_PROVIDER"):
                get_whisper_srt("test.wav", b"dummy audio")
    
    @patch('utils.asr_local.tempfile.NamedTemporaryFile')
    def test_transcribe_local_file_error(self, mock_tempfile):
        """Test local transcription with file handling errors"""
        # Mock tempfile to raise exception
        mock_tempfile.side_effect = Exception("File system error")
        
        with pytest.raises(Exception, match="Local ASR error"):
            transcribe_local(b"dummy audio")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
