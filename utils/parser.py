import json
import re


def parse_json_response(response: str):

    try:
        return json.loads(response)

    except:

        json_match = re.search(
            r'\{.*\}',
            response,
            re.DOTALL
        )

        if json_match:

            try:
                return json.loads(
                    json_match.group()
                )

            except Exception as e:
                raise ValueError(
                    f"JSON extraction failed: {e}"
                )

        raise ValueError(
            "No valid JSON found."
        )
