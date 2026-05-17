"""
Test B — 5-chapter novella
Tone: Storyteller | Two named characters: Maya and Daniel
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
from utils.memory import get_glossary, reset_memory, add_character

try:
    from utils.rag import clear_vector_store
except RuntimeError:
    def clear_vector_store(): pass

import os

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
    "topic": (
        "A quiet coming-of-age novella about Maya, a 26-year-old graphic designer "
        "who discovers an old journal belonging to Daniel, her late grandfather, "
        "and through reading it, finds the courage to leave her comfortable but "
        "suffocating job and start her own studio."
    ),
    "target_audience": "Adults who enjoy literary fiction with emotional depth",
    "tone":            "Storyteller",
    "genre":           "Literary Fiction / Novella",
    "chapter_count":   5,
    "chapter_length":  2500
}

TONE_NAME = user_brief["tone"]

# ─── Seed Character Bible BEFORE outline ─────────────────────────────────────
# Characters are seeded explicitly so the Planner and Writer both know them
memory_keeper.initialize_book_memory(
    tone_profile={"tone_name": TONE_NAME},
    decisions=[
        {"decision": "Maya and Daniel are the two central characters — both must appear in every chapter"},
        {"decision": "Daniel appears only through journal entries — his voice is warmer, more decisive than Maya's"},
        {"decision": "Maya's arc: avoidant → uncertain → courageous — do not rush this"},
        {"decision": "Use sensory detail to ground every scene — what Maya sees, hears, touches"},
        {"decision": "Do not resolve the central tension until Chapter 5"},
    ]
)

add_character({
    "name": "Maya",
    "role": "protagonist",
    "traits": ["quietly observant", "creatively gifted", "emotionally avoidant", "loyal to a fault"],
    "introduced_chapter": 1,
    "physical_description": "Late 20s, ink-stained fingers, always carrying a sketchbook she rarely opens at work",
    "arc_notes": "Starts paralysed by comfort; ends with terrifying, necessary courage"
})

add_character({
    "name": "Daniel",
    "role": "mentor / emotional anchor (present only through journal entries)",
    "traits": ["pragmatic", "quietly funny", "unexpectedly tender", "honest about his regrets"],
    "introduced_chapter": 1,
    "physical_description": "Known only through Maya's imagination of him — she never met him as an adult",
    "arc_notes": (
        "His journal reveals a man who made the leap Maya is afraid to make. "
        "Each chapter reveals one more piece of his story."
    )
})

# ─── Outline ──────────────────────────────────────────────────────────────────
print("Generating outline...")
outline = planner.run(user_brief=user_brief)

BOOK_TITLE     = outline["title"]
BOOK_SUBTITLE  = outline.get("subtitle", "")
CHAPTER_TITLES = [ch["title"] for ch in outline["chapters"]]
BOOK_SUMMARY   = (
    "A quiet novella about Maya, who discovers her late grandfather Daniel's journal "
    "and finds in his words the courage to risk everything for the life she actually wants."
)

# ─── Chapters ─────────────────────────────────────────────────────────────────
generated_chapters = []

for chapter in outline["chapters"]:
    print(f"Generating Chapter {chapter['chapter_number']}: {chapter['title']}")

    facts = researcher.run(
        chapter_title=chapter["title"],
        chapter_summary=chapter["summary"]
    )

    raw_chapter = writer.run(chapter_outline=chapter, facts=facts)
    humanized   = humanizer.run(raw_text=raw_chapter["content"], tone_profile={"tone_name": TONE_NAME})
    edited      = editor.run(chapter_text=humanized, chapter_metadata=chapter, tone_profile={"tone_name": TONE_NAME})
    verified    = fact_checker.run(chapter_text=edited, fact_registry=facts)

    generated_chapters.append({"title": chapter["title"], "content": verified})
    memory_keeper.update_after_chapter(raw_chapter)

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
asm.add_dedication("For the journals we inherit. And the ones we're still afraid to open.")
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
path = "outputs/test_b_novella.docx"
asm.save(path)
print(f"Saved: {path}")

# ─── Eval ─────────────────────────────────────────────────────────────────────
full_text = "Dedication\nEpigraph\nTable of Contents\nForeword\nPreface\nAcknowledgments\nIntroduction\n\n"
for ch in generated_chapters:
    full_text += ch["content"] + "\n\n"
full_text += "Afterword\nGlossary\nReferences\nAbout the Author\nBack Cover\n"

results = run_full_evaluation(book_text=full_text, tone_name=TONE_NAME, fact_registry=[])
export_evaluation_report(results, "outputs/test_b_evaluation.json")
export_trace_bundle()
print("Test B complete.")
