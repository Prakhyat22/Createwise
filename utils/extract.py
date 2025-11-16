import fitz  # PyMuPDF
from docx import Document
import tempfile

def extract_text(filename, content):
    if filename.endswith(".pdf"):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            tmp.flush()
            doc = fitz.open(tmp.name)
            return "\n".join(page.get_text() for page in doc)
    elif filename.endswith(".docx"):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
            tmp.write(content)
            tmp.flush()
            doc = Document(tmp.name)
            return "\n".join(p.text for p in doc.paragraphs)
    else:
        return "Unsupported file format"
