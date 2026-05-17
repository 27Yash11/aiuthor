from utils.llm import generate_completion

from utils.prompt_loader import (
    load_prompt
)

from utils.editor import (
    detect_repeated_phrases
)

from utils.cleaners import (
    clean_agent_output
)


class EditorAgent:

    def __init__(self):

        self.prompt_template = load_prompt(
            "editor.md"
        )

    def build_prompt(
        self,
        chapter_text: str,
        chapter_metadata: dict,
        tone_profile: dict,
        repetitions: dict
    ):

        prompt = f"""
{self.prompt_template}

CHAPTER METADATA:
{chapter_metadata}

TONE PROFILE:
{tone_profile}

REPETITION ANALYSIS:
{repetitions}

CHAPTER TEXT:
{chapter_text}
"""

        return prompt

    def run(
        self,
        chapter_text: str,
        chapter_metadata: dict,
        tone_profile: dict
    ):

        repetitions = detect_repeated_phrases(
            chapter_text
        )

        prompt = self.build_prompt(
            chapter_text,
            chapter_metadata,
            tone_profile,
            repetitions
        )

        response = generate_completion(
            agent_name="editor_agent",
            prompt=prompt,
            temperature=0.5,
            provider="groq",
            model="llama-3.1-8b-instant"
        )

        response = clean_agent_output(
            response
        )

        return response
