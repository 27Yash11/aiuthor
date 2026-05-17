from pydantic import BaseModel


class CallbackItem(BaseModel):
    callback_id: str
    source_chapter: int
    target_chapter: int
    callback_text: str
