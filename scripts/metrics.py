"""Refresh the static OpenAlex snapshot. No browser-side API calls or credentials."""
from datetime import datetime, timezone
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

CONTENT = Path(__file__).resolve().parents[1] / "content"
PROFILE = CONTENT / "profile.json"
CACHE = CONTENT / "metrics.json"


def api(path, **filters):
    url = "https://api.openalex.org/" + path
    if filters:
        url += "?" + urlencode(filters, safe=":,")
    request = Request(url, headers={"Accept": "application/json"})
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if key:
        # Keep credentials out of URLs and never forward them on redirects.
        request.add_unredirected_header("Authorization", "Bearer " + key)
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def identifier(value):
    return str(value or "").strip().rstrip("/").rsplit("/", 1)[-1].upper()


def doi(value):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "",
                  str(value or "").strip().lower())


def count(number):
    if type(number) is not int or number < 0:
        raise ValueError("Invalid metric")
    return number


def refresh():
    profile = json.loads(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else {}
    author_id = identifier(profile.get("openalex_id") or os.getenv("OPENALEX_AUTHOR_ID"))
    orcid = identifier(profile.get("orcid") or "0000-0002-4434-373X")
    if not re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcid):
        raise ValueError("Invalid ORCID")
    if author_id and not re.fullmatch(r"A\d+", author_id):
        raise ValueError("Invalid OpenAlex ID")
    author = api("authors/" + (author_id or "orcid:" + orcid))
    actual = identifier(author["id"])
    if (not re.fullmatch(r"A\d+", actual) or (author_id and actual != author_id)
            or identifier(author.get("orcid")) != orcid):
        raise ValueError("ORCID and OpenAlex record disagree")
    snapshot = {
        "author_id": actual,
        "date": datetime.now(timezone.utc).date().isoformat(),
        "citations": count(author["cited_by_count"]),
        "h_index": count(author["summary_stats"]["h_index"]),
        "i10_index": count(author["summary_stats"]["i10_index"]),
        "works": {},
        "records": {},
    }
    wanted = set()
    for path in (CONTENT / "papers").glob("*.json"):
        item = json.loads(path.read_text(encoding="utf-8"))
        if item.get("draft"):
            continue
        key = doi(item.get("doi"))
        if re.fullmatch(r"10\.\d{4,9}/\S+", key):
            wanted.add(key)
    # Fetch the author’s works by page, avoiding a separate request per paper.
    page = 1
    while wanted:
        pagination = {"page": page} if page > 1 else {}
        batch = api("works", filter="author.id:" + actual, per_page=100,
                    select="id,doi,title,cited_by_count", **pagination)
        for paper in batch["results"]:
            key = doi(paper["doi"])
            if key in wanted:
                snapshot["works"][key] = count(paper["cited_by_count"])
                snapshot["records"][key] = identifier(paper["id"])
                wanted.remove(key)
        if page * 100 >= count(batch["meta"]["count"]):
            break
        page += 1
    # Merged records can have a different primary DOI (e.g. SSRN and arXiv).
    # Resolve each missing DOI separately and verify its author before using it.
    for key in sorted(wanted):
        try:
            record = api("works/doi:" + quote(key, safe="/"))
        except HTTPError as exc:
            if exc.code == 404:
                continue
            raise
        if any(identifier(a["author"]["id"]) == actual for a in record["authorships"]):
            snapshot["works"][key] = count(record["cited_by_count"])
            snapshot["records"][key] = identifier(record["id"])
    return snapshot


def main():
    if not json.loads(PROFILE.read_text(encoding="utf-8")).get("openalex_id"):
        print("OpenAlex is disabled.")
        return
    try:
        snapshot = refresh()
    except (HTTPException, OSError, ValueError, TypeError, KeyError) as error:
        # Don't leak remote error bodies or secrets to the Actions log.
        reason = "HTTP " + str(error.code) if isinstance(error, HTTPError) else type(error).__name__
        print(f"OpenAlex update unavailable ({reason}). Keeping the previous snapshot.")
        return
    temp = CACHE.with_suffix(".json.tmp")
    temp.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temp.replace(CACHE)
    print(f"OpenAlex updated for {snapshot['author_id']}. Matched {len(snapshot['works'])} DOIs.")


if __name__ == "__main__":
    main()
