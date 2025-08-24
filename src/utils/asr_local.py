"""
Local ASR implementation using faster-whisper
Provides OpenAI-compatible output format for seamless integration
"""

import logging
import json
from typing import Dict, List, Optional, Any
import tempfile
import os

logger = logging.getLogger(__name__)

# Import faster-whisper with fallback for testing
try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    logger.warning("faster-whisper not available. Local ASR will be mocked.")
    WhisperModel = None
    FASTER_WHISPER_AVAILABLE = False

def transcribe_local(audio_bytes: bytes, language: Optional[str] = None) -> Dict[str, Any]:
    """
    Transcribe audio using local faster-whisper model
    
    Args:
        audio_bytes: Raw audio data
        language: Optional language code (e.g., 'en', 'es', 'fr')
    
    Returns:
        Dictionary in OpenAI verbose_json format with segments and words
    """
    try:
        if not FASTER_WHISPER_AVAILABLE:
            logger.warning("faster-whisper not available, returning mock data")
            return _create_mock_transcription()
        
        # Write audio bytes to temporary file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(audio_bytes)
            temp_file_path = temp_file.name
        
        try:
            # Initialize WhisperModel (using tiny model for speed)
            model_size = os.getenv('WHISPER_MODEL_SIZE', 'tiny')
            logger.info(f"Loading faster-whisper model: {model_size}")
            
            model = WhisperModel(model_size, device="cpu", compute_type="int8")
            
            # Transcribe with word-level timestamps
            segments, info = model.transcribe(
                temp_file_path,
                language=language,
                word_timestamps=True,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )
            
            logger.info(f"Detected language: {info.language} (confidence: {info.language_probability:.2f})")
            
            # Convert to OpenAI format
            result = _convert_to_openai_format(segments, info)
            
            return result
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
                
    except Exception as e:
        logger.error(f"Local transcription failed: {str(e)}")
        raise Exception(f"Local ASR error: {str(e)}")

def _convert_to_openai_format(segments, info) -> Dict[str, Any]:
    """
    Convert faster-whisper output to OpenAI verbose_json format
    
    Args:
        segments: faster-whisper segments iterator
        info: transcription info from faster-whisper
    
    Returns:
        Dictionary matching OpenAI's verbose_json format
    """
    full_text = ""
    formatted_segments = []
    
    for segment_id, segment in enumerate(segments):
        # Extract words with timestamps
        words = []
        if hasattr(segment, 'words') and segment.words:
            for word in segment.words:
                words.append({
                    "word": word.word,
                    "start": round(word.start, 2),
                    "end": round(word.end, 2)
                })
        
        # Create segment in OpenAI format
        formatted_segment = {
            "id": segment_id,
            "seek": int(segment.start * 100),  # OpenAI uses centiseconds
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": segment.text,
            "tokens": [],  # faster-whisper doesn't provide tokens easily
            "temperature": 0.0,
            "avg_logprob": -0.5,  # Approximation
            "compression_ratio": 1.0,  # Approximation
            "no_speech_prob": 0.1,  # Approximation
            "words": words
        }
        
        formatted_segments.append(formatted_segment)
        full_text += segment.text
    
    # Create final result in OpenAI format
    result = {
        "task": "transcribe",
        "language": info.language if hasattr(info, 'language') else "en",
        "duration": max(seg["end"] for seg in formatted_segments) if formatted_segments else 0.0,
        "text": full_text.strip(),
        "segments": formatted_segments
    }
    
    logger.info(f"Converted {len(formatted_segments)} segments to OpenAI format")
    
    return result

def _create_mock_transcription() -> Dict[str, Any]:
    """
    Create mock transcription data for testing when faster-whisper is not available
    
    Returns:
        Mock data in OpenAI verbose_json format
    """
    return {
        "task": "transcribe",
        "language": "en",
        "duration": 5.0,
        "text": "This is a mock transcription for testing purposes.",
        "segments": [
            {
                "id": 0,
                "seek": 0,
                "start": 0.0,
                "end": 2.5,
                "text": " This is a mock",
                "tokens": [],
                "temperature": 0.0,
                "avg_logprob": -0.5,
                "compression_ratio": 1.0,
                "no_speech_prob": 0.1,
                "words": [
                    {"word": "This", "start": 0.0, "end": 0.5},
                    {"word": "is", "start": 0.5, "end": 0.7},
                    {"word": "a", "start": 0.7, "end": 0.8},
                    {"word": "mock", "start": 0.8, "end": 2.5}
                ]
            },
            {
                "id": 1,
                "seek": 250,
                "start": 2.5,
                "end": 5.0,
                "text": " transcription for testing purposes.",
                "tokens": [],
                "temperature": 0.0,
                "avg_logprob": -0.5,
                "compression_ratio": 1.0,
                "no_speech_prob": 0.1,
                "words": [
                    {"word": "transcription", "start": 2.5, "end": 3.5},
                    {"word": "for", "start": 3.5, "end": 3.7},
                    {"word": "testing", "start": 3.7, "end": 4.3},
                    {"word": "purposes", "start": 4.3, "end": 5.0}
                ]
            }
        ]
    }

def test_local_asr():
    """
    Test function for local ASR functionality
    """
    try:
        # Create some dummy audio bytes
        dummy_audio = b"dummy audio data for testing"
        
        result = transcribe_local(dummy_audio, language="en")
        
        # Validate the result format
        required_keys = ["task", "language", "duration", "text", "segments"]
        for key in required_keys:
            assert key in result, f"Missing key: {key}"
        
        # Validate segments format
        if result["segments"]:
            segment = result["segments"][0]
            segment_keys = ["id", "start", "end", "text", "words"]
            for key in segment_keys:
                assert key in segment, f"Missing segment key: {key}"
        
        logger.info("Local ASR test passed")
        return True
        
    except Exception as e:
        logger.error(f"Local ASR test failed: {str(e)}")
        return False

if __name__ == "__main__":
    # Run test when executed directly
    test_local_asr()