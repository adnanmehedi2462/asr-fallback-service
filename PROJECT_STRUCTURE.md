# Project Structure Overview

```
recorde audia/
├── src/                          # Source code
│   ├── app.py                   # Main Flask application
│   ├── models/
│   │   ├── __init__.py         # Models package
│   │   └── project.py          # Project data models
│   └── utils/
│       ├── __init__.py         # Utils package  
│       ├── asr_local.py        # Local ASR with faster-whisper
│       └── video_utils.py      # Video processing & provider switching
│
├── tests/                       # Test suite
│   ├── conftest.py             # Test configuration
│   ├── test_asr_fallback.py    # Unit tests for ASR functionality
│   └── test_integration.py     # Integration tests with Flask client
│
├── config/                     # Configuration files
├── uploads/                    # Uploaded media files (auto-created)
├── outputs/                    # Generated SRT files (auto-created)
│
├── requirements.txt            # Python dependencies
├── dev.env                     # Development environment variables
├── test.env                    # Test environment variables
├── .env                        # Local environment (copy from dev.env)
├── .gitignore                  # Git ignore rules
│
├── setup.sh                    # Development setup script
├── example_usage.py            # Usage example and testing
│
├── README.md                   # Complete documentation
└── PROJECT_STRUCTURE.md        # This file
```

## Quick Start Commands

```bash
# 1. Setup environment
./setup.sh

# 2. Activate virtual environment  
source venv/bin/activate

# 3. Configure your API key (edit .env file)
nano .env  # Add your OPENAI_API_KEY

# 4. Run the application
python src/app.py

# 5. Test the application (in another terminal)
python example_usage.py

# 6. Run tests
pytest -q
```

## Key Features Implemented

✅ **Provider Switch Configuration**
- Environment variable `WHISPER_PROVIDER` (openai|faster-whisper|auto)
- Loaded in `src/app.py` and configurable without code changes

✅ **Local ASR Implementation** 
- `src/utils/asr_local.py` with `transcribe_local()` function
- faster-whisper integration with OpenAI-compatible output format
- Adapter converts faster-whisper results to verbose_json style

✅ **SRT Pipeline Integration**
- Modified `get_whisper_srt()` in `src/utils/video_utils.py`
- Provider switching with fallback logic
- Maintains compatibility with existing callers

✅ **Comprehensive Testing**
- Unit tests in `tests/test_asr_fallback.py`
- Integration tests with Flask test client in `tests/test_integration.py`
- Mock support for faster development

✅ **Documentation & Setup**
- Complete README with provider instructions
- Setup script for easy development environment
- Security notes and deployment guidance

## Provider Configuration Examples

### OpenAI Only
```bash
WHISPER_PROVIDER=openai
OPENAI_API_KEY=your_actual_key_here
```

### Local Only  
```bash
WHISPER_PROVIDER=faster-whisper
WHISPER_MODEL_SIZE=tiny
```

### Auto Fallback (Recommended)
```bash
WHISPER_PROVIDER=auto
OPENAI_API_KEY=your_actual_key_here
WHISPER_MODEL_SIZE=tiny
```

## Testing Scenarios Covered

- ✅ Unit tests for OpenAI format adapter
- ✅ Provider switch configuration
- ✅ Auto fallback when OpenAI fails
- ✅ SRT format generation
- ✅ Flask integration with project workflow
- ✅ File upload and processing pipeline
- ✅ Error handling and edge cases
