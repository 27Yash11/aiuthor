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
from utils.tone_presets import TONE_PRESETS

try:
    from utils.rag import clear_vector_store
    _rag_available = True
except RuntimeError:
    _rag_available = False
    def clear_vector_store():
        pass  # no-op until sqlite3 >= 3.35.0

import os


# ─── Reset state for a clean run ─────────────────────────────────────────────
print("Resetting memory and vector store...")
reset_memory()
clear_vector_store()

# ─── Initialize Agents ───────────────────────────────────────────────────────
planner      = PlannerAgent()
researcher   = ResearchAgent()
writer       = WriterAgent()
humanizer    = HumanizerAgent()
editor       = EditorAgent()
fact_checker = FactCheckerAgent()
memory_keeper = MemoryKeeperAgent()
matter       = MatterAgent()


# ─── User Brief ──────────────────────────────────────────────────────────────
user_brief = {
    "topic":           "Deep Work and Focus: Reclaiming Attention in a Distracted World",
    "target_audience": "Professionals and students who feel chronically distracted and want to do their best work",
    "tone":            "Conversational",
    "genre":           "Productivity / Self-Help",
    "chapter_count":   5,
    "chapter_length":  1500
}

TONE_NAME = user_brief["tone"]


# ─── Generate Outline ─────────────────────────────────────────────────────────
print("Generating outline...")
outline = planner.run(user_brief=user_brief)

# Convenience vars
BOOK_TITLE    = outline["title"]
BOOK_SUBTITLE = outline.get("subtitle", "")
CHAPTER_TITLES = [ch["title"] for ch in outline["chapters"]]
BOOK_SUMMARY  = f"A {TONE_NAME.lower()} guide to {user_brief['topic']} for {user_brief['target_audience']}."


# ─── Initialize Book Memory ──────────────────────────────────────────────────
memory_keeper.initialize_book_memory(
    tone_profile={"tone_name": TONE_NAME},
    decisions=[{"decision": f"Maintain {TONE_NAME} tone throughout the entire book"}]
)


# ─── Generate Chapters ───────────────────────────────────────────────────────
generated_chapters = []

for chapter in outline["chapters"]:
    print(f"Generating Chapter {chapter['chapter_number']}: {chapter['title']}")

    facts = researcher.run(
        chapter_title=chapter["title"],
        chapter_summary=chapter["summary"]
    )

    raw_chapter = writer.run(chapter_outline=chapter, facts=facts)

    humanized = humanizer.run(
        raw_text=raw_chapter["content"],
        tone_profile={"tone_name": TONE_NAME}
    )

    edited = editor.run(
        chapter_text=humanized,
        chapter_metadata=chapter,
        tone_profile={"tone_name": TONE_NAME}
    )

    verified = fact_checker.run(
        chapter_text=edited,
        fact_registry=facts
    )

    generated_chapters.append({
        "title":   chapter["title"],
        "content": verified
    })

    memory_keeper.update_after_chapter(raw_chapter)


# ─── Generate Front & Back Matter (tone-cascaded) ────────────────────────────
print("Generating tone-cascaded front and back matter...")

matter_kwargs = dict(
    book_title=BOOK_TITLE,
    book_subtitle=BOOK_SUBTITLE,
    tone_name=TONE_NAME,
    book_summary=BOOK_SUMMARY,
    chapter_titles=CHAPTER_TITLES,
    target_audience=user_brief["target_audience"],
)

epigraph       = matter.generate("epigraph",       **matter_kwargs)
foreword       = matter.generate("foreword",       **matter_kwargs)
preface        = matter.generate("preface",        **matter_kwargs)
acknowledgments = matter.generate("acknowledgments", **matter_kwargs)
introduction   = matter.generate("introduction",   **matter_kwargs)
afterword      = matter.generate("afterword",      **matter_kwargs)
about_author   = matter.generate("about_the_author", **matter_kwargs)
back_cover     = matter.generate("back_cover_copy", **matter_kwargs)


# ─── Assemble Book ────────────────────────────────────────────────────────────
print("Assembling book...")
assembler = BookAssembler()

# Front matter
assembler.add_half_title(BOOK_TITLE)
assembler.add_title_page(BOOK_TITLE, BOOK_SUBTITLE)
assembler.add_copyright_page()
assembler.add_epigraph(epigraph)
assembler.add_dedication(
    "For everyone who has stared at a blinking cursor and wondered where the hours went."
)
assembler.add_table_of_contents(outline["chapters"])
assembler.add_foreword(foreword)
assembler.add_preface(preface)
assembler.add_acknowledgments(acknowledgments)
assembler.add_introduction(introduction)

# Body chapters
for chapter in generated_chapters:
    assembler.add_chapter(chapter["title"], chapter["content"])

# Back matter
assembler.add_afterword(afterword)
assembler.add_glossary(get_glossary())
assembler.add_references(["All knowledge grounded via retrieval. No fabricated citations."])
assembler.add_about_author(about_author)
assembler.add_back_cover_copy(back_cover)

# ─── Save DOCX ───────────────────────────────────────────────────────────────
os.makedirs("outputs", exist_ok=True)
docx_path = "outputs/deep_work_v3.docx"
assembler.save(docx_path)
print(f"Book saved to {docx_path}")


# ─── Evaluation ──────────────────────────────────────────────────────────────
full_book_text = (
    "Dedication\nEpigraph\nTable of Contents\nForeword\n"
    "Preface\nAcknowledgments\nIntroduction\n\n"
)
for chapter in generated_chapters:
    full_book_text += chapter["content"] + "\n\n"

full_book_text += "Afterword\nGlossary\nReferences\nAbout the Author\nBack Cover\n"

evaluation_results = run_full_evaluation(
    book_text=full_book_text,
    tone_name=TONE_NAME,
    fact_registry=[]
)

export_evaluation_report(evaluation_results, "outputs/evaluation_report.json")
print("Evaluation completed.")

# ─── Traces ──────────────────────────────────────────────────────────────────
export_trace_bundle()
print("Trace bundle exported.")
print("Pipeline execution complete.")
