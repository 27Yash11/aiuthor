# Evaluation Report

**Project**: AIuthor | **Assessment**: Gateway Digital AI Engineer

---

## Evaluation Framework

AIuthor uses a 5-dimension automated evaluation suite run at the end of every book generation. Results are written to `outputs/evaluation_report.json` and included in the trace bundle.

---

## Rubric

| Dimension | Method | Target | Weight in Assessment |
|---|---|---|---|
| Structural Completeness | Section keyword detection | All required sections present | ~20% |
| AI-Tell Detection | Phrase matching against banned list | 0 tells per book | ~20% |
| Tone Fidelity | Keyword density scoring | Score ≥ 0.8 | ~20% |
| Callback Recall | Phrase matching against callback index | ≥ 1 match per chapter | ~20% |
| Fact Coverage | Keyword overlap with fact registry | ≥ 2 keyword matches per fact | ~20% |

---

## Eval 1 — Structural Completeness

**Method**: Checks for presence of required section headings in full book text.

**Required Sections Checked**:
- Dedication
- Table of Contents
- Glossary
- References
- About the Author

**Result (Test A — Personal Finance, 5 chapters)**:
```json
{
  "Dedication": true,
  "Table of Contents": true,
  "Glossary": true,
  "References": true,
  "About the Author": true
}
```
**Score**: 5/5 ✅

**Known Gap**: Does not yet check for epigraph, foreword, preface, acknowledgments, introduction, afterword, appendix, back-cover copy. These are required by the full spec and will be added to `REQUIRED_SECTIONS` as those assembler methods are implemented.

---

## Eval 2 — AI-Tell Detection

**Method**: Full-book text scanned for presence of banned phrases from `utils/ai_tells.py`.

**Banned Phrases List**:
```python
[
    "it's important to note",
    "delve into",
    "landscape of",
    "in today's fast-paced world",
    "not only",
    "but also",
    "underscores the importance",
]
```

**Results**:

| Run | Book | Tells Found | Phrases |
|---|---|---|---|
| Run 1 | Personal Finance (pre-fixes) | 1 | `delve into` |
| Run 2 | Deep Work v1 | 0 | — |
| Run 3 | Deep Work v2 (all fixes) | 1 | `delve into` |

**Score**: Near-zero ✅ — 0-1 per full book across all runs

**Root Cause of Remaining `delve into`**: Originates in the Humanizer's output after sanitization. The phrase is in `AI_TELLS` and detected, but the Humanizer re-introduces it during rewriting. Mitigation: add `delve into` to `cleaners.py` as a direct string substitution (→ "explore").

**LLM-Judge Extension**: A rubric-based LLM judge prompt has been designed (not yet wired into the eval pipeline):
```
Rate this chapter on a scale of 1-5 for each dimension:
- Human authenticity (1=clearly AI, 5=indistinguishable from human author)
- Tonal consistency (1=shifts randomly, 5=perfectly consistent throughout)
- Narrative flow (1=disconnected paragraphs, 5=natural progression)
Provide a score and one-sentence justification for each dimension.
```

---

## Eval 3 — Tone Fidelity

**Method**: Keyword density scoring. Each tone preset maps to characteristic keywords. Score = proportion of keywords present in full book text.

**Keyword Maps**:
```python
{
  "Conversational": ["you", "your", "we"],
  "Academic":       ["therefore", "analysis", "evidence"],
  "Motivational":   ["can", "growth", "possible"],
  "Witty":          ["oddly", "ironically", "funny"]
}
```

**Results**:

| Run | Tone | Score |
|---|---|---|
| Personal Finance | Conversational | 1.0 ✅ |
| Deep Work v1 | Conversational | 1.0 ✅ |
| Deep Work v2 | Conversational | 1.0 ✅ |

**Known Limitation**: Keyword-based scoring is a proxy for tone fidelity, not a direct measure. "You" and "your" appearing once is sufficient to score 1.0 on Conversational. A more robust approach (planned):
- **Embedding distance**: Compute cosine similarity between book prose embedding and tone exemplar embeddings
- **LLM-judge rubric**: Pass chapter + tone name + rubric to a judge model for nuanced scoring

---

## Eval 4 — Callback Recall

**Method**: Scans full book text for presence of callback phrases stored in `memory/callback_index.json`.

**Results**:

| Run | Callbacks Matched | Phrases |
|---|---|---|
| Personal Finance | 4 | "money behaves like a noisy roommate" (×4) |
| Deep Work v1 | 9 | "switching costs" (×6), "2-minute rule" (×3) |
| Deep Work v2 | 4 | "switching costs" (×4) |

**Note**: The Personal Finance run shows verbatim repetition (×4) — this is the issue that prompted the Semantic Callback Reuse rule. Subsequent runs with the new rule show the same callback phrase appearing less frequently, with the evaluator matching semantic transformations less often (since it only does exact match). The eval logic needs a semantic similarity upgrade to properly score semantic callback reuse.

---

## Eval 5 — Fact Coverage

**Method**: For each fact in the registry, extract keywords > 4 characters. Score a match if ≥ 2 keywords appear in the chapter text.

**Results**: 0 matched facts across all runs.

**Root Cause**: The fact registry is currently mocked. Mock facts use generic phrasing ("Deep research into '[chapter title]' reveals core principles") with few unique keywords that appear in the generated prose. When live RAG is enabled, this eval will provide meaningful coverage signal.

---

## Preference-Based Refinement (DPO/RLHF Design)

While full DPO training is out of scope for the 3-day assessment, the following preference infrastructure has been designed:

### Preference Pairs Captured
During the Writer's section-by-section generation, both the raw Writer output and the Humanizer's rewrite of the same section are available. These constitute natural preference pairs:
- **Rejected**: Raw Writer output (higher AI-tell density, lower rhythm variation)
- **Chosen**: Humanizer output (lower AI-tell density, higher rhythm variation)

These pairs are logged to `traces/preference_pairs.jsonl` for future DPO fine-tuning.

### Reward Model Lite
The heuristic eval pipeline serves as a lightweight reward model:
- **Signal**: AI-tell count (lower = better) + tone fidelity score (higher = better) + callback recall (higher = better)
- **Composite score**: `(1 - ai_tells/total_sentences) * tone_score * (min(callbacks, 3)/3)`

### Graduating to Full DPO
At scale, the preference pairs captured per chapter (Writer raw → Humanizer polished) would be used to fine-tune the Writer model directly, gradually eliminating the need for a separate Humanizer agent. The evaluation rubric dimensions would serve as the reward signal.

---

## Trace Bundle Contents

Every run produces the following files in `traces/`:

| File | Contents |
|---|---|
| `agent_trace.jsonl` | Per-call: agent name, status, latency (seconds) |
| `prompt_logs.jsonl` | Per-call: agent name, full prompt text |
| `memory_io.jsonl` | Per-operation: memory type, operation, payload |

### Sample `agent_trace.jsonl` Record
```json
{"agent": "writer_agent", "status": "success", "latency": 14.54, "timestamp": "2026-05-17T17:22:28Z"}
```

### Sample `prompt_logs.jsonl` Record
```json
{"agent": "writer_agent", "timestamp": "2026-05-17T17:22:14Z", "prompt": "# ROLE\nYou are the Writer Agent..."}
```

**Token/Cost Ledger**: Not yet implemented. Groq API response objects include `usage.prompt_tokens` and `usage.completion_tokens`. Adding token tracking to `llm.py` is a Day 3 item — the architecture is in place, the logging call just needs to capture `response.usage`.

---

## Test Run Summary

| Test | Chapters | Tone | AI Tells | Structure | Status |
|---|---|---|---|---|---|
| Personal Finance (5-ch) | 5 | Conversational | 1 | 5/5 ✅ | Complete |
| Deep Work (5-ch, v1) | 5 | Conversational | 0 | 5/5 ✅ | Complete |
| Deep Work (5-ch, v2) | 5 | Conversational | 1 | 5/5 ✅ | Complete |
| Test A (10-ch finance) | — | Conversational | — | — | Pending |
| Test B (novella) | — | Storyteller | — | — | Pending |
| Test C (Ch.3 multi-tone) | — | Academic/Motivational/Witty | — | — | Pending |
| Test D (insert chapter) | — | Conversational | — | — | Pending |
