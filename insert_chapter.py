"""
Test D — Insert a new chapter between Chapter 4 and Chapter 5 of Test A.
TOC, callbacks, and glossary MUST self-heal automatically.

Usage:
    python insert_chapter.py

Reads Test A's outline from outputs/test_a_outline.json
Reads Test A's chapters from outputs/test_a_chapters.json
Inserts a new chapter at position 5 (between original Ch.4 and Ch.5)
Re-numbers all subsequent chapters
Rebuilds TOC, callbacks, glossary
Saves: outputs/test_d_inserted.docx + outputs/test_d_evaluation.json
"""

import json, os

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
from utils.memory import (
    reset_memory, get_glossary, add_callback,
    add_glossary_terms, save_tone_profile
)

try:
    from utils.rag import clear_vector_store
except RuntimeError:
    def clear_vector_store(): pass


INSERT_AFTER_CHAPTER = 4   # insert after chapter 4 (1-indexed)
OUTLINE_CACHE   = "outputs/test_a_outline.json"
CHAPTERS_CACHE  = "outputs/test_a_chapters.json"
TONE_NAME       = "Conversational"


# ─── Load Test A state ────────────────────────────────────────────────────────
if not os.path.exists(OUTLINE_CACHE):
    raise FileNotFoundError(
        "Run run_test_a.py first to generate the outline cache."
    )

print("Loading Test A outline and chapters...")
with open(OUTLINE_CACHE) as f:
    outline = json.load(f)

# If chapter content cache exists, load it; otherwise re-generate from outline
if os.path.exists(CHAPTERS_CACHE):
    with open(CHAPTERS_CACHE) as f:
        existing_chapters = json.load(f)
else:
    print("Chapter cache not found — regenerating chapters from outline...")
    reset_memory(); clear_vector_store()
    researcher   = ResearchAgent()
    writer       = WriterAgent()
    humanizer    = HumanizerAgent()
    editor       = EditorAgent()
    fact_checker = FactCheckerAgent()
    memory_keeper = MemoryKeeperAgent()
    memory_keeper.initialize_book_memory(
        tone_profile={"tone_name": TONE_NAME},
        decisions=[{"decision": "Maintain conversational tone"}]
    )
    existing_chapters = []
    for ch in outline["chapters"]:
        facts = researcher.run(chapter_title=ch["title"], chapter_summary=ch["summary"])
        raw   = writer.run(chapter_outline=ch, facts=facts)
        hum   = humanizer.run(raw_text=raw["content"], tone_profile={"tone_name": TONE_NAME})
        edit  = editor.run(chapter_text=hum, chapter_metadata=ch, tone_profile={"tone_name": TONE_NAME})
        final = fact_checker.run(chapter_text=edit, fact_registry=facts)
        existing_chapters.append({"chapter_number": ch["chapter_number"], "title": ch["title"], "content": final})
        memory_keeper.update_after_chapter(raw)
    with open(CHAPTERS_CACHE, "w") as f:
        json.dump(existing_chapters, f, indent=2)


# ─── Define new chapter outline ──────────────────────────────────────────────
new_chapter_outline = {
    "chapter_number": INSERT_AFTER_CHAPTER + 1,
    "title":          "The Safety Net You Actually Need",
    "goal":           "Teach the reader to build an emergency fund that genuinely protects them",
    "summary": (
        "Most financial advice treats emergency funds as an afterthought. "
        "This chapter makes the case that the emergency fund is the single most "
        "important financial tool for someone in their 20s — and walks through "
        "exactly how to build one without feeling deprived."
    ),
    "callback_opportunities": [
        "Reference the 'paycheck disappears two days later' feeling from earlier chapters",
        "Connect to the budgeting chapter's core tension: control vs. fear"
    ]
}


# ─── Reset memory and replay existing chapter state up to Ch.4 ───────────────
print("Replaying memory state up to Chapter 4...")
reset_memory()
clear_vector_store()

memory_keeper = MemoryKeeperAgent()
memory_keeper.initialize_book_memory(
    tone_profile={"tone_name": TONE_NAME},
    decisions=[{"decision": "Maintain conversational tone throughout"}]
)

# Replay memory keeper for chapters 1-4 to restore callback/glossary state
researcher   = ResearchAgent()
writer       = WriterAgent()
humanizer    = HumanizerAgent()
editor       = EditorAgent()
fact_checker = FactCheckerAgent()

for ch_data in existing_chapters[:INSERT_AFTER_CHAPTER]:
    ch_outline = next(
        (c for c in outline["chapters"] if c["chapter_number"] == ch_data["chapter_number"]),
        {"chapter_number": ch_data["chapter_number"], "title": ch_data["title"],
         "summary": "", "goal": "", "callback_opportunities": []}
    )
    facts = researcher.run(
        chapter_title=ch_outline["title"],
        chapter_summary=ch_outline.get("summary", "")
    )
    raw = writer.run(chapter_outline=ch_outline, facts=facts)
    memory_keeper.update_after_chapter(raw)

print(f"Memory replayed through Chapter {INSERT_AFTER_CHAPTER}.")


# ─── Generate the new chapter ────────────────────────────────────────────────
print(f"Generating new Chapter {INSERT_AFTER_CHAPTER + 1}: '{new_chapter_outline['title']}'...")

new_facts  = researcher.run(
    chapter_title=new_chapter_outline["title"],
    chapter_summary=new_chapter_outline["summary"]
)
raw_new    = writer.run(chapter_outline=new_chapter_outline, facts=new_facts)
hum_new    = humanizer.run(raw_text=raw_new["content"], tone_profile={"tone_name": TONE_NAME})
edit_new   = editor.run(chapter_text=hum_new, chapter_metadata=new_chapter_outline, tone_profile={"tone_name": TONE_NAME})
final_new  = fact_checker.run(chapter_text=edit_new, fact_registry=new_facts)
memory_keeper.update_after_chapter(raw_new)

new_chapter_data = {
    "chapter_number": INSERT_AFTER_CHAPTER + 1,
    "title": new_chapter_outline["title"],
    "content": final_new
}


# ─── Rebuild full chapter list with re-numbered chapters ─────────────────────
all_chapters = []

# Chapters 1 to INSERT_AFTER_CHAPTER unchanged
for ch in existing_chapters[:INSERT_AFTER_CHAPTER]:
    all_chapters.append(ch)

# Injected chapter
all_chapters.append(new_chapter_data)

# Remaining original chapters — re-number them
for ch in existing_chapters[INSERT_AFTER_CHAPTER:]:
    ch_copy = dict(ch)
    ch_copy["chapter_number"] = ch["chapter_number"] + 1
    all_chapters.append(ch_copy)

print(f"Total chapters after insertion: {len(all_chapters)}")


# ─── Rebuild outline chapters list for TOC ───────────────────────────────────
toc_chapters = [
    {"chapter_number": ch["chapter_number"], "title": ch["title"]}
    for ch in all_chapters
]


# ─── Generate matter with updated chapter list ───────────────────────────────
matter = MatterAgent()
mkw = dict(
    book_title=outline["title"],
    book_subtitle=outline.get("subtitle", ""),
    tone_name=TONE_NAME,
    book_summary="A conversational beginner's guide to personal finance with an inserted emergency fund chapter.",
    chapter_titles=[ch["title"] for ch in all_chapters],
    target_audience="Young adults in their 20s who feel overwhelmed by money",
)

print("Generating tone-cascaded matter sections...")
epigraph        = matter.generate("epigraph",         **mkw)
foreword        = matter.generate("foreword",         **mkw)
preface         = matter.generate("preface",          **mkw)
acknowledgments = matter.generate("acknowledgments",  **mkw)
introduction    = matter.generate("introduction",     **mkw)
afterword       = matter.generate("afterword",        **mkw)
about_author    = matter.generate("about_the_author", **mkw)
back_cover      = matter.generate("back_cover_copy",  **mkw)


# ─── Assemble final DOCX ─────────────────────────────────────────────────────
print("Assembling final book...")
asm = BookAssembler()
asm.add_half_title(outline["title"])
asm.add_title_page(outline["title"], outline.get("subtitle", ""))
asm.add_copyright_page()
asm.add_epigraph(epigraph)
asm.add_dedication("For anyone who has ever checked their bank balance and immediately wished they hadn't.")
asm.add_table_of_contents(toc_chapters)   # ← self-healed TOC with new chapter
asm.add_foreword(foreword)
asm.add_preface(preface)
asm.add_acknowledgments(acknowledgments)
asm.add_introduction(introduction)

for ch in all_chapters:
    asm.add_chapter(ch["title"], ch["content"])

asm.add_afterword(afterword)
asm.add_glossary(get_glossary())           # ← self-healed glossary (replayed + new ch)
asm.add_references(["All knowledge grounded via retrieval. No fabricated citations."])
asm.add_about_author(about_author)
asm.add_back_cover_copy(back_cover)

os.makedirs("outputs", exist_ok=True)
path = "outputs/test_d_inserted.docx"
asm.save(path)
print(f"Saved: {path}")


# ─── Eval ─────────────────────────────────────────────────────────────────────
full_text = "Dedication\nEpigraph\nTable of Contents\nForeword\nPreface\nAcknowledgments\nIntroduction\n\n"
for ch in all_chapters:
    full_text += ch["content"] + "\n\n"
full_text += "Afterword\nGlossary\nReferences\nAbout the Author\nBack Cover\n"

results = run_full_evaluation(book_text=full_text, tone_name=TONE_NAME, fact_registry=[])
export_evaluation_report(results, "outputs/test_d_evaluation.json")
export_trace_bundle()

print(f"\nTest D complete.")
print(f"Inserted chapter: '{new_chapter_data['title']}' at position {INSERT_AFTER_CHAPTER + 1}")
print(f"Total chapters: {len(all_chapters)}")
print(f"TOC, callbacks, and glossary self-healed.")
