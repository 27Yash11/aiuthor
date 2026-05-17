"""
Test C — Regenerate Chapter 3 of Test A in Academic, Motivational, and Witty tones.
"""

import json, os
from agents.planner import PlannerAgent
from agents.researcher import ResearchAgent
from agents.writer import WriterAgent
from agents.humanizer import HumanizerAgent
from agents.editor import EditorAgent
from agents.fact_checker import FactCheckerAgent
from agents.memory_keeper import MemoryKeeperAgent
from assembler.book_assembler import BookAssembler
from evals.evaluator import run_full_evaluation
from evals.export_report import export_evaluation_report
from utils.export_traces import export_trace_bundle
from utils.memory import reset_memory

try:
    from utils.rag import clear_vector_store
except RuntimeError:
    def clear_vector_store(): pass

CHAPTER_INDEX = 2   # 0-indexed → Chapter 3
TARGET_TONES  = ["Academic", "Motivational", "Witty"]
OUTLINE_CACHE = "outputs/test_a_outline.json"

if os.path.exists(OUTLINE_CACHE):
    print("Loading cached Test A outline...")
    with open(OUTLINE_CACHE) as f:
        outline = json.load(f)
else:
    print("Regenerating Test A outline...")
    reset_memory(); clear_vector_store()
    planner = PlannerAgent()
    outline = planner.run(user_brief={
        "topic": "Personal Finance for Beginners",
        "target_audience": "Young adults in their 20s",
        "tone": "Conversational",
        "genre": "Educational / Self-Help",
        "chapter_count": 10,
        "chapter_length": 2500
    })
    os.makedirs("outputs", exist_ok=True)
    with open(OUTLINE_CACHE, "w") as f:
        json.dump(outline, f, indent=2)

chapter_3 = outline["chapters"][CHAPTER_INDEX]
print(f"Chapter: '{chapter_3['title']}'")

facts = ResearchAgent().run(
    chapter_title=chapter_3["title"],
    chapter_summary=chapter_3["summary"]
)

for tone in TARGET_TONES:
    print(f"\n--- [{tone}] ---")
    reset_memory()

    mk = MemoryKeeperAgent()
    mk.initialize_book_memory(
        tone_profile={"tone_name": tone},
        decisions=[{"decision": f"Write entirely in {tone} tone"}]
    )

    raw   = WriterAgent().run(chapter_outline=chapter_3, facts=facts)
    hum   = HumanizerAgent().run(raw_text=raw["content"], tone_profile={"tone_name": tone})
    edit  = EditorAgent().run(chapter_text=hum, chapter_metadata=chapter_3, tone_profile={"tone_name": tone})
    final = FactCheckerAgent().run(chapter_text=edit, fact_registry=facts)

    asm = BookAssembler()
    asm.add_half_title(f"Chapter 3 — {tone} Variant")
    asm.add_title_page(chapter_3["title"], f"Tone: {tone}")
    asm.add_chapter(chapter_3["title"], final)

    os.makedirs("outputs", exist_ok=True)
    path = f"outputs/test_c_ch3_{tone.lower()}.docx"
    asm.save(path)
    print(f"Saved: {path}")

    results = run_full_evaluation(book_text=final, tone_name=tone, fact_registry=facts)
    export_evaluation_report(results, f"outputs/test_c_{tone.lower()}_evaluation.json")

export_trace_bundle()
print("\nTest C complete.")
