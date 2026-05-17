from pydantic import BaseModel
from typing import List


class ToneProfile(BaseModel):
    tone_name: str
    sentence_style: str
    narration_style: str
    humor_level: str
    emotional_intensity: str
    banned_phrases: List[str]
