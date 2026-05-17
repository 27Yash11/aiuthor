import re


# Direct phrase substitutions — applied BEFORE regex pattern removal.
# These replace AI tells with natural alternatives rather than just deleting them.
PHRASE_SUBSTITUTIONS = {
    "delve into":                    "explore",
    "delve deeper into":             "look more closely at",
    "dive into":                     "get into",
    "dive deeper":                   "go further",
    "it's important to note that":   "",
    "it is important to note that":  "",
    "it's worth noting that":        "",
    "it is worth noting that":       "",
    "needless to say":               "",
    "it goes without saying":        "",
    "as we can see":                 "",
    "in today's fast-paced world":   "today",
    "in today's world":              "today",
    "landscape of":                  "world of",
    "underscores the importance of": "shows how important",
    "not only ... but also":         "",   # handled by regex below
}


def apply_substitutions(text: str) -> str:
    """Replace known AI phrases with natural alternatives."""
    for phrase, replacement in PHRASE_SUBSTITUTIONS.items():
        text = re.sub(
            re.escape(phrase),
            replacement,
            text,
            flags=re.IGNORECASE
        )
    return text


def clean_agent_output(text: str) -> str:

    # Step 1 — Direct substitutions (replace, not delete)
    text = apply_substitutions(text)

    # Step 2 — Pattern removal (meta-leakage, fillers, markdown)
    patterns = [
        # Meta-analysis headers
        r"Here is the verified chapter text:?",
        r"Verified Chapter Text:?",
        r"Changes Made:?",
        r"Verification Notes:?",
        r"Recommendations:?",
        r"Fact Registry Verification:?",
        r"The revised chapter text:?",
        r"Revised Chapter:?",
        r"Here is the revised chapter:?",
        r"Here is the edited chapter:?",
        r"Here is the humanized chapter:?",
        r"Here is the final chapter:?",

        # Truncated / partial leakage
        r"Here'?s the\b[^.]*\.?",
        r"Below is the\b[^.]*\.?",
        r"The following is the\b[^.]*\.?",

        # LLM warmup fillers
        r"Certainly!?",
        r"Sure!?",
        r"Of course!?",
        r"Absolutely!?",
        r"Great!?",
        r"No problem!?",

        # Bold markdown artifacts
        r"\*\*.*?\*\*",

        # Mechanical symmetry patterns
        r"not only\b.{0,80}?\bbut also\b",
    ]

    cleaned = text
    for pattern in patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE | re.DOTALL)

    # Step 3 — Collapse excessive blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    # Step 4 — Strip leading punctuation artifacts (": ", "- " at line starts)
    cleaned = re.sub(r"^\s*[:\-,]+\s*", "", cleaned, flags=re.MULTILINE)

    # Step 5 — Collapse double spaces
    cleaned = re.sub(r"  +", " ", cleaned)

    return cleaned.strip()
