from pathlib import Path

import fitz
from docx import Document


def extract_resume_text(path: Path) -> str:
    """Extract text from supported resume formats without executing embedded content."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        with fitz.open(path) as document:
            text = "\n".join(page.get_text("text") for page in document)
    elif suffix == ".docx":
        document = Document(path)
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(paragraphs)
    else:
        raise ValueError("Unsupported resume format.")

    # Bound stored text to avoid unexpectedly large database records.
    return text[:100_000].strip()
