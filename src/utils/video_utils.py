"""
Video processing utilities with ASR provider switching
Handles OpenAI Whisper API and local faster-whisper fallback
"""

import os
import logging
import json
import tempfile
import subprocess
from typing import Dict, Any, Optional, Union
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Import OpenAI with fallback
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    logger.warning("OpenAI package not available")
    openai = None
    OPENAI_AVAILABLE = False

from .asr_local import transcribe_local

def extract_audio_from_video(video_path: str) -> bytes:
    """
    Extract audio from video file using ffmpeg
    
    Args:
        video_path: Path to the video file
    
    Returns:
        Audio data as bytes
    """
    try:
        # Create temporary file for audio extraction
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
            temp_audio_path = temp_audio.name
        
        # Use ffmpeg to extract audio
        cmd = [
            'ffmpeg', '-i', video_path,
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            '-y',  # Overwrite output file
            temp_audio_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error(f"ffmpeg error: {result.stderr}")
            raise Exception(f"Audio extraction failed: {result.stderr}")
        
        # Read the extracted audio
        with open(temp_audio_path, 'rb') as f:
            audio_data = f.read()
        
        # Clean up
        os.unlink(temp_audio_path)
        
        logger.info(f"Extracted audio from {video_path}: {len(audio_data)} bytes")
        return audio_data
        
    except Exception as e:
        logger.error(f"Failed to extract audio: {str(e)}")
        raise

def get_whisper_srt(f_name: str, audio_bytes: bytes, language: Optional[str] = None) -> bytes:
    """
    Generate SRT content using configured ASR provider
    
    Args:
        f_name: File name for logging
        audio_bytes: Audio data
        language: Optional language code
    
    Returns:
        SRT content as bytes
    """
    provider = os.getenv('WHISPER_PROVIDER', 'auto')
    logger.info(f"Processing {f_name} with provider: {provider}")
    
    transcription_result = None
    provider_used = None
    
    try:
        if provider == 'openai':
            transcription_result = _transcribe_with_openai(audio_bytes, language)
            provider_used = 'openai'
            
        elif provider == 'faster-whisper':
            transcription_result = _transcribe_with_local(audio_bytes, language)
            provider_used = 'faster-whisper'
            
        elif provider == 'auto':
            # Try OpenAI first, fallback to local
            try:
                transcription_result = _transcribe_with_openai(audio_bytes, language)
                provider_used = 'openai'
                logger.info("Used OpenAI for transcription")
            except Exception as openai_error:
                logger.warning(f"OpenAI failed: {str(openai_error)}")
                logger.info("Falling back to local ASR")
                transcription_result = _transcribe_with_local(audio_bytes, language)
                provider_used = 'faster-whisper'
                
        else:
            raise ValueError(f"Invalid WHISPER_PROVIDER: {provider}")
        
        # Convert transcription to SRT format
        srt_content = _convert_to_srt(transcription_result)
        
        logger.info(f"Generated SRT with {provider_used}: {len(srt_content)} bytes")
        
        # Add provider info to the result for tracking
        if hasattr(srt_content, 'decode'):
            srt_with_header = f"# Generated with {provider_used}\n" + srt_content.decode('utf-8')
            return srt_with_header.encode('utf-8')
        else:
            return f"# Generated with {provider_used}\n{srt_content}".encode('utf-8')
        
    except Exception as e:
        logger.error(f"Transcription failed with all providers: {str(e)}")
        raise Exception(f"ASR processing failed: {str(e)}")

def _transcribe_with_openai(audio_bytes: bytes, language: Optional[str] = None) -> Dict[str, Any]:
    """
    Transcribe using OpenAI Whisper API
    
    Args:
        audio_bytes: Audio data
        language: Optional language code
    
    Returns:
        Transcription result in verbose_json format
    """
    if not OPENAI_AVAILABLE:
        raise Exception("OpenAI package not available")
    
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise Exception("OPENAI_API_KEY not configured")
    
    # Set up OpenAI client
    openai.api_key = api_key
    
    # Create temporary file for API call
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
        temp_file.write(audio_bytes)
        temp_file_path = temp_file.name
    
    try:
        # Call OpenAI Whisper API
        with open(temp_file_path, 'rb') as audio_file:
            params = {
                'file': audio_file,
                'model': 'whisper-1',
                'response_format': 'verbose_json',
                'timestamp_granularities': ['word', 'segment']
            }
            
            if language:
                params['language'] = language
            
            response = openai.Audio.transcribe(**params)
        
        logger.info(f"OpenAI transcription completed: {len(response.get('text', ''))} characters")
        return response
        
    finally:
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)

def _transcribe_with_local(audio_bytes: bytes, language: Optional[str] = None) -> Dict[str, Any]:
    """
    Transcribe using local faster-whisper
    
    Args:
        audio_bytes: Audio data
        language: Optional language code
    
    Returns:
        Transcription result in OpenAI-compatible format
    """
    return transcribe_local(audio_bytes, language)

def _convert_to_srt(transcription: Dict[str, Any]) -> str:
    """
    Convert transcription result to SRT format
    
    Args:
        transcription: Transcription result with segments
    
    Returns:
        SRT formatted string
    """
    srt_lines = []
    
    segments = transcription.get('segments', [])
    
    for i, segment in enumerate(segments, 1):
        # Format timestamps
        start_time = _seconds_to_srt_time(segment['start'])
        end_time = _seconds_to_srt_time(segment['end'])
        
        # Add SRT entry
        srt_lines.append(str(i))
        srt_lines.append(f"{start_time} --> {end_time}")
        srt_lines.append(segment['text'].strip())
        srt_lines.append("")  # Empty line between entries
    
    return "\n".join(srt_lines)

def _seconds_to_srt_time(seconds: float) -> str:
    """
    Convert seconds to SRT timestamp format (HH:MM:SS,mmm)
    
    Args:
        seconds: Time in seconds
    
    Returns:
        SRT formatted timestamp
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    milliseconds = int(round((seconds % 1) * 1000))
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

def build_srt_file_callable(project, language: Optional[str] = None) -> Dict[str, Any]:
    """
    Main callable for building SRT files
    
    Args:
        project: ProjectInstance object
        language: Optional language code
    
    Returns:
        Dictionary with success status and result info
    """
    try:
        logger.info(f"Building SRT for project {project.id}")
        
        # Check if media file exists
        if not project.media_file or not os.path.exists(project.media_file):
            return {
                'success': False,
                'error': 'Media file not found'
            }
        
        # Extract audio from video/audio file
        logger.info("Extracting audio...")
        
        # For audio files, read directly; for video files, extract audio
        file_ext = os.path.splitext(project.media_file)[1].lower()
        
        if file_ext in ['.mp3', '.wav', '.m4a', '.flac', '.ogg']:
            # Direct audio file
            with open(project.media_file, 'rb') as f:
                audio_bytes = f.read()
        else:
            # Video file - extract audio
            audio_bytes = extract_audio_from_video(project.media_file)
        
        # Generate SRT using ASR
        logger.info("Generating SRT...")
        srt_content = get_whisper_srt(
            os.path.basename(project.media_file),
            audio_bytes,
            language
        )
        
        # Save SRT file
        output_dir = os.getenv('OUTPUT_FOLDER', './outputs')
        os.makedirs(output_dir, exist_ok=True)
        
        srt_filename = f"{project.id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.srt"
        srt_path = os.path.join(output_dir, srt_filename)
        
        with open(srt_path, 'wb') as f:
            if isinstance(srt_content, str):
                f.write(srt_content.encode('utf-8'))
            else:
                f.write(srt_content)
        
        logger.info(f"SRT file saved: {srt_path}")
        
        # Determine which provider was used
        provider_used = "unknown"
        if isinstance(srt_content, bytes):
            srt_text = srt_content.decode('utf-8')
        else:
            srt_text = srt_content
            
        if "# Generated with" in srt_text:
            provider_used = srt_text.split("# Generated with ")[1].split("\n")[0]
        
        return {
            'success': True,
            'srt_file': srt_path,
            'provider_used': provider_used
        }
        
    except Exception as e:
        logger.error(f"SRT generation failed: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }
