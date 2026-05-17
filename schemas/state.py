from typing import List, Dict, Any, Optional
from typing_extensions import TypedDict


class BookState(TypedDict):
    user_brief: Dict[str, Any]

    outline: Dict[str, Any]

    chapters: List[Dict[str, Any]]

    current_chapter: int

    current_chapter_data: Dict[str, Any]

    research_data: Dict[str, Any]

    chapter_draft: Dict[str, Any]

    humanized_chapter: str

    edited_chapter: str

    verified_chapter: str

    fact_registry: List[Dict[str, Any]]

    callback_index: List[Dict[str, Any]]

    glossary_terms: List[str]

    decision_log: List[Dict[str, Any]]

    tone_profile: Dict[str, Any]

    traces: List[Dict[str, Any]]

    token_usage: List[Dict[str, Any]]

    final_docx_path: Optional[str]

    final_pdf_path: Optional[str]