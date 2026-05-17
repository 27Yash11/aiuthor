from utils.llm import generate_completion

from utils.prompt_loader import (
    load_prompt
)

from utils.cleaners import (
    clean_agent_output
)


class FactCheckerAgent:

    def __init__(self):

        self.prompt_template = load_prompt(
            "fact_checker.md"
        )

    def build_prompt(
        self,
        chapter_text: str,
        fact_registry: list
    ):

        prompt = f"""
{self.prompt_template}

FACT REGISTRY:
{fact_registry}

CHAPTER TEXT:
{chapter_text}
"""

        return prompt

    def run(
        self,
        chapter_text: str,
        fact_registry: list
    ):

        prompt = self.build_prompt(
            chapter_text,
            fact_registry
        )

        response = generate_completion(
            agent_name="fact_checker_agent",
            prompt=prompt,
            temperature=0.2,
            provider="groq",
            model="llama-3.1-8b-instant"
        )

        response = clean_agent_output(
            response
        )

        return response
