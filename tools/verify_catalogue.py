"""Verify catalogue selections against downloaded GITenberg source ZIPs."""
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

CONTENT = Path(__file__).resolve().parents[1] / "content"


def read(name):
    return json.loads((CONTENT / (name + ".json")).read_text())


def verify(directory):
    citations = {row["id"]: row for row in read("citations")}
    for slug, grant in read("permissions").items():
        number = grant.get("gutenberg")
        if not number:
            continue
        article = read("articles/" + slug)
        cite = citations[article["citations"][0]]
        with ZipFile(directory / (number + ".zip")) as archive:
            root = archive.namelist()[0]
            repo = root.removesuffix("-master/")
            commit = archive.comment.decode()
            file = cite["mirror"].split("/")[-1]
            metadata = archive.read(root + "metadata.yaml").decode()
            raw = archive.read(root + file)
        if not (re.fullmatch("[0-9a-f]{40}", commit)
                and cite["mirror"] == f"https://github.com/GITenberg/{repo}/blob/{commit}/{file}"
                and f"gutenberg: '{number}'" in metadata
                and "rights: Public domain in the USA." in metadata
                and hashlib.sha256(raw).hexdigest() == cite["sourceHash"] == grant["sourceHash"]):
            raise ValueError("Edition mismatch for " + slug)
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin1")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]
        start, stop = cite["paragraphRange"]
        selection = " ".join(paragraphs[start:stop])
        if (selection != " ".join(article["sections"][0]["passages"][0])
                or hashlib.sha256(selection.encode()).hexdigest() != cite["selectionHash"]):
            raise ValueError("Passage mismatch for " + slug)
        marker = "THE FULL PROJECT GUTENBERG LICENSE"
        if marker in text:
            terms = (CONTENT / "licences" / (number + ".txt")).read_text()
            if text[text.index(marker):].strip() != terms.strip():
                raise ValueError("Licence mismatch for " + slug)
        elif number not in {"73624", "74976"}:
            raise ValueError("Missing licence for " + slug)
        print(slug, len(selection.split()))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
