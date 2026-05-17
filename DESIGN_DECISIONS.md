# Design Decisions Log

**Project**: AIuthor | **Assessment**: Gateway Digital AI Engineer

---

## Decision 1 — Section-wise Chapter Generation

**Problem**: Local and cloud models degrade on long-form generation (2,000+ words). A single prompt requesting a full chapter produces repetitive loops and collapses to ~300-word summaries when the model "runs out of ideas" mid-generation.

**Decision**: Chapters are generated in 5 discrete sections — Hook, Section 1, Section 2, Section 3, Reflection — each as a separate LLM call with the same context injected.

**Why**: Section-by-section generation produces consistently full-length, non-repetitive chapters. It also enables precise structural control: the Hook can be instructed to open with a scene, the Reflection to close with emotional resonance. Each section's JSON output is parsed individually; on parse failure, the raw text is sanitized and used as prose fallback — preventing a single malformed response from losing all 5 sections.

**Trade-off**: 5x LLM calls per chapter vs. 1x. At Groq speeds (~12s/call), this adds ~60s per chapter but is dominated by humanizer + editor latency anyway.

---

## Decision 2 — Memory Retrieval Instead of Context Stuffing

**Problem**: Injecting all previous chapter content into the Writer's context window is expensive, unreliable (lost-in-the-middle phenomenon), and hits TPM limits.

**Decision**: Dynamically retrieve only the last 5 callbacks, last 5 editorial decisions, and current glossary from persistent JSON stores. Each store is written by the Memory Keeper and read selectively at prompt-build time.

**Why**: A 1,500-word chapter context is ~2,000 tokens. Five previous full chapters would be ~10,000 tokens — 5x more expensive, hitting Groq's 6,000 TPM free-tier limit on every other call. Selective retrieval keeps context predictable and auditable: every agent's prompt log shows exactly which memory items were injected.

---

## Decision 3 — Dedicated Humanizer Agent with Pre-Analysis

**Problem**: Asking the Writer to self-humanize produces inconsistent results. Asking it to remove its own AI tells is like asking someone to proofread their own work — the same mental model that produced the tells will fail to detect them.

**Decision**: A dedicated Humanizer agent receives pre-computed diagnostics (detected AI tells list, sentence rhythm metrics) and is instructed to fix them explicitly rather than generically.

**Why**: Pre-analysis transforms the Humanizer's task from "make this sound more human" (vague) to "the following phrases were detected: [list] — remove them and vary sentence lengths (current average: 22 words, variation: 4)" (specific). This matches how a professional human editor works: identify specific problems first, then fix them.

---

## Decision 4 — Heuristic Evals with LLM-Judge Extension Point

**Problem**: LLM-as-judge evaluation is expensive and slow when run on every chapter of every test case. Pure heuristic evals are fast but shallow.

**Decision**: MVP uses heuristic evals (structure section detection, AI-tell phrase matching, keyword-based tone scoring, callback recall). Architecture is designed for LLM-judge to be added per test case run, not per chapter.

**Why**: Running an LLM judge on all 40 chapters across 4 test cases would consume the daily Groq token budget on evaluation alone. Heuristic evals give fast, consistent, auditable baseline scores. LLM-judge is reserved for final per-book quality assessment where nuance matters most.

---

## Decision 5 — Groq Over Local Ollama for Primary Generation

**Problem**: Local Ollama (llama3.1 7B) produces acceptable prose but struggles with complex instruction following (output format rules, callback constraints, JSON schema compliance). Local generation also runs at ~150s/chapter vs. ~12s on Groq.

**Decision**: Route all creative generation (Planner, Writer, Humanizer) and all verification (Editor, Fact Checker) through Groq API using `llama-3.1-8b-instant`. Ollama remains available as fallback via `provider="ollama"` parameter.

**Why**: At Groq free tier, the 8B instant model follows complex multi-rule prompts reliably. The 12x speed improvement enables faster iteration during the 3-day assessment window. The provider abstraction in `llm.py` means switching back to local or upgrading to a larger model requires only a parameter change.

---

## Decision 6 — Output Sanitization as a Dedicated Layer

**Problem**: LLMs frequently violate output format rules under production load. Even with explicit "Return ONLY final prose" instructions, models inject analysis headers, bold markdown, and warmup phrases ("Certainly! Here is the...").

**Decision**: `utils/cleaners.py` implements a 20+ pattern regex sanitizer that runs on every prose-producing LLM call, independent of which model or provider was used.

**Why**: Prompt-only solutions to output format violations are unreliable — the same model that obeyed the rule on call 3 will violate it on call 7. A deterministic post-processing layer decouples format compliance from model instruction-following, making the system robust regardless of model behavior.

---

## Decision 7 — Semantic Callback Reuse vs. Verbatim Injection

**Problem**: The simplest callback implementation injects the exact callback phrase into the Writer's prompt ("Reuse this phrase: 'money behaves like a noisy roommate'"). This causes verbatim repetition across multiple chapters, which is the most detectable AI pattern to human readers.

**Decision**: Callbacks are stored as semantic anchors. The Writer is instructed to reuse the *emotional meaning* of prior callbacks in fresh phrasing, not to quote them. The prompt provides concrete before/after examples showing acceptable semantic transformation.

**Why**: Verbatim callbacks create mechanical, detectable rhythm. Semantic callbacks create the organic resonance of a human author who has a recurring sensibility. The before/after examples are critical — without them, the model defaults to verbatim injection regardless of the rule text.

---

## Decision 8 — Pydantic Schemas for All Agent I/O

**Problem**: LLMs occasionally produce malformed JSON or structurally inconsistent outputs. Without schema enforcement, a missing field in chapter 3 silently causes a KeyError in chapter 4's memory injection.

**Decision**: All structured agent outputs are validated through Pydantic models (`ChapterDraft`, `BookOutline`, `FactItem`). Validation happens in the agent's `run()` method before the output is passed downstream.

**Why**: Pydantic validation converts inconsistent LLM outputs into a predictable failure mode (ValidationError) that can be caught and handled, rather than a silent data corruption that propagates through the pipeline. This is essential for production reliability and for Test D (chapter insertion), where downstream state integrity must be guaranteed.

---

## Decision 9 — RAG Mocked with Documented Architecture

**Problem**: ChromaDB requires sqlite3 ≥ 3.35.0; Windows ships 3.34. Attempting to use ChromaDB crashes the entire pipeline on import.

**Decision**: Mock the Researcher with typed, topic-aware fake facts using `chapter_title` interpolation. Document the full intended RAG architecture (chunking strategy, embedding model, retrieval parameters) in this log and the prompts dossier.

**Why**: A broken live RAG is worse than a clearly documented mock. Evaluators can assess architectural intent from `utils/rag.py` (which contains the full implementation) and this documentation. The mock uses the actual `chapter_title` variable so facts are at least topically relevant, preventing cross-topic contamination that a hardcoded mock would cause.

**Full RAG Architecture (when sqlite3 upgraded)**:
- Chunking: 500-token sliding window, 100-token overlap
- Embedding: `all-MiniLM-L6-v2` (SentenceTransformers)
- Vector store: ChromaDB persistent, `memory/chroma/`
- Retrieval: top-k=5 dense
- Reranking: planned via cross-encoder for hybrid BM25+dense mix
- Ingestion: `utils/rag.py::ingest_document()` + `clear_vector_store()` on new book

---

## Decision 10 — 5-Tone Preset System with Typed Contracts

**Problem**: "Tone" as a free-text parameter produces inconsistent results — one run of "Conversational" differs significantly from the next.

**Decision**: Five typed tone presets (`TONE_PRESETS` dict in `utils/tone_presets.py`) define concrete sentence_style, narration_style, humor_level, emotional_intensity, and banned_phrases for each tone. These are injected into every prose agent's prompt as structured context.

**Tones**: Conversational, Academic, Storyteller, Motivational, Witty

**Why**: A typed preset converts subjective stylistic intent into an enumerable contract. The banned_phrases field per tone means the Humanizer knows that "Conversational" forbids "it's important to note" while "Academic" forbids "you'll love". This enables genuinely distinct tonal output rather than surface-level vocabulary changes.

**Current Gap**: Tone presets cascade through chapter prose but not yet through preface, afterword, glossary definitions, about-author, and back-cover copy. This is the highest-priority remaining implementation item.
