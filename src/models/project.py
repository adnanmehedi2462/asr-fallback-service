"""
Project models for the audio transcription service
"""

from enum import Enum
from datetime import datetime
from dataclasses import dataclass
from typing import Optional

class ProjectStatus(Enum):
    """Project status enumeration"""
    CREATED = "created"
    MEDIA_UPLOADED = "media_uploaded"
    PROCESSING = "processing"
    MEDIA_SRT_CREATED = "media_srt_created"
    ERROR = "error"

@dataclass
class ProjectInstance:
    """Project instance data model"""
    id: str
    name: str
    status: ProjectStatus
    created_at: datetime
    media_file: Optional[str] = None
    srt_file: Optional[str] = None
    error_message: Optional[str] = None
    
    def to_dict(self):
        """Convert project instance to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'media_file': self.media_file,
            'srt_file': self.srt_file,
            'error_message': self.error_message
        }
