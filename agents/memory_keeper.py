from utils.memory import (
    add_callback,
    add_glossary_terms,
    add_decision,
    save_tone_profile
)


class MemoryKeeperAgent:

    def update_after_chapter(
        self,
        chapter_data: dict
    ):

        glossary_terms = chapter_data.get(
            "glossary_terms",
            []
        )

        add_glossary_terms(
            glossary_terms
        )

        callbacks = chapter_data.get(
            "callbacks_used",
            []
        )

        for idx, callback in enumerate(callbacks):

            add_callback(
                {
                    "callback_id": f"cb_{idx}",
                    "callback_text": callback
                }
            )

    def initialize_book_memory(
        self,
        tone_profile: dict,
        decisions: list
    ):

        save_tone_profile(
            tone_profile
        )

        for decision in decisions:

            add_decision(
                decision
            )
