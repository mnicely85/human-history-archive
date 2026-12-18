"""Content checks shared by the static build and tests. Fail closed on new material."""

import json
import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
COMPLETE = {"original", "supplied"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, *names):
    for key in names:
        value = obj.get(key)
        require(
            value and (not isinstance(value, str) or value.strip()),
            f"{obj.get('id')}: missing {key}",
        )


def url(value):
    u = urlsplit(value)
    require(u.scheme in ("http", "https") and u.netloc, f"Invalid source link {value}")


def safe(path):
    require(
        path
        and re.fullmatch("[a-zA-Z0-9_./-]+", path)
        and ".." not in path
        and not path.startswith("/"),
        f"Invalid asset path {path}",
    )
    return path


def unique(rows):
    result = {}
    for x in rows:
        key = x["id"]
        require(key not in result, f"Duplicate ID {key}")
        result[key] = x
    return result


def read(name):
    return json.loads((CONTENT / (name + ".json")).read_text())


def compact(text):
    return " ".join(text.split())


def duplicates(records):
    seen = {}
    for row in records:
        key = tuple(
            re.sub(r"[^\w]", "", row[k].casefold()) for k in ("title", "creator", "date_created")
        )
        if key in seen:
            yield f"Possible duplicate: {seen[key]} and {row['id']}"
        seen[key] = row["id"]


def period_check(item, periods):
    p = periods[item["period"]]
    y = item.get("year")
    if y is not None:
        require(
            type(y) is int
            and y != 0
            and (p["start"] is None or p["start"] <= y)
            and (p["end"] is None or y <= p["end"]),
            f"{item['id']}: year outside period",
        )


def geography(point):
    a, b = point["latitude"], point["longitude"]
    if a is None and b is None:
        return
    require(
        type(a) in (int, float)
        and type(b) in (int, float)
        and -90 <= a <= 90
        and -180 <= b <= 180
        and (a, b) not in {(0, 0), (20, 0), (39, -98), (38, -97), (50, 15), (48, 15)},
        point["id"] + ": unsupported coordinates",
    )
    fields(point, "evidence")
    if point["evidence"] != "Legacy approximate catalogue point":
        url(point["evidence"])


def release(item, preview):
    status = item["status"]
    require(status in ("approved", "review", "draft"), "Invalid editorial status")
    if status == "draft":
        return False
    fields(item, "id", "title", "author", "verification", "rights", "jurisdiction", "revised")
    require(item.get("rightsChecked") is True, item["id"] + ": missing rights review")
    require(re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", item["id"]), "Invalid slug")
    revised = date.fromisoformat(item["revised"])
    if status == "approved":
        fields(item, "published", "approvedBy")
        published = date.fromisoformat(item["published"])
        require(published <= revised and published <= date.today(), "Invalid publication date")
    return status == "approved" or preview


def inventory(edition):
    # Read existing edition metadata and every spine entry in place.
    folder = ROOT / safe(edition["path"])
    xml = ET.parse(folder / "content.opf")
    files = {e.get("id"): safe(e.get("href")) for e in xml.findall(".//{*}item")}
    for name in files.values():
        require((folder / name).is_file(), "Missing manifest asset " + name)
    for prop in ("rights", "title", "language"):
        require(xml.findtext(".//{*}" + prop) == edition[prop], f"OPF mismatch {prop}")
    require(xml.findtext(".//{*}date") == edition["editionDate"], "OPF release date mismatch")
    contents = (folder / "index.html").read_text()
    parts = [files[node.get("idref")] for node in xml.findall(".//{*}itemref")]
    require(parts and len(set(parts)) == len(parts), "Invalid publication spine")
    for part in parts:
        if "wrap" not in part:
            require(part in contents, "Missing contents link to " + part)
    labels = re.findall('<a [^>]*href="([^"]+?\\.xhtml[^"]*)".*?>(.*?)</a>', contents, re.S)
    require(labels, "No chapter links in " + edition["id"])
    from html import unescape

    return [
        dict(
            id=edition["id"] + "-" + href.split("#")[-1],
            href=folder.name + "/" + href,
            title=compact(unescape(re.sub("<[^>]+>", "", label))),
        )
        for href, label in labels
    ]


def verify_text(citation, text, editions=None):
    if citation.get("selectionHash"):
        # External texts are pinned to a checked selection. No remote fetch at build time.
        require(hashlib.sha256(compact(text).encode()).hexdigest() == citation["selectionHash"]
                and compact(text).startswith(citation["locator"]), "Changed external passage")
        return 0
    target, _, fragment = citation["path"].partition("#")
    if target.startswith("pages/"):
        edition = editions[citation["edition"]]
        require(target == "pages/"+edition["id"]+".html", "Wrong source edition")
        chapter = unique(edition["chapters"])[fragment]
        if edition.get("facsimile"):
            number = int(citation["anchor"].removeprefix("journal-"))
            entries = chapter["journal"]
            require(number in {e["page"] for e in entries}, "Invalid journal page")
            contents = compact(" ".join(p for e in entries if e["page"] >= number for p in e["paragraphs"]))
            start = contents.index(citation["locator"])
            require(compact(text) and compact(text) in contents[start:], "Changed journal transcription")
            return contents.index(compact(text), start)
        xml = ET.ElementTree(ET.fromstring(chapter["markup"]))
        if citation.get("anchor"):
            require(xml.find(f'.//*[@id="{citation["anchor"]}"]') is not None, "Missing passage anchor")
        if citation.get("omitNoteNumbers"):
            require(edition["id"] == "pg-8901", "Unknown note layout")
            for a in xml.iter("a"):
                if re.fullmatch(r"#part-\d+-f\d+", a.get("href", "")):
                    for sup in a.findall("sup"):
                        if (sup.text or "").isdigit():
                            sup.text = ""
        fragment = ""
    else:
        xml = ET.parse(ROOT / safe(target))
    if fragment:
        require(xml.find(f'.//*[@id="{fragment}"]') is not None, "Missing citation anchor")
    # Ignore typographic line wrapping only. Respect spelling and punctuation.
    contents = compact(" ".join(xml.getroot().itertext()))
    if citation.get("paragraphs"):
        contents = compact(" ".join("".join(p.itertext()) for p in xml.iter() if p.tag.split("}")[-1]=="p"))
    start = contents.index(citation["locator"])
    end = contents.index(citation["end"], start) if citation.get("end") else len(contents)
    require(
        compact(text) and compact(text) in contents[start:end],
        "Unmatched transcription in " + citation["id"],
    )
    return contents.index(compact(text), start, end)


def validate_image(image, *, review_copy=False):
    fields(
        image,
        "id",
        "title",
        "source",
        "institution",
        "rights",
        "jurisdiction",
        "alt",
        "caption",
        "description",
    )
    url(image["source"])
    require(
        image.get("rightsChecked") is True and image.get("status") in ({"approved", "review"} if review_copy else {"approved"}),
        "Unverified illustration " + image["id"],
    )


class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.refs = []
        self.ids = set()
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for attr in ("href", "src", "xlink:href"):
            if attr in a:
                self.refs.append(a[attr])
        if "id" in a:
            require(a["id"] not in self.ids, "Duplicate HTML id " + a["id"])
            self.ids.add(a["id"])
        if tag == "img":
            require(a.get("alt", "").strip(), "Missing image description")


def check_links(root, embedded_covers=()):
    """Check generated pages, book content and referenced fragments."""
    ids = {}
    links = []
    for path in root.rglob("*"):
        if path.suffix not in (".xhtml", ".html"):
            continue
        if path.suffix == ".xhtml":
            tree = ET.parse(path)
            ids[path] = {e.get("id") for e in tree.iter()}
            refs = [
                v
                for el in tree.iter()
                for k, v in el.items()
                if k.split("}")[-1] in ("src", "href")
            ]
        else:
            page = Links(path)
            ids[path] = page.ids
            refs = page.refs
        links.extend((path, x) for x in refs)
    for path, href in links:
        # Accept only the generated, byte-checked bindings, never arbitrary data URLs.
        if href in embedded_covers:
            continue
        if "${" in href:
            continue
        u = urlsplit(href)
        if u.scheme in ("http", "https"):
            continue
        target = (path.parent / unquote(u.path)).resolve() if u.path else path
        require(target.is_relative_to(root) and target.is_file(), f"{path}: broken link {href}")
        frag = unquote(u.fragment)
        if frag and not (
            target == root / "index.html" and frag.startswith(("read-", "place-", "event-"))
        ):
            require(frag in ids[target], f"{path}: broken fragment {href}")
