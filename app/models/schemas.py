from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum

class Resolution(str, Enum):
    SD = "480p"
    HD = "720p"
    FHD = "1080p"
    

class VideoGenRequest(BaseModel):
    image_b64: Optional[str] = None
    image_url: Optional[str] = None
    user_prompt: str
    resolution: Resolution = Resolution.SD
    duration: int = Field(default=5, ge=5, le=7, description="Video duration in seconds")


class VideoGenResponse(BaseModel):
    video_url: str
    metadata: dict
    status: str