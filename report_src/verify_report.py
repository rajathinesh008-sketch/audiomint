import re
from pathlib import Path
from docx import Document
from pypdf import PdfReader

docx_path = Path(r"C:\Users\acer\Desktop\auto\AudioMind_Project_Report.docx")
pdf_path = Path(r"C:\Users\acer\Desktop\auto\AudioMind_Project_Report.pdf")

doc = Document(docx_path)
print("DOCX paragraphs:", len(doc.paragraphs))
print("DOCX tables:", len(doc.tables))
print("DOCX inline shapes:", len(doc.inline_shapes))
print("DOCX sections:", len(doc.sections))

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
bookmarks = [b.get(W + "name") for b in doc.element.body.iter(W + "bookmarkStart")]
print("bookmarks:", len(bookmarks), "unique:", len(set(bookmarks)))
dups = sorted({b for b in bookmarks if bookmarks.count(b) > 1})
print("duplicate bookmarks:", dups[:10])

reader = PdfReader(pdf_path)
pages = [p.extract_text() or "" for p in reader.pages]
print("PDF pages:", len(pages))

for n in range(1, 15):
    hits = []
    for i, text in enumerate(pages):
        if i < 11:
            continue
        if re.search(r"CHAPTER\s+" + str(n) + r"\s+[\u2013-]", text):
            hits.append(i + 1)
    print("Chapter", n, "PDF pages:", hits[:3])

for needle in ["APPENDIX I", "APPENDIX II", "REFERENCES"]:
    hits = [i + 1 for i, t in enumerate(pages) if needle in t]
    print(needle, hits)

all_text = "\n".join(pages)
for bad in ["[TO BE PROVIDED]", "[INSERT HERE]", "[ADD DETAILS]", "TBD", "TODO"]:
    print("placeholder", bad, all_text.count(bad))

for i in [11, 12, 53, 107, 114, 128, 129]:
    if i < len(pages):
        lines = [l.strip() for l in pages[i].splitlines() if l.strip()]
        print("PDF page", i + 1, "last lines", lines[-3:])
