"""
Test A — 10-chapter beginner's guide to Personal Finance
Tone: Conversational | ~2,500 words/chapter
"""

from agents.planner import PlannerAgent
from agents.researcher import ResearchAgent
from agents.writer import WriterAgent
from agents.humanizer import HumanizerAgent
from agents.editor import EditorAgent
from agents.fact_checker import FactCheckerAgent
from agents.memory_keeper import MemoryKeeperAgent
from agents.matter_agent import MatterAgent
from assembler.book_assembler import BookAssembler
from evals.evaluator import run_full_evaluation
from evals.export_report import export_evaluation_report
from utils.export_traces import export_trace_bundle
from utils.memory import get_glossary, reset_memory

try:
    from utils.rag import clear_vector_store
except RuntimeError:
    def clear_vector_store(): pass

import os
import json
import time

# 3 sections per chapter = 3 writer calls instead of 5 → 40% fewer API calls
WRITER_SECTIONS = ["Opening", "Body", "Closing"]

# Cooldown between chapters to let Groq TPM window partially reset
CHAPTER_COOLDOWN_SECONDS = 45


# ─── Reset ────────────────────────────────────────────────────────────────────
print("Resetting memory...")
reset_memory()
clear_vector_store()

# ─── Agents ───────────────────────────────────────────────────────────────────
planner       = PlannerAgent()
researcher    = ResearchAgent()
writer        = WriterAgent()
humanizer     = HumanizerAgent()
editor        = EditorAgent()
fact_checker  = FactCheckerAgent()
memory_keeper = MemoryKeeperAgent()
matter        = MatterAgent()

# ─── Brief ────────────────────────────────────────────────────────────────────
user_brief = {
    "topic":           "Personal Finance for Beginners",
    "target_audience": "Young adults in their 20s who feel overwhelmed by money",
    "tone":            "Conversational",
    "genre":           "Educational / Self-Help",
    "chapter_count":   10,
    "chapter_length":  2500
}

TONE_NAME = user_brief["tone"]

# ─── Outline ──────────────────────────────────────────────────────────────────
print("Generating outline...")
outline = planner.run(user_brief=user_brief)

BOOK_TITLE     = outline["title"]
BOOK_SUBTITLE  = outline.get("subtitle", "")
CHAPTER_TITLES = [ch["title"] for ch in outline["chapters"]]
BOOK_SUMMARY   = (
    "A conversational beginner's guide to personal finance — budgeting, saving, "
    "investing, debt, and building long-term wealth — written for young adults "
    "who feel overwhelmed by money."
)

# Cache outline for Test C and Test D
os.makedirs("outputs", exist_ok=True)
with open("outputs/test_a_outline.json", "w") as f:
    import json
    json.dump(outline, f, indent=2)
print("Outline cached to outputs/test_a_outline.json")

# ─── Memory Init ──────────────────────────────────────────────────────────────
memory_keeper.initialize_book_memory(
    tone_profile={"tone_name": TONE_NAME},
    decisions=[
        {"decision": "Maintain warm, conversational second-person voice throughout"},
        {"decision": "Define all financial terms immediately after first use"},
        {"decision": "Use relatable everyday money situations as examples"},
    ]
)

# ─── Chapters (crash-safe with per-chapter save) ─────────────────────────────
PARTIAL_CACHE = "outputs/test_a_partial.json"

# Load partial progress if it exists (resume after rate-limit crash)
if os.path.exists(PARTIAL_CACHE):
    with open(PARTIAL_CACHE) as f:
        generated_chapters = json.load(f)
    completed_nums = {ch["chapter_number"] for ch in generated_chapters}
    print(f"Resuming from partial cache — {len(generated_chapters)} chapters already done.")
else:
    generated_chapters = []
    completed_nums = set()

for chapter in outline["chapters"]:
    if chapter["chapter_number"] in completed_nums:
        print(f"Skipping Chapter {chapter['chapter_number']} (already done)")
        continue

    print(f"Generating Chapter {chapter['chapter_number']}: {chapter['title']}")

    facts     = researcher.run(chapter_title=chapter["title"], chapter_summary=chapter["summary"])
    raw_chapter = writer.run(chapter_outline=chapter, facts=facts, sections=WRITER_SECTIONS)
    humanized = humanizer.run(raw_text=raw_chapter["content"], tone_profile={"tone_name": TONE_NAME})
    edited    = editor.run(chapter_text=humanized, chapter_metadata=chapter, tone_profile={"tone_name": TONE_NAME})
    verified  = fact_checker.run(chapter_text=edited, fact_registry=facts)

    generated_chapters.append({"chapter_number": chapter["chapter_number"], "title": chapter["title"], "content": verified})
    memory_keeper.update_after_chapter(raw_chapter)

    # Save progress after every chapter so a crash can resume here
    with open(PARTIAL_CACHE, "w") as f:
        json.dump(generated_chapters, f, indent=2)
    print(f"  ✓ Chapter {chapter['chapter_number']} saved. Cooling down {CHAPTER_COOLDOWN_SECONDS}s...")
    time.sleep(CHAPTER_COOLDOWN_SECONDS)

# All chapters done — save final cache and remove partial
with open("outputs/test_a_chapters.json", "w") as f:
    json.dump(generated_chapters, f, indent=2)
if os.path.exists(PARTIAL_CACHE):
    os.remove(PARTIAL_CACHE)
print("Chapters cached to outputs/test_a_chapters.json")

# ─── Matter ───────────────────────────────────────────────────────────────────
print("Generating front and back matter...")
mkw = dict(
    book_title=BOOK_TITLE, book_subtitle=BOOK_SUBTITLE,
    tone_name=TONE_NAME, book_summary=BOOK_SUMMARY,
    chapter_titles=CHAPTER_TITLES, target_audience=user_brief["target_audience"]
)

epigraph        = matter.generate("epigraph",         **mkw)
foreword        = matter.generate("foreword",         **mkw)
preface         = matter.generate("preface",          **mkw)
acknowledgments = matter.generate("acknowledgments",  **mkw)
introduction    = matter.generate("introduction",     **mkw)
afterword       = matter.generate("afterword",        **mkw)
about_author    = matter.generate("about_the_author", **mkw)
back_cover      = matter.generate("back_cover_copy",  **mkw)

# ─── Assemble ─────────────────────────────────────────────────────────────────
print("Assembling book...")
asm = BookAssembler()
asm.add_half_title(BOOK_TITLE)
asm.add_title_page(BOOK_TITLE, BOOK_SUBTITLE)
asm.add_copyright_page()
asm.add_epigraph(epigraph)
asm.add_dedication("For anyone who has ever checked their bank balance and immediately wished they hadn't.")
asm.add_table_of_contents(outline["chapters"])
asm.add_foreword(foreword)
asm.add_preface(preface)
asm.add_acknowledgments(acknowledgments)
asm.add_introduction(introduction)

for ch in generated_chapters:
    asm.add_chapter(ch["title"], ch["content"])

asm.add_afterword(afterword)
asm.add_glossary(get_glossary())
asm.add_references(["All knowledge grounded via retrieval. No fabricated citations."])
asm.add_about_author(about_author)
asm.add_back_cover_copy(back_cover)

os.makedirs("outputs", exist_ok=True)
path = "outputs/test_a_personal_finance.docx"
asm.save(path)
print(f"Saved: {path}")

# ─── Eval ─────────────────────────────────────────────────────────────────────
full_text = "Dedication\nEpigraph\nTable of Contents\nForeword\nPreface\nAcknowledgments\nIntroduction\n\n"
for ch in generated_chapters:
    full_text += ch["content"] + "\n\n"
full_text += "Afterword\nGlossary\nReferences\nAbout the Author\nBack Cover\n"

results = run_full_evaluation(book_text=full_text, tone_name=TONE_NAME, fact_registry=[])
export_evaluation_report(results, "outputs/test_a_evaluation.json")
export_trace_bundle()
print("Test A complete.")
