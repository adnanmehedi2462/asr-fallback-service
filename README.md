# Audio Transcription Service with ASR Fallback

A Flask-based audio transcription service that supports both OpenAI Whisper API and local faster-whisper for reliable, cost-effective transcription with automatic fallback capabilities.

## Features

- **Multi-provider ASR**: Supports OpenAI Whisper API and local faster-whisper
- **Automatic Fallback**: Falls back to local ASR when OpenAI is unavailable or rate-limited
- **SRT Generation**: Generates properly formatted SRT subtitle files
- **Multiple Audio Formats**: Supports MP3, WAV, MP4, M4A, FLAC, OGG
- **RESTful API**: Clean HTTP API for project management and transcription
- **Professional Architecture**: Modular design with comprehensive error handling and logging

## Architecture

```
src/
├── app.py                 # Main Flask application
├── models/
│   └── project.py        # Project data models
└── utils/
    ├── asr_local.py      # Local ASR with faster-whisper
    └── video_utils.py    # Video processing and provider switching

tests/
├── conftest.py           # Test configuration
├── test_asr_fallback.py  # Unit tests for ASR functionality
└── test_integration.py   # Integration tests with Flask test client
```

## ASR Provider Switch

### Configuration

Set the `WHISPER_PROVIDER` environment variable to control transcription behavior:

- **`openai`**: Use OpenAI Whisper API exclusively
- **`faster-whisper`**: Use local faster-whisper exclusively  
- **`auto`**: Try OpenAI first, fallback to local on failure (recommended)

### Provider Details

#### OpenAI Provider
- **Setup**: Set `OPENAI_API_KEY` in your environment
- **Pros**: High accuracy, supports many languages, no local setup
- **Cons**: API costs, requires internet, rate limits
- **Usage**: Best for production with reliable internet and budget for API calls

#### Local Provider (faster-whisper)
- **Setup**: `pip install faster-whisper`
- **Pros**: No API costs, works offline, no rate limits
- **Cons**: Requires local compute, model download (~40MB for tiny model)
- **Usage**: Great for development, high-volume processing, or offline scenarios

#### Auto Provider (Recommended)
- **Behavior**: Attempts OpenAI first, automatically falls back to local on any error
- **Setup**: Configure both providers
- **Benefits**: Best of both worlds - high accuracy when available, reliability always

## Installation & Setup

### 1. Clone and Setup Environment

```bash
git clone <repository-url>
cd recorde-audia
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Copy and edit the environment file:

```bash
cp dev.env .env
```

Edit `.env` with your settings:

```bash
# ASR Provider (openai | faster-whisper | auto)
WHISPER_PROVIDER=auto

# OpenAI Configuration (required for openai and auto modes)
OPENAI_API_KEY=your_actual_openai_api_key_here

# Local Whisper Model Size (tiny, base, small, medium, large)
WHISPER_MODEL_SIZE=tiny

# File paths
UPLOAD_FOLDER=./uploads
OUTPUT_FOLDER=./outputs
```

### 4. Install System Dependencies

#### FFmpeg (Required for video files)

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
Download from [FFmpeg website](https://ffmpeg.org/download.html) and add to PATH.

### 5. Run the Application

```bash
python src/app.py
```

The server will start on `http://127.0.0.1:5000`

## API Usage

### 1. Health Check
```bash
curl http://localhost:5000/health
```

### 2. Create Project
```bash
curl -X POST http://localhost:5000/projects \
  -H "Content-Type: application/json" \
  -d '{"name": "My Transcription Project"}'
```

### 3. Upload Audio/Video File
```bash
curl -X POST http://localhost:5000/projects/{project_id}/upload \
  -F "file=@/path/to/your/audio.mp3"
```

### 4. Generate SRT File
```bash
curl -X POST http://localhost:5000/build_srt_file/{project_id} \
  -H "Content-Type: application/json" \
  -d '{"language": "en"}'
```

### 5. Download SRT File
```bash
curl http://localhost:5000/projects/{project_id}/download \
  --output transcription.srt
```

### 6. Check Project Status
```bash
curl http://localhost:5000/projects/{project_id}/status
```

## Development & Testing

### Running Tests

```bash
# Run all tests
pytest -q

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_asr_fallback.py -v

# Run integration tests only
pytest tests/test_integration.py -v
```

### Test Environment

Tests use a separate configuration (`test.env`) that:
- Uses local ASR by default to avoid API costs
- Creates temporary directories for uploads/outputs
- Mocks external dependencies when needed

### Development Server

```bash
# With auto-reload
FLASK_DEBUG=true python src/app.py

# Specify port
FLASK_PORT=8000 python src/app.py
```

## Deployment Considerations

### Production Setup

1. **Use a proper WSGI server**:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 src.app:app
   ```

2. **Set production environment variables**:
   ```bash
   export FLASK_DEBUG=false
   export WHISPER_PROVIDER=auto
   export OPENAI_API_KEY=your_production_key
   ```

3. **Configure file storage**: Consider using cloud storage (S3, etc.) for uploaded files and outputs

4. **Database**: Replace in-memory project storage with PostgreSQL/MySQL

5. **Monitoring**: Add proper logging, metrics, and health checks

### Security Notes

- **Never commit API keys**: Use environment variables and `.env` files (add `.env` to `.gitignore`)
- **Validate uploads**: The app validates file extensions but consider additional security measures
- **Rate limiting**: Implement rate limiting for production use
- **Authentication**: Add proper authentication for production deployments

## Troubleshooting

### Common Issues

1. **FFmpeg not found**:
   ```
   Error: ffmpeg not found in PATH
   ```
   **Solution**: Install FFmpeg (see installation section above)

2. **faster-whisper model download slow**:
   ```
   Downloading model... (this may take a while)
   ```
   **Solution**: First run downloads model (~40MB for tiny). Subsequent runs are fast.

3. **OpenAI API errors**:
   ```
   OpenAI API error: Invalid API key
   ```
   **Solution**: Check your `OPENAI_API_KEY` environment variable

4. **Out of memory with large files**:
   ```
   RuntimeError: CUDA out of memory
   ```
   **Solution**: Use smaller Whisper model (`WHISPER_MODEL_SIZE=tiny`) or enable CPU mode

### Performance Tuning

- **Model Size**: Use `tiny` for speed, `base` or `small` for better accuracy
- **File Size**: Consider chunking very large files (>100MB)
- **Concurrent Requests**: Use a proper WSGI server with multiple workers

### Logs

Application logs include:
- Provider selection and fallback events
- Transcription timing and accuracy metrics
- Error details for debugging

## Model Information

### Whisper Model Sizes (faster-whisper)

| Model | Size | VRAM | Speed | Accuracy |
|-------|------|------|-------|----------|
| tiny  | 39MB | ~1GB | Fastest | Good |
| base  | 74MB | ~1GB | Fast | Better |
| small | 244MB | ~2GB | Medium | Better |
| medium| 769MB | ~5GB | Slow | Best |
| large | 1550MB | ~10GB | Slowest | Best |

**Recommendation**: Use `tiny` for development and `base` or `small` for production.

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/asr-fallback`
3. Make your changes
4. Run tests: `pytest -q`
5. Commit with clear messages
6. Push and create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## References

- [faster-whisper](https://github.com/guillaumekln/faster-whisper) - Local ASR implementation
- [OpenAI Whisper API](https://platform.openai.com/docs/guides/speech-to-text) - Cloud ASR service
- [Flask Documentation](https://flask.palletsprojects.com/) - Web framework
- [FFmpeg](https://ffmpeg.org/) - Audio/video processing
- [SRT Format Specification](https://en.wikipedia.org/wiki/SubRip) - Subtitle format details
