# AIuthor

**AI-powered multi-agent book generation system**  
Gateway Digital · AI Engineer Assessment Submission

---

## Quickstart (One Command)

```bash
# 1. Clone & install
pip install -r requirements.txt

# 2. Set your Groq API key
cp .env.example .env
# Edit .env → GROQ_API_KEY=your_key_here

# 3. Run any test case
python main.py             # Deep Work sample book (5 chapters)
python run_test_a.py       # Test A: 10-chapter Personal Finance, Conversational
python run_test_b.py       # Test B: 5-chapter Novella, Storyteller, 2 characters
python run_test_c.py       # Test C: Chapter 3 regenerated in 3 tones
python insert_chapter.py   # Test D: Chapter insertion with TOC/callback/glossary self-heal

# 4. View cost ledger
python summarize_costs.py

# 5. Convert all DOCX outputs to PDF
python -c "from utils.pdf_export import export_all_outputs_to_pdf; export_all_outputs_to_pdf()"
```

**Output files** → `outputs/`  
**Traces + logs** → `traces/`

---

## Agent Pipeline

```
Planner → Researcher → Writer → Humanizer → Editor → Fact-Checker → Memory Keeper → Assembler
```

| Agent | Role | Model | Temp |
|---|---|---|---|
| Planner | Book outline + chapter architecture | llama-3.1-8b-instant | 0.7 |
| Researcher | Grounded fact retrieval (RAG) | Mock / ChromaDB | — |
| Writer | Section-by-section prose generation | llama-3.1-8b-instant | 0.8 |
| Humanizer | AI-tell removal + rhythm variation | llama-3.1-8b-instant | 0.8 |
| Editor | Flow optimization + callback preservation | llama-3.1-8b-instant | 0.5 |
| Fact Checker | Hallucination control + citation softening | llama-3.1-8b-instant | 0.2 |
| Memory Keeper | Callback index + glossary + character bible | Pure Python | — |
| Matter Agent | Tone-cascaded front/back matter generation | llama-3.1-8b-instant | 0.75 |
| Assembler | DOCX + PDF assembly | python-docx / docx2pdf | — |

---

## Book Structure

**Front Matter**: Half-title · Title page · Copyright (ISBN placeholder + CIP block) · Epigraph · Dedication · TOC · Foreword · Preface · Acknowledgments · Introduction

**Body**: Chapters with Hook → Section 1 → Section 2 → Section 3 → Reflection structure

**Back Matter**: Afterword · Appendix · Glossary · References · About the Author · Back-Cover Copy

---

## Tone Presets

`Conversational` · `Academic` · `Storyteller` · `Motivational` · `Witty`

Tone cascades through **every surface** — chapter prose, preface, afterword, glossary definitions, about-the-author, and back-cover copy.

---

## Memory System

| Store | File | Access Pattern |
|---|---|---|
| Callback Index | `memory/callback_index.json` | Append-write / read last-5 |
| Glossary | `memory/glossary.json` | Deduplicated merge |
| Decision Log | `memory/decision_log.json` | Append-write / read last-5 |
| Tone Profile | `memory/tone_profiles.json` | Write-once / read-all |
| Character Bible | `memory/character_bible.json` | Append-write / read-all |

All stores are **reset at the start of every book run** via `reset_memory()` to prevent cross-book contamination.

---

## Observability

Every run produces in `traces/`:

| File | Contents |
|---|---|
| `agent_trace.jsonl` | Agent name · status · latency |
| `prompt_logs.jsonl` | Full prompt text per call |
| `memory_io.jsonl` | Memory read/write operations |
| `token_usage.jsonl` | Tokens in/out · estimated cost per call |

Run `python summarize_costs.py` for a formatted cost summary table.

---

## Deliverables Index

| Deliverable | Location |
|---|---|
| Prompts Dossier | `PROMPTS_DOSSIER.md` |
| Architecture doc | `DESIGN_DECISIONS.md` |
| Memory schema | `MEMORY_SCHEMA.md` |
| Evals report | `EVALS_REPORT.md` |
| Sample books | `outputs/*.docx` / `outputs/*.pdf` |
| Trace bundles | `traces/` |

---

## Tech Stack

- **LLM**: Groq API (`llama-3.1-8b-instant`) · Ollama fallback (local `llama3.1`)
- **Vector DB**: ChromaDB + SentenceTransformers `all-MiniLM-L6-v2` *(mocked on Windows/sqlite3 < 3.35.0)*
- **Document**: `python-docx` + `docx2pdf`
- **Schemas**: Pydantic v1
- **Logging**: Custom JSONL append logger

---

## Known Environment Constraint

ChromaDB requires `sqlite3 >= 3.35.0`. Windows ships with 3.34. The RAG module (`utils/rag.py`) is fully implemented but guarded with a `try/except` in `main.py`. The Researcher Agent uses typed mock facts (topic-aware via `chapter_title`) while this constraint exists. See `DESIGN_DECISIONS.md` Decision 9 for the full intended RAG architecture.
