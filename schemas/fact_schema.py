from pydantic import BaseModel


class FactItem(BaseModel):
    fact_id: str
    claim: str
    source: str
    confidence: float
