from utils.llm import generate_completion

from utils.prompt_loader import (
    load_prompt
)

from utils.memory import (
    get_recent_callbacks,
    get_glossary,
    get_tone_profile,
    get_recent_decisions,
    get_characters
)

from utils.parser import (
    parse_json_response
)

from utils.cleaners import (
    clean_agent_output
)

from schemas.chapter_schema import (
    ChapterDraft
)


class WriterAgent:

    def __init__(self):

        self.prompt_template = load_prompt(
            "writer.md"
        )

    def build_prompt(
        self,
        chapter_outline: dict,
        facts: list,
        section_name: str
    ):

        callbacks = get_recent_callbacks()
        glossary  = get_glossary()
        tone_profile = get_tone_profile()
        decisions = get_recent_decisions()
        characters = get_characters()  # empty for non-Storyteller books

        char_block = ""
        if characters:
            char_block = f"\nCHARACTER BIBLE:\n{characters}\n"

        prompt = f"""
{self.prompt_template}

SECTION TYPE:
{section_name}

CHAPTER OUTLINE:
{chapter_outline}

FACTS:
{facts}

CALLBACK MEMORY:
{callbacks}

GLOSSARY TERMS:
{glossary}

TONE PROFILE:
{tone_profile}

EDITORIAL DECISIONS:
{decisions}{char_block}
"""

        return prompt


    def generate_section(
        self,
        chapter_outline: dict,
        facts: list,
        section_name: str
    ):

        prompt = self.build_prompt(
            chapter_outline,
            facts,
            section_name
        )

        response = generate_completion(
            agent_name="writer_agent",
            prompt=prompt,
            temperature=0.8,
            provider="groq",
            model="llama-3.1-8b-instant"
        )

        return response


    def run(
        self,
        chapter_outline: dict,
        facts: list,
        sections: list = None
    ):
        # Default: full 5-section structure for best prose quality
        # Pass sections=["Opening", "Body", "Closing"] for faster 3-call mode
        if sections is None:
            sections = ["Hook", "Section 1", "Section 2", "Section 3", "Reflection"]

        generated_sections = []
        callbacks_used = []
        glossary_terms = []

        for section in sections:

            raw_response = self.generate_section(
                chapter_outline,
                facts,
                section
            )

            try:
                parsed = parse_json_response(raw_response)
                
                # Extract clean prose content
                sec_content = parsed.get("content", "").strip()
                if sec_content:
                    generated_sections.append(sec_content)
                
                # Extract callbacks — normalize dicts to strings
                sec_callbacks = parsed.get("callbacks_used", [])
                if isinstance(sec_callbacks, list):
                    for cb in sec_callbacks:
                        # Coerce dict callbacks (e.g. {callback_id, callback_text}) to string
                        if isinstance(cb, dict):
                            cb = (
                                cb.get("callback_text")
                                or cb.get("text")
                                or cb.get("phrase")
                                or str(cb)
                            )
                        if cb and cb not in callbacks_used:
                            callbacks_used.append(str(cb))
                            
                # Extract glossary terms
                sec_glossary = parsed.get("glossary_terms", [])
                if isinstance(sec_glossary, list):
                    for gt in sec_glossary:
                        if isinstance(gt, dict) and gt.get("term"):
                            if not any(isinstance(item, dict) and item.get("term") == gt["term"] for item in glossary_terms):
                                glossary_terms.append(gt)
                        elif isinstance(gt, str) and gt:
                            if not any((isinstance(item, dict) and item.get("term") == gt) or item == gt for item in glossary_terms):
                                glossary_terms.append({"term": gt, "definition": ""})
                                
            except Exception as e:
                print(f"Failed to parse JSON response for section {section}: {e}")
                # Fallback: clean the agent output and use it as raw prose
                cleaned_fallback = clean_agent_output(raw_response)
                generated_sections.append(cleaned_fallback)

        full_content = "\n\n".join(
            generated_sections
        )

        chapter_data = {
            "chapter_number":
                chapter_outline[
                    "chapter_number"
                ],

            "title":
                chapter_outline[
                    "title"
                ],

            "content":
                full_content,

            "callbacks_used": callbacks_used,

            "glossary_terms": glossary_terms
        }

        validated = ChapterDraft(
            **chapter_data
        )

        return validated.dict()

