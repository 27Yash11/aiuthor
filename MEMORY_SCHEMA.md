# Memory Schema Documentation

**Project**: AIuthor | **Assessment**: Gateway Digital AI Engineer

---

## Overview

AIuthor uses 5 persistent JSON-file memory stores. All stores live in `memory/`. Each store is managed exclusively through typed functions in `utils/memory.py`. No agent accesses memory files directly — they call `get_*()` and `add_*()` functions, which handle file I/O, deduplication, and audit logging.

Memory is **reset at the start of every book run** via `reset_memory()` to prevent cross-book contamination.

---

## Store 1 — Callback Index

**File**: `memory/callback_index.json`  
**Managed by**: `add_callback()`, `get_callbacks()`, `get_recent_callbacks(limit=5)`  
**Written by**: Memory Keeper (after every chapter)  
**Read by**: Writer Agent (last 5 callbacks injected into prompt)

### Schema
```json
[
  {
    "callback_id": "cb_0",
    "callback_text": "finances have a way of demanding your attention at the worst possible moments"
  }
]
```

### Example Record
```json
{
  "callback_id": "cb_3",
  "callback_text": "switching costs — every context switch costs you more than the time it takes"
}
```

### Access Pattern
- **Write**: Append-only. Memory Keeper extracts `callbacks_used` from ChapterDraft and appends each as a new record.
- **Read**: Writer calls `get_recent_callbacks(limit=5)` — only the most recent 5 are injected to keep context bounded.
- **Deduplication**: None at write time (callbacks may repeat if Writer reuses them across chapters — this is expected behavior, captured as signal in evals).

### Normalization Note
The Writer agent normalizes callback items that arrive as dicts (`{"callback_id": ..., "callback_text": ...}`) to plain strings before Pydantic validation, since `ChapterDraft.callbacks_used` is typed `List[str]`.

---

## Store 2 — Glossary

**File**: `memory/glossary.json`  
**Managed by**: `add_glossary_terms()`, `get_glossary()`  
**Written by**: Memory Keeper (after every chapter)  
**Read by**: Writer Agent (full glossary injected into prompt), Assembler (renders back matter)

### Schema
```json
[
  {
    "term": "string",
    "definition": "string"
  }
]
```

### Example Records
```json
[
  {
    "term": "compound interest",
    "definition": "Interest calculated on both the initial principal and accumulated interest from prior periods."
  },
  {
    "term": "switching costs",
    "definition": "The cognitive penalty incurred each time attention shifts between tasks, measured in recovery time."
  }
]
```

### Access Pattern
- **Write**: `add_glossary_terms()` merges incoming terms into a `term → record` dict, deduplicating by term key. If the same term arrives from two chapters, the later definition overwrites the earlier (assumed to be more refined).
- **Read**: Full glossary injected into Writer prompt so the agent avoids re-defining terms already established. Assembler renders all terms in the Glossary back-matter section as `Term: Definition` paragraphs.

---

## Store 3 — Decision Log

**File**: `memory/decision_log.json`  
**Managed by**: `add_decision()`, `get_recent_decisions(limit=5)`  
**Written by**: Memory Keeper (on book init and after significant editorial choices)  
**Read by**: Writer Agent (last 5 decisions injected into prompt)

### Schema
```json
[
  {
    "decision": "string",
    "chapter": "int (optional)"
  }
]
```

### Example Records
```json
[
  {"decision": "Maintain conversational tone throughout — use second-person 'you'"},
  {"decision": "Avoid financial jargon without immediate plain-language definition", "chapter": 2},
  {"decision": "The protagonist Maya is introduced in Ch.1 — reference her in callbacks", "chapter": 1}
]
```

### Access Pattern
- **Write**: Append-only. Initialized at book start with core editorial decisions from the user brief.
- **Read**: Last 5 decisions injected into Writer prompt to maintain editorial consistency across chapters.

---

## Store 4 — Tone Profile

**File**: `memory/tone_profiles.json`  
**Managed by**: `save_tone_profile()`, `get_tone_profile()`  
**Written by**: Memory Keeper (once, on book initialization)  
**Read by**: Writer, Humanizer, Editor, Fact Checker

### Schema
```json
{
  "tone_name": "string",
  "sentence_style": "string",
  "narration_style": "string",
  "humor_level": "none | light | moderate | high",
  "emotional_intensity": "low | medium | high",
  "banned_phrases": ["string"]
}
```

### Example Records

**Conversational**:
```json
{
  "tone_name": "Conversational",
  "sentence_style": "warm and direct",
  "narration_style": "second-person",
  "humor_level": "light",
  "emotional_intensity": "medium",
  "banned_phrases": ["it's important to note", "delve into", "landscape of", "in today's fast-paced world"]
}
```

**Academic**:
```json
{
  "tone_name": "Academic",
  "sentence_style": "formal and analytical",
  "narration_style": "third-person",
  "humor_level": "none",
  "emotional_intensity": "low",
  "banned_phrases": ["super exciting", "you'll love", "game-changer"]
}
```

**Storyteller**:
```json
{
  "tone_name": "Storyteller",
  "sentence_style": "immersive and descriptive",
  "narration_style": "narrative",
  "humor_level": "moderate",
  "emotional_intensity": "high",
  "banned_phrases": []
}
```

### Access Pattern
- **Write**: Single write at book initialization. Overwrites any previous profile (one active tone per book).
- **Read**: All 4 prose agents read the full tone profile dict and inject it into their prompts.

---

## Store 5 — Character Bible

**File**: `memory/character_bible.json`  
**Managed by**: `add_character()`, `get_characters()`  
**Written by**: Memory Keeper (when Planner or Writer introduces a named character)  
**Read by**: Writer Agent (full character bible injected for Storyteller tone books)

### Schema
```json
[
  {
    "name": "string",
    "role": "string",
    "traits": ["string"],
    "introduced_chapter": "int",
    "physical_description": "string (optional)",
    "arc_notes": "string (optional)"
  }
]
```

### Example Records (Test B — Novella)
```json
[
  {
    "name": "Maya",
    "role": "protagonist",
    "traits": ["determined", "financially anxious", "quietly observant"],
    "introduced_chapter": 1,
    "physical_description": "Late 20s, carries a worn notebook everywhere",
    "arc_notes": "Starts avoidant about money; ends with agency and a plan"
  },
  {
    "name": "Daniel",
    "role": "mentor / antagonist foil",
    "traits": ["pragmatic", "occasionally condescending", "unexpectedly generous"],
    "introduced_chapter": 1,
    "arc_notes": "Challenges Maya's avoidance; their relationship is the emotional spine of the book"
  }
]
```

### Access Pattern
- **Write**: Append-only per character. Characters are seeded by the Planner in Storyteller mode.
- **Read**: Full character bible injected into Writer prompt for every chapter in a Storyteller-tone book, ensuring character voice and arc remain consistent.

---

## Memory I/O Audit Log

All memory read/write operations are logged to `traces/memory_io.jsonl` via `utils/logger.py::log_memory_io()`.

### Log Record Schema
```json
{
  "timestamp": "ISO8601",
  "operation": "read | write | reset",
  "memory_type": "callback | glossary | decision_log | tone_profile | character_bible | all",
  "payload": {}
}
```

### Example Records
```json
{"timestamp": "2026-05-17T14:01:09Z", "operation": "read", "memory_type": "callback", "payload": {"count": 0}}
{"timestamp": "2026-05-17T14:02:35Z", "operation": "write", "memory_type": "glossary", "payload": {"terms_added": [{"term": "deep work", "definition": "..."}]}}
{"timestamp": "2026-05-17T14:00:12Z", "operation": "reset", "memory_type": "all", "payload": {"cleared_paths": ["memory/callback_index.json", "memory/glossary.json", "memory/decision_log.json", "memory/tone_profiles.json", "memory/character_bible.json"]}}
```

---

## Chapter Insertion Self-Heal Design (Test D)

When a new chapter is inserted between existing chapters N and N+1:

1. **TOC repair**: Re-run the Assembler with the updated `generated_chapters` list — TOC is regenerated from the list order.
2. **Callback re-indexing**: Re-run Memory Keeper on all chapters in order. `reset_memory()` first, then replay `update_after_chapter()` for each chapter in the new sequence.
3. **Glossary repair**: Automatic — `add_glossary_terms()` deduplicates by term key, so replaying produces a correct merged glossary.
4. **Chapter number repair**: `ChapterDraft.chapter_number` is updated in the outline before Writer is called for the inserted chapter.

This repair sequence is implemented in `insert_chapter.py` (Test D script).
