# AIuthor — Architecture

**Assessment**: Gateway Digital AI Engineer | **Version**: 1.0

---

## Agent Topology Diagram

```mermaid
graph TD
    UB([User Brief\ntopic · tone · audience · length]) --> PL

    subgraph ORCHESTRATOR [main.py / test runners — Sequential DAG]

        PL[Planner Agent\nllama-3.1-8b-instant · T=0.7\nOutputs: BookOutline JSON]
        RS[Researcher Agent\nMock / ChromaDB RAG\nOutputs: List of FactItem]
        WR[Writer Agent\nllama-3.1-8b-instant · T=0.8\nSection-by-section · 5 calls/chapter]
        HU[Humanizer Agent\nllama-3.1-8b-instant · T=0.8\nAI-tell removal · rhythm variation]
        ED[Editor Agent\nllama-3.1-8b-instant · T=0.5\nFlow optimization · callback preservation]
        FC[Fact-Checker Agent\nllama-3.1-8b-instant · T=0.2\nHallucination control · citation softening]
        MK[Memory Keeper\nPure Python · no LLM\nWrites to 5 JSON stores]
        MA[Matter Agent\nllama-3.1-8b-instant · T=0.75\nTone-cascaded front and back matter]
        AS[Assembler\npython-docx · no LLM\nDOCX + PDF output]

        PL -->|BookOutline| RS
        RS -->|List of FactItem| WR
        WR -->|ChapterDraft prose| HU
        HU -->|Humanized text| ED
        ED -->|Edited text| FC
        FC -->|Verified text| MK
        FC -->|Verified text| AS
        MK -->|Callback index\nGlossary\nDecision log| WR
        PL -->|Chapter titles\nBook summary| MA
        MA -->|8 tone-aware sections| AS
    end

    subgraph MEMORY [Memory Stores — memory/*.json]
        CB[(callback_index.json)]
        GL[(glossary.json)]
        DL[(decision_log.json)]
        TP[(tone_profiles.json)]
        CH[(character_bible.json)]
    end

    subgraph TRACES [Observability — traces/*.jsonl]
        AT[(agent_trace.jsonl)]
        PL2[(prompt_logs.jsonl)]
        MI[(memory_io.jsonl)]
        TU[(token_usage.jsonl)]
    end

    MK --> CB
    MK --> GL
    MK --> DL
    MK --> TP
    MK --> CH
    WR -.->|Reads last-5| CB
    WR -.->|Reads last-5| DL
    WR -.->|Reads all| GL
    WR -.->|Reads all| TP
    WR -.->|Reads all| CH

    AS --> OUT([outputs/\nDOCX + PDF\nEval report])
    FC --> EV[Evaluator\nHeuristic + LLM-judge]
    EV --> OUT

    style ORCHESTRATOR fill:#1a1a2e,stroke:#4a90d9,color:#fff
    style MEMORY fill:#16213e,stroke:#4a90d9,color:#fff
    style TRACES fill:#0f3460,stroke:#4a90d9,color:#fff
```

---

## One-Page Architecture Summary

### Orchestration Pattern
**Sequential DAG** (Directed Acyclic Graph). A single `main.py` orchestrator invokes agents in a fixed dependency order. Each agent exposes a typed `.run()` or `.generate()` method. There is no pub/sub, no event queue, no shared mutable state between agents — all cross-agent state flows through the Memory Keeper's typed JSON stores.

### Agent Communication Contracts
Every agent's input and output is typed via Pydantic schemas:

| Contract | Schema | Used by |
|---|---|---|
| Book outline | `BookOutline` | Planner → main loop |
| Chapter facts | `List[FactItem]` | Researcher → Writer, Fact-Checker |
| Chapter content | `ChapterDraft` | Writer → Humanizer |
| Callback record | `CallbackItem` | Memory Keeper → stores |

### Memory Architecture
Five persistent JSON stores, all managed through `utils/memory.py` accessor functions. No agent reads/writes memory files directly.

| Store | Write pattern | Read pattern |
|---|---|---|
| `callback_index.json` | Append after each chapter | Last-5 injected into Writer prompt |
| `glossary.json` | Deduplicated merge | Full list injected into Writer prompt |
| `decision_log.json` | Append after each chapter | Last-5 injected into Writer prompt |
| `tone_profiles.json` | Write-once at book init | Read by all 4 prose agents |
| `character_bible.json` | Append per character | Full bible injected (Storyteller tone only) |

All stores are reset at the start of every run via `reset_memory()` to prevent cross-book contamination.

### Data Flow
```
User Brief
  → Planner: produces BookOutline (chapter list, titles, summaries, callbacks)
  → For each chapter:
      → Researcher: produces List[FactItem] from RAG (mocked)
      → Writer: 5 LLM calls → ChapterDraft (prose + callbacks + glossary)
      → Humanizer: 1 LLM call → AI-tell-free, rhythm-varied prose
      → Editor: 1 LLM call → Tightened, flow-optimized prose
      → Fact-Checker: 1 LLM call → Hallucination-controlled prose
      → Memory Keeper: writes callbacks, glossary, decisions to JSON stores
  → Matter Agent: 8 LLM calls → tone-cascaded front/back matter sections
  → Assembler: DOCX rendered section by section
  → Evaluator: heuristic + LLM-judge scores
  → PDF Export: docx2pdf conversion
  → Trace export: agent_trace + prompt_log + memory_io + token_usage bundled
```

### Failure Paths

| Failure | Detection | Recovery |
|---|---|---|
| LLM JSON parse error | try/except in `parse_json_response()` | Fall back to raw cleaned text as prose |
| Groq rate limit (HTTP 429) | `"429" in str(e)` | Exponential backoff: 15s → 30s → 60s → 120s |
| ChromaDB sqlite3 crash | ImportError / RuntimeError on import | try/except guard in main.py; no-op clear_vector_store() |
| Writer returns dict callbacks | isinstance check in `run()` | Normalize to string via key extraction |
| File lock on DOCX save | PermissionError | Increment output filename (v2, v3) |
| Missing chapter cache (Test D) | os.path.exists() check | Re-generate chapters from outline before inserting |

### Model Strategy & Routing

All generation routed through **Groq API** (`llama-3.1-8b-instant`) for speed:
- Free tier: ~6,000 TPM on 8B model
- Rate limit handling: exponential backoff (4 attempts max)
- Fallback: Ollama local (`llama3.1`) via `provider="ollama"` parameter

Temperature routing by agent role:
- **Creative generation** (Writer, Humanizer, Matter): 0.75–0.85
- **Structural correction** (Editor): 0.5
- **Verification** (Fact-Checker): 0.2
- **Planning** (Planner): 0.7

### Context-Window Management
Rather than stuffing all previous content into each prompt, the Writer retrieves only:
- Last **5 callbacks** from `callback_index.json`
- Last **5 decisions** from `decision_log.json`
- **Full glossary** (deduplicated, grows across chapters)
- **Full tone profile** (single object)
- **Full character bible** (Storyteller mode only)

This keeps every Writer prompt under ~4,000 tokens regardless of book length.

### RAG Architecture (Designed, Mocked in MVP)
- **Chunking**: 500-token sliding window, 100-token overlap
- **Embedding**: `all-MiniLM-L6-v2` (SentenceTransformers, 384-dim)
- **Vector store**: ChromaDB persistent local collection
- **Retrieval**: top-k=5 dense similarity
- **Planned upgrade**: BM25 + dense hybrid with cross-encoder reranking
- **Current status**: Guarded by try/except due to `sqlite3 < 3.35.0` on Windows host
