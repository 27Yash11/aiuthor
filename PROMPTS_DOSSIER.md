# AIuthor — Prompts Dossier

**Version**: 1.0 | **Submission**: Gateway Digital AI Engineer Assessment

---

## Orchestration Overview

AIuthor uses a **sequential DAG orchestrator-worker pattern**. A single `main.py` orchestrator calls agents in a fixed dependency order. Each agent exposes a typed `.run()` method with explicit input/output contracts enforced by Pydantic schemas. There is no shared mutable state between agents — all cross-chapter state flows through persistent JSON memory stores read/written by the Memory Keeper.

```
Planner → Researcher → Writer → Humanizer → Editor → Fact-Checker → Memory Keeper → Assembler
```

**Coordination contracts**:
- Planner outputs `BookOutline` (JSON) → consumed by main loop
- Researcher outputs `List[FactItem]` → consumed by Writer + Fact Checker
- Writer outputs `ChapterDraft` (JSON) → consumed by Humanizer
- Humanizer outputs plain text → consumed by Editor
- Editor outputs plain text → consumed by Fact Checker
- Fact Checker outputs plain text → consumed by Assembler + Memory Keeper
- Memory Keeper reads/writes 5 persistent JSON stores between chapters

---

## Agent 1 — Planner Agent

**File**: `agents/planner.py` | **Prompt**: `prompts/planner.md`  
**Model**: `llama-3.1-8b-instant` via Groq | **Temperature**: 0.7

### Purpose
Converts the user brief into a fully structured, chapter-by-chapter book blueprint. This agent is the only agent that sees the raw user brief. All downstream agents work from the outline it produces.

### Inputs
```json
{
  "topic": "string",
  "target_audience": "string",
  "tone": "Conversational | Academic | Storyteller | Motivational | Witty",
  "genre": "string",
  "chapter_count": "int",
  "chapter_length": "int (words)"
}
```

### Outputs — `BookOutline` schema
```json
{
  "title": "string",
  "subtitle": "string",
  "tone": "string",
  "target_audience": "string",
  "chapters": [
    {
      "chapter_number": 1,
      "title": "string (emotionally evocative, not generic)",
      "goal": "string",
      "summary": "string",
      "callback_opportunities": ["string"]
    }
  ]
}
```

### Full Prompt Text
See `prompts/planner.md`. Key enforced rules:
- **TITLE STYLE RULE**: Titles must be emotionally evocative and authored. WEAK: "Understanding Distraction". STRONG: "Why Your Brain Is Lying to You About Multitasking". Litmus test: if the title could appear in a Wikipedia section or listicle, rewrite it.
- **CRITICAL OUTPUT RULE**: Return ONLY raw JSON. No markdown, no ```json wrapper, no preamble.
- **MEMORY AWARENESS**: Planner must seed explicit `callback_opportunities` per chapter so the Writer and Humanizer have narrative threads to develop.

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| Generic chapter titles | LLM defaults to instructional headings | Title Style Rule with STRONG/WEAK examples in prompt |
| Markdown-wrapped JSON output | LLM adds ` ```json ` fences | Critical Output Rule + `parse_json_response()` strips fences |
| Disconnected chapters | No arc planning | Prompt requires logical progression and callback seeding |
| Extra prose before JSON | LLM warmup text | Cleaner strips `Certainly!`, `Sure!`, `Here's the` prefixes |

### Why This Prompt
The Planner is the only agent that shapes the entire book's architecture. A weak planner produces weak chapters regardless of how good the Writer is. We explicitly instruct it to create callback opportunities because downstream agents cannot invent these retroactively — they can only reuse what the Planner seeded.

---

## Agent 2 — Research Agent

**File**: `agents/researcher.py` | **Prompt**: `prompts/researcher.md`  
**Model**: Mock (ChromaDB RAG mocked pending sqlite3 ≥ 3.35.0 upgrade on this environment) | **Temperature**: N/A

### Purpose
Retrieves and structures grounded factual evidence for each chapter. Decouples knowledge acquisition from prose generation to minimize hallucination.

### Inputs
```python
chapter_title: str
chapter_summary: str
# + RAG chunks from ChromaDB (when live)
```

### Outputs — `List[FactItem]`
```json
[
  {
    "fact_id": "string",
    "claim": "string (grounded assertion)",
    "source": "string",
    "confidence": 0.0
  }
]
```

### Full Prompt Text
See `prompts/researcher.md`. Key rules:
- **NO NARRATIVE PROSE**: Return only structured JSON facts, never paragraphs
- **NO UNSUPPORTED CLAIMS**: Only assert what is present in retrieved chunks
- **CONFIDENCE SCORING**: Uncertain claims must be labeled with confidence < 0.7

### RAG Architecture (Design Intent)
- **Chunking**: 500-token sliding window, 100-token overlap
- **Embedding model**: `all-MiniLM-L6-v2` (SentenceTransformers)
- **Vector store**: ChromaDB persistent local store
- **Retrieval**: top-k=5 dense retrieval
- **Current status**: Mocked on Windows due to sqlite3 < 3.35.0. `utils/rag.py` contains the full implementation; `researcher.py` bypasses it with typed mock facts that use the actual `chapter_title` variable.

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| ChromaDB import crash | Windows sqlite3 3.34 < required 3.35 | try/except guard in main.py; no-op clear_vector_store() |
| Cross-book fact contamination | Old embeddings in persistent ChromaDB | `clear_vector_store()` called at top of main.py each run |
| Mock facts reference wrong topic | Hardcoded "personal finance" strings | Mock now uses `chapter_title` variable dynamically |

### Why This Prompt
Separating retrieval from generation is the single most effective hallucination-control technique available without fine-tuning. The Researcher produces a typed fact registry that the Fact Checker later validates against — creating a closed verification loop.

---

## Agent 3 — Writer Agent

**File**: `agents/writer.py` | **Prompt**: `prompts/writer.md`  
**Model**: `llama-3.1-8b-instant` via Groq | **Temperature**: 0.8

### Purpose
Generates the core chapter prose, section by section (Hook → Section 1 → Section 2 → Section 3 → Reflection). Each section is generated as a separate LLM call with the same context, preventing longform drift.

### Inputs
```python
chapter_outline: dict   # from Planner
facts: List[FactItem]   # from Researcher
# + memory context: recent callbacks, glossary, tone profile, recent decisions
```

### Outputs — `ChapterDraft` schema (per section, aggregated)
```json
{
  "chapter_number": 1,
  "title": "string",
  "content": "string (prose)",
  "callbacks_used": ["string"],
  "glossary_terms": [{"term": "string", "definition": "string"}]
}
```

### Section-by-Section Generation Pattern
Writer calls `generate_section()` 5 times (Hook, Section 1, Section 2, Section 3, Reflection). Each call returns a JSON object with `content`, `callbacks_used`, and `glossary_terms`. The orchestration layer in `run()` parses these, aggregates callbacks/glossary, and joins prose with `\n\n`. On JSON parse failure (invalid control characters from Groq), the raw text is cleaned with `clean_agent_output()` and used as prose fallback.

### Full Prompt Rules (from `prompts/writer.md`)
- **CALLBACK RULES — SEMANTIC REUSE**: Reuse the emotional meaning of prior callbacks without repeating exact wording. Example: "money behaves like a noisy roommate" → "finances have a way of demanding your attention at the worst possible moments"
- **AUTHORITY PHRASE LIMIT**: "Many experts suggest", "Research indicates", "Studies show" — each at most ONCE per chapter
- **OPENING VARIETY RULE**: No two chapters open with the same rhetorical structure
- **HUMAN DETAIL RULE**: Include micro-moments — "That moment when your paycheck lands and disappears two days later?" — throughout prose, not just openings
- **AUTHORIAL VOICE RULE**: Write like a thoughtful author, not an educational content website
- **ENDING RULE**: End chapters with emotional resonance, not summary. No "In conclusion..." endings
- **BANNED PHRASES**: "It's important to remember", "The key is", "In today's fast-paced world", "It goes without saying"

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| JSON with invalid control chars | Groq returns newlines inside JSON strings | try/except parse → fallback to raw clean text |
| Callbacks as dicts not strings | LLM returns `{"callback_id": ..., "callback_text": ...}` | Normalizer in `run()` extracts string from dict |
| Chapter collapses to 300 words | Humanizer receives raw JSON string, not prose | Section-by-section extraction introduced to fix this |
| Meta-text leakage | LLM ignores output rules | `cleaners.py` strips 20+ patterns post-generation |
| Verbatim callback repetition | Model injects exact phrase rather than semantic echo | Semantic reuse rule with concrete before/after examples |

### Why This Prompt
Temperature 0.8 balances creative prose with coherence. Section-by-section generation prevents the longform drift that collapses 1,500-word chapters into 300-word summaries when a single long prompt is used. Memory context injection (callbacks, glossary, tone) at prompt time — not context-stuffing — keeps token usage predictable.

---

## Agent 4 — Humanizer Agent

**File**: `agents/humanizer.py` | **Prompt**: `prompts/humanizer.md`  
**Model**: `llama-3.1-8b-instant` via Groq | **Temperature**: 0.8

### Purpose
Transforms AI-generated prose into writing that feels human. Receives pre-analysis diagnostics (detected AI tells + sentence rhythm analysis) so it knows exactly what to fix rather than guessing.

### Inputs
```python
raw_text: str               # Writer output
tone_profile: dict          # Active tone preset
detected_ai_tells: list     # Pre-computed by detect_ai_tells()
rhythm_analysis: dict       # avg_length, variation from analyze_sentence_rhythm()
```

### AI-Tell Detection (Pre-Analysis)
`utils/humanizer.py` scans for `AI_TELLS` list before the LLM call and passes detected phrases explicitly to the prompt. Current AI_TELLS list (`utils/ai_tells.py`):
```python
AI_TELLS = [
    "it's important to note",
    "delve into",
    "landscape of",
    "in today's fast-paced world",
    "not only",
    "but also",
    "underscores the importance",
]
```

### Rhythm Analysis
`analyze_sentence_rhythm()` computes average sentence length and length variation. High average + low variation = robotic cadence. This is passed to the prompt so the Humanizer knows to inject short punchy sentences between long analytical ones.

### Full Prompt Rules (from `prompts/humanizer.md`)
- Remove all detected AI tells explicitly listed in the prompt
- Vary paragraph length — no two adjacent paragraphs the same length
- Vary sentence cadence — mix short punchy sentences with longer analytical ones
- Inject subtle emotional texture without melodrama
- Preserve all factual meaning and chapter structure
- Preserve tone fidelity — Conversational must stay Conversational, etc.

### Output Sanitization
`clean_agent_output()` runs on Humanizer output before it reaches the Editor, stripping meta-analysis headers like "Here is the humanized chapter:" and bold markdown artifacts.

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| Over-humanization (purple prose) | High temperature + emotional injection | Explicit anti-failure rules: no melodrama, no exaggerated metaphors |
| Tonal drift | Rewrites in different register | Tone profile injected into prompt; Editor checks consistency |
| Meta-text in output | LLM prefixes with "Here is the humanized version:" | cleaners.py strips all known prefixes |

### Why This Prompt
Without pre-computed diagnostics, the Humanizer would make generic improvements. By explicitly listing detected AI tells in the prompt ("The following phrases were detected: [list]"), we give the model a specific checklist rather than a vague directive.

---

## Agent 5 — Editor Agent

**File**: `agents/editor.py` | **Prompt**: `prompts/editor.md`  
**Model**: `llama-3.1-8b-instant` via Groq | **Temperature**: 0.5

### Purpose
Polishes pacing, eliminates looping prose, preserves callbacks, and ensures the chapter reads as a tight, well-structured piece. Lower temperature than Writer/Humanizer to prioritize precision over creativity.

### Inputs
```python
chapter_text: str       # Humanizer output
chapter_metadata: dict  # Title, number, goal
tone_profile: dict      # Active tone preset
```

### Full Prompt Rules (from `prompts/editor.md`)
- **FLOW OPTIMIZATION RULE**: Remove repetitive thematic restatements unless they add new insight. Signs of looping: same idea in different words, re-summarizing at paragraph start, closing section with same lesson it opened with
- **CALLBACK PRESERVATION RULE**: Keep callback references; if exact verbatim phrase appears more than once, remove all but the most natural occurrence
- **CRITICAL OUTPUT RULE**: Return ONLY prose. No edit explanations, no bullet points, no analysis headers

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| Returns analysis instead of prose | LLM treats edit task as critique task | Critical Output Rule + cleaners.py post-processing |
| Removes callbacks | Over-aggressive compression | Explicit callback preservation rule |
| Flattens distinctive voice | Over-editing | Rule: "preserve personality" listed before tightening rules |

### Why This Prompt
Temperature 0.5 is deliberate — the Editor should not be generating new ideas, it should be surgically improving existing prose. The Flow Optimization Rule targets the specific "looping" pattern that local models produce during long-form generation, where they re-explain the same concept 2-3 times in slightly different words.

---

## Agent 6 — Fact Checker Agent

**File**: `agents/fact_checker.py` | **Prompt**: `prompts/fact_checker.md`  
**Model**: `llama-3.1-8b-instant` via Groq | **Temperature**: 0.2

### Purpose
Final verification pass. Cross-references prose against the fact registry. Softens unsupported certainty. Detects fabricated references. Does not aggressively rewrite — only intervenes on factual risk.

### Inputs
```python
chapter_text: str       # Editor output
fact_registry: list     # FactItems from Researcher
```

### Abstention & Citation-or-Soften Rule
If a claim cannot be verified against the fact registry:
- **Fabricated citations** (e.g. "Smith et al. 2019 found...") → removed entirely
- **Unverifiable certainty** ("Studies prove...") → softened ("Some research suggests...")
- **Unverifiable statistics** ("87% of people...") → replaced with hedged approximations or removed

### Full Prompt Rules (from `prompts/fact_checker.md`)
- Verify claims against provided fact registry only
- Do NOT rewrite entire sections
- Preserve tone and readability
- Return ONLY verified prose (Critical Output Rule applies)

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| Fabricated references pass through | Fact registry is mocked → no real grounding | Documented as known limitation; design log notes full RAG would close this |
| Aggressive rewriting | LLM over-corrects | Explicit constraint: "do not rewrite entire prose unnecessarily" |
| Returns analysis headers | LLM treats verify task as critique | Critical Output Rule + cleaners.py |

### Why This Prompt
Temperature 0.2 is the lowest in the pipeline. The Fact Checker must be conservative and precise — not creative. The citation-or-soften rule is more nuanced than simple deletion: it preserves the communicative intent of a claim while removing unverifiable certainty.

---

## Agent 7 — Memory Keeper Agent

**File**: `agents/memory_keeper.py` | **No LLM call** (pure orchestration logic)

### Purpose
Maintains narrative and factual continuity across chapters by persisting structured state to 5 JSON memory stores. Called after every chapter completes.

### Memory Stores & Schemas

**`memory/callback_index.json`**
```json
[{"callback_id": "cb_0", "callback_text": "finances have a way of demanding your attention"}]
```
Pattern: Append-only. Read by Writer (last 5) to enable semantic callback reuse.

**`memory/glossary.json`**
```json
[{"term": "compound interest", "definition": "Interest calculated on both principal and accumulated interest."}]
```
Pattern: Deduplicated by term key. Writer extracts terms; Memory Keeper merges and deduplicates.

**`memory/decision_log.json`**
```json
[{"decision": "Maintain conversational tone throughout", "chapter": 1}]
```
Pattern: Append-only. Read by Writer (last 5) to maintain editorial consistency.

**`memory/tone_profiles.json`**
```json
{"tone_name": "Conversational", "sentence_style": "warm and direct", "narration_style": "second-person"}
```
Pattern: Written once at book init. Read by all prose agents.

**`memory/character_bible.json`**
```json
[{"name": "Maya", "role": "protagonist", "traits": ["determined", "financially anxious"], "introduced_chapter": 1}]
```
Pattern: Append-only. Used in Storyteller tone for character continuity.

### `reset_memory()` Function
Called at the start of every run. Wipes all 5 stores to `[]`. Prevents cross-book contamination (e.g., finance book callbacks bleeding into a Deep Work book).

### Why No LLM Call
The Memory Keeper is pure orchestration logic — it reads structured data from agent outputs (already parsed by the Writer) and writes them to typed JSON files. Adding an LLM here would introduce non-determinism into what should be a deterministic state-management operation.

---

## Agent 8 — Book Assembler

**File**: `assembler/book_assembler.py` | **No LLM call** (python-docx rendering)

### Purpose
Assembles all generated content into a publication-ready DOCX with proper front matter, chapter body, and back matter. Each section is rendered as a native Word paragraph (not a single block with embedded newlines).

### Front Matter Sequence
`add_half_title()` → `add_title_page()` → `add_copyright_page()` → `add_dedication()` → `add_table_of_contents()`

### Chapter Rendering
`add_chapter()` strips any duplicate title line the LLM baked into content (prevents double-heading bug), then splits content on `\n` and adds each non-empty line as a native `document.add_paragraph()` call.

### Back Matter Sequence
`add_glossary()` → `add_references()` → `add_about_author()`

### Known Failure Modes
| Failure | Root Cause | Mitigation |
|---|---|---|
| PermissionError on save | DOCX file open in Word | Output filename incremented (v2, v3...) |
| Duplicate chapter title | LLM bakes title into first line of content | Title-stripping logic in `add_chapter()` before paragraph render |
| Glossary renders empty | Dict schema mismatch | `add_glossary()` handles both `str` and `{"term":..., "definition":...}` dict formats |

---

## Output Sanitization Layer (`utils/cleaners.py`)

Applied after every LLM call that produces prose (Humanizer, Editor, Fact Checker).

### Patterns Stripped
```
Meta-analysis headers:    "Here is the verified chapter text:", "Verified Chapter Text:", 
                          "Changes Made:", "Verification Notes:", "Recommendations:",
                          "Fact Registry Verification:", "The revised chapter text:",
                          "Revised Chapter:", "Here is the revised/edited/humanized/final chapter:"

Truncated leakage:        "Here's the [anything].", "Below is the [anything].",
                          "The following is the [anything]."

Conversational fillers:   "Certainly!", "Sure!", "Of course!", "Absolutely!", 
                          "Great!", "No problem!"

Markdown artifacts:       **bold text**

Post-removal cleanup:     Leading ": " or "- " artifacts stripped line-by-line
                          3+ consecutive blank lines collapsed to 2
```

---

## Model Strategy & Routing

| Agent | Provider | Model | Temp | Rationale |
|---|---|---|---|---|
| Planner | Groq | llama-3.1-8b-instant | 0.7 | Structured JSON output; needs creativity for titles but precision for schema |
| Researcher | Mock | N/A | N/A | RAG mocked; full impl uses embedding model + ChromaDB |
| Writer | Groq | llama-3.1-8b-instant | 0.8 | Highest creativity; section-by-section prevents drift |
| Humanizer | Groq | llama-3.1-8b-instant | 0.8 | Creative rewriting; needs latitude for rhythm variation |
| Editor | Groq | llama-3.1-8b-instant | 0.5 | Surgical correction; lower temp = more conservative edits |
| Fact Checker | Groq | llama-3.1-8b-instant | 0.2 | Verification; minimal creativity, maximum precision |
| Memory Keeper | None | N/A | N/A | Pure Python orchestration |
| Assembler | None | N/A | N/A | python-docx rendering |

**Rate Limit Resilience**: 5-attempt exponential backoff with 15-second sleep on HTTP 429 (Groq TPM limit).  
**Fallback**: Ollama local (llama3.1) available as secondary provider via `provider="ollama"`.

---

## Prompt Iteration History

### Writer Agent — Callback Rule Evolution
- **v1**: "Reuse prior callbacks naturally" → caused verbatim phrase repetition across chapters
- **v2**: "Subtly reference ONE prior metaphor" → improved but still mechanically injected exact strings
- **v3 (current)**: Full SEMANTIC REUSE RULE with concrete before/after examples — "The reader should feel the echo, not hear it"

### Output Format — Meta-Leakage Discovery
- **v1**: No output sanitization → chapters contained "**Verified Chapter Text**", "Changes Made:" headers
- **v2**: Basic cleaners (8 patterns) → caught most headers but missed "Here's the", "Certainly!"
- **v3 (current)**: 20+ patterns including truncated leakage, LLM warmup fillers, post-removal punctuation cleanup

### Planner — Title Quality Evolution
- **v1**: No title rule → produced "Managing Debt", "Maintaining Focus Over Time"
- **v2**: Single-line rule with 2 examples → modest improvement
- **v3 (current)**: Full TITLE STYLE RULE with STRONG/WEAK table and litmus test → produced "What Silence Sounds Like When You Finally Find It"

### Writer — Authority Phrase Over-Use
- **v1**: No constraint → "Many experts suggest" appeared 4-6 times per chapter
- **v2**: "Use sparingly, at most once per chapter" → appeared 2-3 times
- **v3 (current)**: BANNED PHRASES section + AUTHORITY PHRASE LIMIT (once per chapter maximum) → approaching zero occurrences
