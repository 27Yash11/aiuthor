import docx

doc = docx.Document("outputs/final_book_groq.docx")
for i, para in enumerate(doc.paragraphs):
    text = para.text.strip()
    if not text:
        continue
    words = len(text.split())
    print(f"Paragraph [{i}] (words: {words}): {text[:100]}...")
