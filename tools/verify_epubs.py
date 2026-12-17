"""Compare reviewed imports to uploaded EPUBs, kept outside the site."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from import_book import package
from validate import CONTENT, compact, require


def compare(path, row):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"], "Different EPUB")
    with ZipFile(path) as source:
        parts, metadata = package(source.read)
        require(parts == [part["origin"] for part in row["chapters"]], "Spine differs")
        require(metadata["rights"] == [row["rights"]], "Rights mismatch")
        for image in row["images"]:
            data = source.read(image["original"])
            require(data == (CONTENT / "imports" / row["id"] / image["file"]).read_bytes(),
                    "Different image " + image["original"])
        for part in row["chapters"]:
            original = ET.fromstring(source.read(part["origin"])).find(".//{*}body")
            result = ET.fromstring(part["markup"])
            text = "".join(result.itertext()).replace("[Image withheld]", "")
            require(compact("".join(original.itertext())) == compact(text), part["origin"])
    print(row["id"], len(parts), "spine items checked")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--editions", nargs="+", help="Gutenberg numbers in this upload")
    args = cli.parse_args()
    if args.editions:
        for number in args.editions:
            if not number.isdecimal():
                cli.error("Expected a Gutenberg number")
            book = json.loads((CONTENT / "imports" / ("pg-" + number) / "book.json").read_text())
            compare(next(args.folder.rglob("*pg" + number + "-images-3.epub")), book)
        raise SystemExit(0)
    for path in sorted((CONTENT / "imports").glob("pg-*/book.json")):
        book = json.loads(path.read_text())
        filename = book["id"].replace("-", "") + "-images-3.epub"
        compare(next(args.folder.rglob(filename)), book)
