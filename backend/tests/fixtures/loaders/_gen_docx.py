"""Generate sample.docx via python-docx. Run once; output committed."""

from pathlib import Path

from docx import Document


def build() -> None:
    doc = Document()
    doc.add_heading("Sample DOCX", level=1)
    doc.add_paragraph("hello from docx")
    doc.add_paragraph("second paragraph")
    out = Path(__file__).parent / "sample.docx"
    doc.save(str(out))
    print(f"wrote {out}")


if __name__ == "__main__":
    build()
