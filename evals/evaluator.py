from utils.ai_tells import AI_TELLS

from utils.memory import (
    get_callbacks
)


REQUIRED_SECTIONS = [
    # Front matter
    "Dedication",
    "Table of Contents",
    "Foreword",
    "Preface",
    "Acknowledgments",
    "Introduction",
    # Back matter
    "Afterword",
    "Glossary",
    "References",
    "About the Author",
    "Back Cover",
]


def evaluate_structure(
    book_text: str
):

    results = {}

    for section in REQUIRED_SECTIONS:

        results[section] = (
            section in book_text
        )

    return results


def evaluate_ai_tells(
    text: str
):

    found = []

    lower_text = text.lower()

    for phrase in AI_TELLS:

        if phrase.lower() in lower_text:

            found.append(phrase)

    return {
        "count": len(found),
        "phrases": found
    }


def evaluate_tone_fidelity(
    text: str,
    tone_name: str
):

    tone_keywords = {

        "Conversational": [
            "you",
            "your",
            "we"
        ],

        "Academic": [
            "therefore",
            "analysis",
            "evidence"
        ],

        "Motivational": [
            "can",
            "growth",
            "possible"
        ],

        "Witty": [
            "funny",
            "oddly",
            "ironically"
        ]
    }

    keywords = tone_keywords.get(
        tone_name,
        []
    )

    matches = 0

    lower_text = text.lower()

    for word in keywords:

        if word in lower_text:

            matches += 1

    score = (
        matches / len(keywords)
        if keywords else 0
    )

    return {
        "tone": tone_name,
        "score": round(score, 2)
    }


def evaluate_callback_usage(
    chapter_text: str
):

    callbacks = get_callbacks()

    matched = []

    lower_text = chapter_text.lower()

    for callback in callbacks:

        phrase = callback.get(
            "callback_text",
            ""
        )

        if phrase.lower() in lower_text:

            matched.append(phrase)

    return {
        "matched_callbacks":
            matched,

        "count":
            len(matched)
    }


def evaluate_fact_coverage(
    chapter_text: str,
    fact_registry: list
):

    matched = []

    lower_text = chapter_text.lower()

    for fact in fact_registry:

        claim = fact.get("claim", "").lower()

        important_words = [
            word
            for word in claim.split()
            if len(word) > 4
        ]

        overlap = sum(
            1
            for word in important_words
            if word in lower_text
        )

        if overlap >= 2:

            matched.append(claim)

    return {
        "matched_facts": matched,
        "coverage_count": len(matched)
    }


def run_full_evaluation(
    book_text: str,
    tone_name: str,
    fact_registry: list,
    chapters: list = None,
    run_llm_judge: bool = True
):
    structure  = evaluate_structure(book_text)
    ai_tells   = evaluate_ai_tells(book_text)
    tone       = evaluate_tone_fidelity(book_text, tone_name)
    callbacks  = evaluate_callback_usage(book_text)
    facts      = evaluate_fact_coverage(book_text, fact_registry)

    result = {
        "structure":      structure,
        "ai_tells":       ai_tells,
        "tone_fidelity":  tone,
        "callback_usage": callbacks,
        "fact_coverage":  facts,
    }

    # LLM-as-judge — run on chapter sample if chapters provided
    if run_llm_judge and chapters:
        try:
            from evals.llm_judge import run_judge_on_book
            print("  Running LLM-as-judge evaluation...")
            judge_result = run_judge_on_book(chapters, tone_name, sample_size=3)
            result["llm_judge"] = judge_result
        except Exception as e:
            result["llm_judge"] = {"error": str(e)}
    elif run_llm_judge:
        # Fallback: run single call on first 2000 chars of book text
        try:
            from evals.llm_judge import run_llm_judge as _judge
            judge_result = _judge(book_text[:2000], tone_name)
            result["llm_judge"] = judge_result
        except Exception as e:
            result["llm_judge"] = {"error": str(e)}

    return result
