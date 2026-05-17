from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


class BookAssembler:

    def __init__(self):
        self.document = Document()

    # ─────────────────────────────────────────
    # FRONT MATTER
    # ─────────────────────────────────────────

    def add_half_title(self, title: str):
        self.document.add_heading(title, level=0)
        self.document.add_page_break()

    def add_title_page(self, title: str, subtitle: str):
        self.document.add_heading(title, level=0)
        p = self.document.add_paragraph(subtitle)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.document.add_page_break()

    def add_copyright_page(self):
        copyright_text = (
            "Copyright \u00a9 2026 AIuthor Publishing\n\n"
            "All rights reserved. No part of this publication may be reproduced, "
            "distributed, or transmitted in any form or by any means, including "
            "photocopying, recording, or other electronic or mechanical methods, "
            "without the prior written permission of the publisher, except in the "
            "case of brief quotations embodied in critical reviews.\n\n"
            "ISBN: 978-0-000000-00-0\n\n"
            "First Edition, 2026\n\n"
            "CIP block: Cataloguing-in-Publication data available from the publisher.\n\n"
            "Printed in [Country]\n\n"
            "10 9 8 7 6 5 4 3 2 1"
        )
        self.document.add_paragraph(copyright_text)
        self.document.add_page_break()

    def add_epigraph(self, text: str):
        """A short tone-appropriate quote or observation before the dedication."""
        p = self.document.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.document.add_page_break()

    def add_dedication(self, text: str):
        self.document.add_heading("Dedication", level=1)
        self.document.add_paragraph(text)
        self.document.add_page_break()

    def add_table_of_contents(self, chapters: list = None):
        """
        Renders a TOC listing actual chapter titles if provided.
        """
        self.document.add_heading("Table of Contents", level=1)
        if chapters:
            for ch in chapters:
                num = ch.get("chapter_number", "")
                title = ch.get("title", "")
                self.document.add_paragraph(f"{num}. {title}")
        else:
            self.document.add_paragraph(
                "TOC will be auto-generated in Word. "
                "Press Ctrl+A then F9 to update all fields."
            )
        self.document.add_page_break()

    def add_foreword(self, text: str):
        self.document.add_heading("Foreword", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    def add_preface(self, text: str):
        self.document.add_heading("Preface", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    def add_acknowledgments(self, text: str):
        self.document.add_heading("Acknowledgments", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    def add_introduction(self, text: str):
        self.document.add_heading("Introduction", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    # ─────────────────────────────────────────
    # BODY
    # ─────────────────────────────────────────

    def add_chapter(self, chapter_title: str, chapter_content: str):
        self.document.add_heading(chapter_title, level=1)

        # Strip duplicate title lines the LLM may have baked into content
        lines = chapter_content.split("\n")
        cleaned_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.lower() == chapter_title.lower():
                continue
            if (
                stripped.lower().startswith(chapter_title.lower())
                and len(stripped) <= len(chapter_title) + 5
            ):
                continue
            cleaned_lines.append(line)
        chapter_content = "\n".join(cleaned_lines)

        for p in [para.strip() for para in chapter_content.split("\n") if para.strip()]:
            self.document.add_paragraph(p)

        self.document.add_page_break()

    # ─────────────────────────────────────────
    # BACK MATTER
    # ─────────────────────────────────────────

    def add_afterword(self, text: str):
        self.document.add_heading("Afterword", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    def add_appendix(self, title: str, text: str):
        self.document.add_heading(f"Appendix: {title}", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    def add_glossary(self, glossary_terms: list):
        self.document.add_heading("Glossary", level=1)

        def get_term_name(item):
            if isinstance(item, dict):
                return item.get("term", "")
            return str(item)

        unique_terms = sorted(glossary_terms, key=get_term_name)

        for item in unique_terms:
            if isinstance(item, dict):
                term = item.get("term", "")
                defn = item.get("definition", "")
                self.document.add_paragraph(f"{term}: {defn}")
            else:
                self.document.add_paragraph(str(item))

        self.document.add_page_break()

    def add_references(self, references: list):
        self.document.add_heading("References", level=1)
        for ref in references:
            self.document.add_paragraph(ref)
        self.document.add_page_break()

    def add_about_author(self, author_text: str):
        self.document.add_heading("About the Author", level=1)
        for p in [para.strip() for para in author_text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)
        self.document.add_page_break()

    def add_back_cover_copy(self, text: str):
        """Back-cover marketing copy — rendered as its own final section."""
        self.document.add_heading("Back Cover", level=1)
        for p in [para.strip() for para in text.split("\n") if para.strip()]:
            self.document.add_paragraph(p)

    # ─────────────────────────────────────────
    # SAVE
    # ─────────────────────────────────────────

    def save(self, output_path: str):
        self.document.save(output_path)
