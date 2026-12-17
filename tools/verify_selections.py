"""Recheck external selections against the exact Gutenberg HTML downloads."""
import argparse
import hashlib
from pathlib import Path

from lxml import html

from validate import compact, read, require, unique, verify_text


def check(directory):
    citations = unique(read("citations"))
    for slug, number, encoding in [("orders-after-dark", 18910, "iso-8859-1")]:
        row = read("articles/" + slug)
        source = citations[row["citations"][0]]
        path = directory / f"{number}-h.htm"
        require(hashlib.sha256(path.read_bytes()).hexdigest() == source["sourceHash"],
                f"{path} differs from the reviewed edition")
        tree = html.parse(str(path), parser=html.HTMLParser(encoding=encoding))
        for node in tree.xpath('//*[contains(@class,"pagenum")]'):
            node.drop_tree()
        paragraphs = [compact("".join(p.itertext())) for p in tree.findall(".//p")]
        start, stop = source["paragraphRange"]
        passage = " ".join([p for p in paragraphs if p][start:stop])
        verify_text(source, passage)
        text = " ".join(row["sections"][0]["passages"][0])
        require(compact(text) == passage, f"Changed words in {slug}")
        print(slug, len(passage.split()), "words verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    check(parser.parse_args().directory)
