from schemas.outline_schema import BookOutline

from utils.llm import generate_completion
from utils.prompt_loader import load_prompt
from utils.parser import parse_json_response


class PlannerAgent:

    def __init__(self):

        self.prompt_template = load_prompt(
            "planner.md"
        )

    def build_prompt(
        self,
        user_brief: dict
    ):

        prompt = f"""
{self.prompt_template}

USER BRIEF:
{user_brief}
"""

        return prompt

    def run(
        self,
        user_brief: dict,
        retries: int = 3
    ):

        prompt = self.build_prompt(
            user_brief
        )

        last_error = None

        for attempt in range(retries):

            try:

                response = generate_completion(
                    agent_name="planner_agent",
                    prompt=prompt,
                    temperature=0.7,
                    provider="groq",
                    model="llama-3.1-8b-instant"
                )

                parsed_response = parse_json_response(
                    response
                )

                validated_outline = BookOutline(
                    **parsed_response
                )

                return validated_outline.dict()

            except Exception as e:

                last_error = e

        raise ValueError(
            f"Planner agent failed after retries: {last_error}"
        )
