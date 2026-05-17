from schemas.fact_schema import FactItem

# from utils.rag import (
#     retrieve_relevant_chunks
# )


class ResearchAgent:

    def __init__(self):
        # Mocked for now to bypass sqlite3 issue
        pass

    def run(
        self,
        chapter_title: str,
        chapter_summary: str
    ):

        # MOCKED RESPONSE
        return [
            {
                "fact_id": "mock_1",
                "claim": f"Deep research into '{chapter_title}' reveals core principles that shape lasting behaviour change.",
                "source": "Mock Research Database",
                "confidence": 0.95
            },
            {
                "fact_id": "mock_2",
                "claim": f"Leading practitioners recommend building deliberate habits around {chapter_title} for compounding gains over time.",
                "source": "Mock Expert Panel",
                "confidence": 0.9
            }
        ]
