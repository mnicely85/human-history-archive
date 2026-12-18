"""Export the private editorial inventory after building the preview."""
import csv
import json
from collections import defaultdict
from artwork import HOLDS
from covers import DESIGNS
from validate import ROOT, read


def inventory():
    readings = defaultdict(list)
    for row in json.loads((ROOT / "preview/pages/search.json").read_text()):
        if row["kind"] == "Article":
            for record in row["records"]:
                readings[record].append(row["id"] + " (" + row["status"] + ")")
    for r in read("records"):
        key = r["id"]
        if readings[key]:
            decision = "Only the listed editions and selections have evidence"
        elif r["record_kind"] == "Discovery collection":
            decision = "Link only. Identify and clear an individual document"
        elif r["record_kind"] != "Individual source":
            decision = "Context only. Exclude from firsthand selections"
        elif key == "E010":
            decision = "Hold all quotations. Verify the source edition’s redistribution terms"
        elif key in ("C005", "C011"):
            decision = "Link only. Confirm document identity and reproduction terms"
        elif "gutenberg.org" in r["url"]:
            decision = "Link only. Verify the edition, translation and licence"
        else:
            decision = "Link only. Obtain item-level evidence before reuse"
        yield ("Catalogue", key, r["title"], r["period"], " | ".join(readings[key]), decision,
               r["rights_note"], r["url"])
    yield ("Excluded translation", "A002", "Pliny letters 6.16 and 6.20", "Ancient World", "",
           "Excluded. Noncommercial permission only", "Fordham notice supplied by owner",
           "https://sourcebooks.fordham.edu/ancient/79plinytheelder-vesuvius.asp")
    for key, decision in read("permissions").items():
        doc = (ROOT / "content/documents" / (key + ".json")).exists()
        row = read(("documents/" if doc else "articles/") + key)
        yield ("Document" if doc else "Short read", key, row["title"], row["period"], row["status"],
               decision["commercial"] + " · " + decision["scope"] + " · " + decision["checked"],
               decision["basis"], decision["source"])
    books = read("editions") + [json.loads(p.read_text()) for p in
                                sorted((ROOT / "content/imports").glob("*/book.json"))]
    for b in books:
        yield ("Edition", b["id"], b["title"], b.get("period", ""), b.get("status", "legacy"),
               "Edition text only. Recheck local law and distribution terms", b["rights"], b["source"])
        if b["id"] in DESIGNS:
            yield ("Archive binding", b["id"], "covers/"+b["id"]+".svg", "", "Original vector",
                   "Archive presentation only", "tools/covers.py", b["source"])
        for im in b.get("images", []):
            if "pages/" + im["file"] in HOLDS:
                yield ("Withheld image", im["id"], im["title"], "", "withheld",
                       "No new use", HOLDS["pages/"+im["file"]]["Finding"], im["source"])
                continue
            yield ("Edition image", im["id"], im["title"], "", im["status"],
                   "Within approved edition only. Review separate use", im["rights"], im["source"])
        for filename in b.get("withheldImages", []):
            yield ("Withheld image", b["id"], filename, "", "withheld",
                   "No new use", "Insufficient item evidence", b["source"])
        if b.get("path"):
            for file in sorted((ROOT / b["path"]).rglob("*")):
                if file.suffix.lower() in {".gif", ".jpg", ".jpeg", ".png", ".svg", ".webp"}:
                    name = str(file.relative_to(ROOT))
                    if name in HOLDS:
                        yield ("Withheld image", b["id"], name, "", "withheld",
                               "No new use", HOLDS[name]["Finding"], b["source"])
                        continue
                    yield ("Legacy asset", b["id"], str(file.relative_to(ROOT)), "", "legacy",
                           "No new use", "Separate image rights unverified", b["source"])
        if b.get("facsimile"):
            for chapter in b["chapters"]:
                for scan in chapter["scans"]:
                    yield ("Edition scan", b["id"], "PDF page " + str(scan["number"]), "", b["status"],
                           "Source facsimile. Review separate use", b["rights"], b["source"])
    for im in read("illustrations"):
        yield ("Illustration record", im["id"], im["title"], "", "withheld" if im.get("path") in HOLDS else im["status"],
               "No new use pending individual review", im["rights"], im["source"])


if __name__ == "__main__":
    with (ROOT / "permissions.csv").open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["Type", "ID", "Title or file", "Era", "Readings or status", "Reuse decision",
                         "Evidence or original note", "Source"])
        writer.writerows(inventory())
