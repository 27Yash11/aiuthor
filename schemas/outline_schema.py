from pydantic import BaseModel
from typing import List, Union, Dict, Any


class ChapterOutline(BaseModel):
    chapter_number: int
    title: str
    goal: str
    summary: str
    callback_opportunities: List[Union[str, Dict[str, Any]]]


class BookOutline(BaseModel):
    title: str
    subtitle: str
    tone: str
    target_audience: str
    chapters: List[ChapterOutline]
