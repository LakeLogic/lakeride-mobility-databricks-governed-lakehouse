"""Deterministic Word (.docx) and image (.jpg) writers for the synthetic LakeRide documents.

The Word writer needs only the standard library (a .docx is a zip of a few XML parts, each with a
fixed timestamp, so the same text always gives the same bytes). The image writer needs Pillow: it
draws clean, large type on white, a stand-in for a photographed licence or receipt that OCR reads
back line by line.
"""
from __future__ import annotations

import zipfile
from xml.sax.saxutils import escape

_FIXED = (2026, 1, 1, 0, 0, 0)
_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_PKG_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
_DOC_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def write_docx(path: str, lines: list[str]) -> None:
    """One paragraph per line."""
    paras = "".join(f'<w:p><w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>' for line in lines)
    parts = [
        ("[Content_Types].xml", _XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="xml" ContentType="application/xml"/>'
         '<Override PartName="/word/document.xml" '
         'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'),
        ("_rels/.rels", _XML + f'<Relationships xmlns="{_PKG_RELS}"><Relationship Id="rId1" '
         f'Type="{_DOC_REL}/officeDocument" Target="word/document.xml"/></Relationships>'),
        ("word/document.xml", _XML + '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
         f"<w:body>{paras}</w:body></w:document>"),
    ]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, body in parts:
            info = zipfile.ZipInfo(name, date_time=_FIXED)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, body)


def _font(size: int):
    from PIL import ImageFont

    for name in ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def write_image(path: str, lines: list[str]) -> None:
    """One line of large black type per row, on white, saved as JPEG at fixed quality."""
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise SystemExit("Pillow is needed for the licence and receipt images: pip install pillow") from exc
    img = Image.new("RGB", (1400, 90 * len(lines) + 80), "white")
    draw = ImageDraw.Draw(img)
    font = _font(44)
    for i, text in enumerate(lines):
        draw.text((50, 40 + i * 90), text, fill="black", font=font)
    img.save(path, format="JPEG", quality=92)
