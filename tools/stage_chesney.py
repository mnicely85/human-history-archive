"""Reproduce the review bundle from the verified Internet Archive PDF (requires PyMuPDF)."""
import hashlib
import json
import sys
from pathlib import Path

import fitz

EXPECTED = "4d3e6834539fa3adb17bb64367ae3d32cbf4a4b85cd014979ad51807ee12a88e"
SECTIONS = {
    5: "Title and copyright",
    7: "Introduction by Wilbur H. Siebert",
    17: "Bibliography",
    19: "Original contents",
    21: "Part I · Chesney’s journal, pp. 1–56",
    77: "Part II · Additional notes",
    143: "Part III · Appendixes",
    171: "Index",
}


def stage(source, folder):
    pdf = source.read_bytes()
    if hashlib.sha256(pdf).hexdigest() != EXPECTED:
        raise ValueError("This page map applies only to the verified 190-page scan")
    doc = fitz.open(stream=pdf, filetype="pdf")
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "original.pdf").write_bytes(pdf)
    # The reading text is a separately edited source. Regenerating OCR must never overwrite it.
    inputs = Path(__file__).resolve().parents[1] / "content/imports/chesney-1921"
    for name in ("journal.json", "reading-breaks.json"):
        (folder / name).write_bytes((inputs / name).read_bytes())
    sections = []
    for number in range(5, 187):
        if number in SECTIONS:
            sections.append(dict(id=f"part-{len(sections)+1}", title=SECTIONS[number], scans=[]))
        page = doc[number-1]
        image = page.get_pixmap(dpi=175)
        data = image.tobytes("jpeg", jpg_quality=80)
        (folder / f"{number}.jpg").write_bytes(data)
        sections[-1]["scans"].append(dict(
            number=number, width=image.width, height=image.height,
            sha256=hashlib.sha256(data).hexdigest(), ocr=page.get_text().strip(),
        ))
    row = dict(
        id="chesney-1921", work="chesney-journal", author="Alexander Chesney",
        title="The Journal of Alexander Chesney, a South Carolina Loyalist in the Revolution and After",
        editors=["E. Alfred Jones"], editionDate="1921-10-30", type="Journal",
        period="Age of Revolutions", regions=["South Carolina", "Ireland"], language="en",
        institution="Internet Archive", source="https://archive.org/details/journalofalexand00ches",
        jurisdiction="US", rightsChecked=True, status="review", published=None, revised="2026-12-16",
        rights="Published and copyrighted in 1921 by The Ohio State University. Public domain in the United States. Check local law elsewhere.",
        verification="The Ohio State University Bulletin, vol. XXVI, no. 4. Title and copyright verified on PDF pages 5–6. Internet Archive scan, 2008. No manuscript comparison.",
        note="Read Chesney’s journal in text, with links to printed pages 1–56. The introduction, notes, appendixes and index remain in the scanned edition.",
        completeness="supplied", facsimile=True, sha256=EXPECTED, images=[], records=[],
        chapters=sections, chapterCount=len(sections),
    )
    (folder / "book.json").write_text(json.dumps(row, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]))
