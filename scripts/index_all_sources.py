#!/usr/bin/env python3
"""Catalog all H2 Chemistry exam papers from grail.moe API."""
import json
import ssl
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Chemistry")
SCRIPTS_DIR = BASE_DIR / "scripts"
SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

ctx = ssl.create_default_context()
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="replace")


def main():
    grail_items = []
    page = 1
    subject = "H2 Chemistry"
    while True:
        url = f"https://api.grail.moe/notes/approved?page={page}&size=50&subject={urllib.parse.quote(subject)}"
        data = json.loads(get(url))
        items = data.get("items", [])
        grail_items.extend(items)
        pages = data.get("pages", 1)
        if page >= pages or not items:
            break
        page += 1

    print(f"=== GRAIL.MOE: Total {subject} items = {len(grail_items)} ===")
    by_year = Counter(it.get("year") for it in grail_items)
    print("By year:", sorted(by_year.items(), key=lambda x: (x[0] is None, x[0])))
    by_type = Counter((it.get("doc_type") or {}).get("name") for it in grail_items)
    print("By doc_type:", by_type)

    alevel_grail = [
        it
        for it in grail_items
        if any(
            k in (it.get("document_name") or "").lower()
            for k in ["a level", "a-level", "alevel", "tys", "seab", "cambridge", "9729", "9476"]
        )
        and "prelim" not in (it.get("document_name") or "").lower()
    ]
    print(f"\nGrail A-Level / TYS candidates ({len(alevel_grail)}):")
    for it in sorted(alevel_grail, key=lambda x: (x.get("year") or 0, x.get("document_name") or "")):
        print(f"  [{it['id']}] ({it.get('year')}) {it['document_name']} [{it.get('file_name')}]")

    out_path = SCRIPTS_DIR / "grail_catalog.json"
    out_path.write_text(json.dumps(grail_items, indent=2))
    print(f"\nSaved catalog to {out_path}")


if __name__ == "__main__":
    main()
