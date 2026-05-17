from utils.llm import generate_completion

from utils.prompt_loader import (
    load_prompt
)

from utils.humanizer import (
    detect_ai_tells,
    analyze_sentence_rhythm
)

from utils.cleaners import (
    clean_agent_output
)


class HumanizerAgent:

    def __init__(self):

        self.prompt_template = load_prompt(
            "humanizer.md"
        )

    def build_prompt(
        self,
        raw_text: str,
        tone_profile: dict,
        detected_ai_tells: list,
        rhythm_analysis: dict
    ):

        prompt = f"""
{self.prompt_template}

RAW CHAPTER:
{raw_text}

TONE PROFILE:
{tone_profile}

DETECTED AI TELLS:
{detected_ai_tells}

RHYTHM ANALYSIS:
{rhythm_analysis}
"""

        return prompt

    def run(
        self,
        raw_text: str,
        tone_profile: dict
    ):

        ai_tells = detect_ai_tells(
            raw_text
        )

        rhythm_analysis = (
            analyze_sentence_rhythm(
                raw_text
            )
        )

        prompt = self.build_prompt(
            raw_text,
            tone_profile,
            ai_tells,
            rhythm_analysis
        )

        response = generate_completion(
            agent_name="humanizer_agent",
            prompt=prompt,
            temperature=0.8,
            provider="groq",
            model="llama-3.1-8b-instant"
        )

        response = clean_agent_output(
            response
        )

        return response
