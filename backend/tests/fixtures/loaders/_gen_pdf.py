"""Generate sample.pdf via pypdf. Run once; output committed."""

from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
)


def build() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=200)
    page = writer.pages[0]

    content = b"BT /F1 18 Tf 50 150 Td (hello from pdf) Tj ET"
    stream = DecodedStreamObject()
    stream.set_data(content)
    page[NameObject("/Contents")] = stream

    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    resources = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        }
    )
    page[NameObject("/Resources")] = resources
    page[NameObject("/MediaBox")] = ArrayObject(
        [NumberObject(0), NumberObject(0), FloatObject(300), FloatObject(200)]
    )

    out = Path(__file__).parent / "sample.pdf"
    with out.open("wb") as fh:
        writer.write(fh)
    print(f"wrote {out}")


if __name__ == "__main__":
    build()
