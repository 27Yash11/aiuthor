from utils.llm import generate_completion
from utils.prompt_loader import load_prompt
from utils.cleaners import clean_agent_output
from utils.tone_presets import TONE_PRESETS


class MatterAgent:
    """
    Generates all front-matter and back-matter sections with full tone cascade.
    A single agent handles all section types via a section_type parameter,
    keeping the tone contract identical across every surface of the book.
    """

    # Sections this agent handles
    SECTION_TYPES = [
        "epigraph",
        "foreword",
        "preface",
        "acknowledgments",
        "introduction",
        "afterword",
        "back_cover_copy",
        "about_the_author",
    ]

    def __init__(self):
        self.prompt_template = load_prompt("matter_agent.md")

    def build_prompt(
        self,
        section_type: str,
        book_title: str,
        book_subtitle: str,
        tone_name: str,
        book_summary: str,
        chapter_titles: list,
        target_audience: str,
    ) -> str:

        tone_profile = TONE_PRESETS.get(tone_name, TONE_PRESETS["Conversational"])

        prompt = f"""
{self.prompt_template}

SECTION TO GENERATE: {section_type}

BOOK TITLE: {book_title}
BOOK SUBTITLE: {book_subtitle}
TONE: {tone_name}

TONE PROFILE:
- Sentence style: {tone_profile['sentence_style']}
- Narration style: {tone_profile['narration_style']}
- Humor level: {tone_profile['humor_level']}
- Emotional intensity: {tone_profile['emotional_intensity']}
- Banned phrases: {', '.join(tone_profile['banned_phrases']) if tone_profile['banned_phrases'] else 'none'}

BOOK SUMMARY:
{book_summary}

CHAPTER TITLES:
{chr(10).join(f"- {t}" for t in chapter_titles)}

TARGET AUDIENCE: {target_audience}

Now write the {section_type.replace('_', ' ')} section in the {tone_name} tone.
Return ONLY the prose text — no headings, no labels, no preamble.
"""
        return prompt

    def generate(
        self,
        section_type: str,
        book_title: str,
        book_subtitle: str,
        tone_name: str,
        book_summary: str,
        chapter_titles: list,
        target_audience: str,
        temperature: float = 0.75,
    ) -> str:

        if section_type not in self.SECTION_TYPES:
            raise ValueError(
                f"Unknown section_type '{section_type}'. "
                f"Must be one of: {self.SECTION_TYPES}"
            )

        prompt = self.build_prompt(
            section_type=section_type,
            book_title=book_title,
            book_subtitle=book_subtitle,
            tone_name=tone_name,
            book_summary=book_summary,
            chapter_titles=chapter_titles,
            target_audience=target_audience,
        )

        # Academic sections use lower temp for precision; creative sections use higher
        if tone_name == "Academic":
            temperature = 0.5
        elif tone_name in ("Witty", "Storyteller"):
            temperature = 0.85

        response = generate_completion(
            agent_name="matter_agent",
            prompt=prompt,
            temperature=temperature,
            provider="groq",
            model="llama-3.1-8b-instant",
        )

        return clean_agent_output(response)
