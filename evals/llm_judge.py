"""
LLM-as-Judge evaluator.

Sends a chapter + rubric to an LLM and returns a structured score.
Used for nuanced quality assessment that heuristics cannot capture.

Usage:
    from evals.llm_judge import run_llm_judge
    result = run_llm_judge(chapter_text, tone_name="Conversational")
"""

import json
from utils.llm import generate_completion
from utils.parser import parse_json_response


JUDGE_RUBRIC = """
You are an expert book editor and literary critic evaluating a book chapter.
Score the chapter on the following 5 dimensions.

Return ONLY valid JSON with this exact schema:
{
  "human_authenticity": {
    "score": 1-5,
    "justification": "one sentence"
  },
  "tonal_consistency": {
    "score": 1-5,
    "justification": "one sentence"
  },
  "narrative_flow": {
    "score": 1-5,
    "justification": "one sentence"
  },
  "humanization_quality": {
    "score": 1-5,
    "justification": "one sentence"
  },
  "ai_tell_absence": {
    "score": 1-5,
    "justification": "one sentence"
  },
  "overall": {
    "score": 1-5,
    "summary": "two sentences max"
  }
}

SCORING GUIDE:
5 = exceptional — indistinguishable from a skilled human author
4 = strong — clearly readable, minor mechanical moments
3 = acceptable — serviceable but detectable AI patterns remain
2 = weak — frequently mechanical, repetitive, or tonally inconsistent
1 = poor — clearly AI-generated, unreadable in places

DIMENSION DEFINITIONS:
- human_authenticity: Does this read like a human wrote it? Or does it feel assembled?
- tonal_consistency: Does the tone stay consistent with the declared preset throughout?
- narrative_flow: Do paragraphs connect naturally? Does it build rather than repeat?
- humanization_quality: Are AI tells absent? Is sentence rhythm varied? Are hooks engaging?
- ai_tell_absence: No "delve into", "it's important to note", "landscape of", mechanical triads?
"""


def run_llm_judge(
    chapter_text: str,
    tone_name: str,
    chapter_title: str = "",
    model: str = "llama-3.1-8b-instant",
    provider: str = "groq"
) -> dict:
    """
    Run LLM-as-judge evaluation on a single chapter.

    Returns:
        dict with scores 1-5 for each dimension and an overall summary
    """
    title_line = f"CHAPTER TITLE: {chapter_title}\n" if chapter_title else ""

    prompt = f"""
{JUDGE_RUBRIC}

{title_line}DECLARED TONE: {tone_name}

CHAPTER TEXT (first 2000 characters evaluated):
{chapter_text[:2000]}

Evaluate the above chapter and return ONLY the JSON score object.
"""

    try:
        response = generate_completion(
            agent_name="llm_judge",
            prompt=prompt,
            model=model,
            temperature=0.1,   # Very low — judge should be deterministic
            provider=provider
        )
        result = parse_json_response(response)
        result["tone_evaluated"] = tone_name
        result["chapter_title"]  = chapter_title
        return result

    except Exception as e:
        return {
            "error": str(e),
            "tone_evaluated": tone_name,
            "chapter_title": chapter_title,
            "human_authenticity": {"score": None, "justification": "Parse error"},
            "overall": {"score": None, "summary": f"Judge failed: {e}"}
        }


def run_judge_on_book(
    chapters: list,
    tone_name: str,
    sample_size: int = 3
) -> dict:
    """
    Run LLM judge on a sample of chapters (not all — cost control).

    Args:
        chapters:    List of {"title": str, "content": str} dicts
        tone_name:   Active tone preset name
        sample_size: Number of chapters to judge (default: first, middle, last)

    Returns:
        dict with per-chapter scores and aggregate summary
    """
    if not chapters:
        return {"error": "No chapters provided"}

    # Pick first, middle, and last chapter for representative sampling
    indices = [0]
    if len(chapters) > 2:
        indices.append(len(chapters) // 2)
    if len(chapters) > 1:
        indices.append(len(chapters) - 1)
    indices = sorted(set(indices))[:sample_size]

    results = []
    for idx in indices:
        ch = chapters[idx]
        print(f"  Judging Ch.{idx + 1}: '{ch.get('title', '')}'...")
        score = run_llm_judge(
            chapter_text=ch.get("content", ""),
            tone_name=tone_name,
            chapter_title=ch.get("title", "")
        )
        results.append(score)

    # Compute aggregate where scores are available
    valid_scores = [
        r["overall"]["score"]
        for r in results
        if r.get("overall", {}).get("score") is not None
    ]
    aggregate_score = round(sum(valid_scores) / len(valid_scores), 2) if valid_scores else None

    return {
        "tone": tone_name,
        "chapters_judged": len(results),
        "aggregate_overall_score": aggregate_score,
        "chapter_results": results
    }


# ── Preference pair capture ──────────────────────────────────────────────────
def save_preference_pair(
    rejected: str,
    chosen: str,
    tone_name: str,
    chapter_title: str = "",
    output_path: str = "traces/preference_pairs.jsonl"
):
    """
    Save a preference pair (rejected=raw Writer output, chosen=Humanizer output)
    for future DPO fine-tuning.
    """
    import json
    from datetime import datetime

    record = {
        "timestamp":     datetime.utcnow().isoformat(),
        "tone":          tone_name,
        "chapter_title": chapter_title,
        "rejected":      rejected[:1500],   # Truncate to avoid huge files
        "chosen":        chosen[:1500],
        "signal":        "humanizer_improvement"
    }

    with open(output_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
