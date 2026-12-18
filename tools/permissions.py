"""Check source-specific reuse for readings independently of editorial approval."""
import hashlib

from validate import CONTENT, require, fields


def check_reading(row, citations, editions, permissions):
    ident = row["id"]
    grant = permissions.get(ident, {})
    fields(grant, "basis", "checked", "source", "scope")
    require(grant.get("commercial") == "public-domain-US" and row["jurisdiction"] == "US"
            and grant["scope"] == "historical text", "Commercial reuse not established: " + ident)
    require(row["rights"] == grant["notice"], "Changed rights notice: " + ident)
    for key in row["citations"]:
        source = citations[key]
        edition = source.get("edition")
        if edition:
            book = editions[edition]
            require(edition == grant.get("edition") and book["source"] == grant["source"]
                    and book["rights"] == grant["editionRights"] and book["jurisdiction"] == "US",
                    "Unreviewed source edition: " + ident)
            if book.get("status") == "review" and row["status"] == "approved":
                require(grant.get("selectionOnly") is True and grant.get("editionSha256") == book["sha256"]
                        and book["sourceMetadata"]["rights"] == ["Public domain in the USA."]
                        and book.get("licenseText") and book.get("notice"),
                        "No approval for a separate selection: " + ident)
        else:
            require(not grant.get("edition") and source["source"] == grant["source"]
                    and source.get("selectionHash") == grant.get("selectionHash")
                    and source.get("sourceHash") == grant.get("sourceHash")
                    and source.get("selectionHash"), "Unreviewed external text: " + ident)
            if ident == "orders-after-dark" or grant.get("gutenberg"):
                number = grant.get("gutenberg", "18910")
                require(number.isascii() and number.isdecimal(), "Invalid Gutenberg number")
                file = "pg-18910-licence.txt" if number == "18910" else f"licences/{number}.txt"
                terms = (CONTENT / file).read_text()
                require(grant.get("distribution") == "free-access-with-full-licence"
                        and source["source"] == "https://www.gutenberg.org/ebooks/" + number
                        and hashlib.sha256(terms.encode()).hexdigest() == grant.get("licenceHash"),
                        "Missing distribution evidence for #" + number)
                row["externalNotice"] = dict(source=source["source"], sourceCredit=row["credit"],
                    licenseText=terms, notice=" ".join(terms[terms.index("This eBook is", terms.index("1.E.1.")):
                                                            terms.index("1.E.2.")].split()))
            else:
                require(row["status"] == "review", "External edition needs a distribution review")
    # Separate image review. A text decision cannot authorize a new image.
    used = set(row.get("images", []))
    used.update([row.get("featuredImage"), row.get("editionPortrait")])
    used.update(s.get("image") for s in row.get("sections", []))
    require(used - {None} == set(grant.get("images", [])), "Unreviewed reading image: " + ident)
