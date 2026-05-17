from pydantic import BaseModel
from typing import List, Dict, Any


class ChapterDraft(BaseModel):
    chapter_number: int
    title: str
    content: str
    callbacks_used: List[str]
    glossary_terms: List[Dict[str, Any]]
