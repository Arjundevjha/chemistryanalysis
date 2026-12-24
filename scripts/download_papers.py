#!/usr/bin/env python3
"""Download and organize past 5 years (2022-2026) of Singapore JC H2 Chemistry prelim papers
(P1, P2, P3 + Answer Keys) and 2021-2025 GCE A-Level H2 Chemistry solutions from grail.moe."""
import argparse
import concurrent.futures
import json
import re
import ssl
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Chemistry")
PAPERS_DIR = BASE_DIR / "papers"
GRAIL_CATALOG = BASE_DIR / "scripts" / "grail_catalog.json"

SCHOOLS = [
    ("ACJC", [r"(?:^|[^a-z])acjc(?:[^a-z]|$)", r"(?:^|[^a-z])acs(?:[^a-z]|$)", r"anglo[- ]chinese"]),
    ("ASRJC", [r"(?:^|[^a-z])asrjc(?:[^a-z]|$)", r"anderson"]),
    ("CJC", [r"(?:^|[^a-z])cjc(?:[^a-z]|$)", r"catholic"]),
    ("DHS", [r"(?:^|[^a-z])dhs(?:[^a-z]|$)", r"dunman"]),
    ("EJC", [r"(?:^|[^a-z])ejc(?:[^a-z]|$)", r"eunoia"]),
    ("HCI", [r"(?:^|[^a-z])hci(?:[^a-z]|$)", r"hwa\s*cho"]),
    ("JPJC", [r"(?:^|[^a-z])jpjc(?:[^a-z]|$)", r"jurong\s*pioneer"]),
    ("MI", [r"(?:^|[^a-z])mi(?:[^a-z]|$)", r"millennia"]),
    ("NJC", [r"(?:^|[^a-z])njc(?:[^a-z]|$)", r"national\s*(?:jc|junior)"]),
    ("NYJC", [r"(?:^|[^a-z])nyjc(?:[^a-z]|$)", r"nanyang"]),
    ("RI", [r"(?:^|[^a-z])ri(?:[^a-z]|$)", r"(?:^|[^a-z])rjc(?:[^a-z]|$)", r"raffles"]),
    ("RVHS", [r"(?:^|[^a-z])rvhs(?:[^a-z]|$)", r"(?:^|[^a-z])rv(?:[^a-z]|$)", r"river\s*valley"]),
    ("SAJC", [r"(?:^|[^a-z])sajc(?:[^a-z]|$)", r"st\.?\s*andrew"]),
    ("TJC", [r"(?:^|[^a-z])tjc(?:[^a-z]|$)", r"temasek"]),
    ("TMJC", [r"(?:^|[^a-z])tmjc(?:[^a-z]|$)", r"tampines"]),
    ("VJC", [r"(?:^|[^a-z])vjc(?:[^a-z]|$)", r"victoria"]),
    ("YIJC", [r"(?:^|[^a-z])yijc(?:[^a-z]|$)", r"yishun"]),
]

EXCLUDE_KW = [
    "promo", "jc1", "j1", "mye", "mid-year", "mid year", "ct1", "ct2", "bt1", "bt2",
    "block test", "wa1", "wa2", "wa3", "timed practice", "revision", "topical",
    "notes", "summary", "errata", "practical", "p4", "paper 4", "9729/04", "9729/4",
    "9476/04", "9476/4", "tutorial", "assignment", "lecture", "caq", "mistakes",
    "planning", "prep list", "data booklet", "periodic table",
]


def detect_school(name: str):
    low = name.lower()
    for code, pats in SCHOOLS:
        for p in pats:
            if re.search(p, low):
                return code
    return None


def detect_paper(name: str):
    low = name.lower()
    if re.search(r"p1[-– ]+3|p1[-– ]+p3|paper\s*1[-– ]+3|all\s*papers", low):
        return "P1-3"
    has_p1 = bool(re.search(r"(?:^|[^a-z0-9])(p1|paper\s*1|9729/0?1|9476/0?1)(?:[^a-z0-9]|$)", low))
    has_p2 = bool(re.search(r"(?:^|[^a-z0-9])(p2|paper\s*2|9729/0?2|9476/0?2)(?:[^a-z0-9]|$)", low))
    has_p3 = bool(re.search(r"(?:^|[^a-z0-9])(p3|paper\s*3|9729/0?3|9476/0?3)(?:[^a-z0-9]|$)", low))
    found = [p for p, ok in [("P1", has_p1), ("P2", has_p2), ("P3", has_p3)] if ok]
    if len(found) == 1:
        return found[0]
    if len(found) > 1:
        return "+".join(found)
    return "Combined"


def detect_kind(name: str):
    low = name.lower()
    has_qp = bool(re.search(r"(?:^|[^a-z])(qp|qn|qns|question|questions)(?:[^a-z]|$)", low))
    has_ans = bool(
        re.search(
            r"(?:^|[^a-z])(ans|answer|answers|soln|sol|solution|solutions|ms|as|mark\s*scheme|key)(?:[^a-z]|$)",
            low,
        )
    )
    if has_qp and has_ans:
        return "QP_Ans"
    if has_ans:
        return "Ans"
    if has_qp:
        return "QP"
    return "QP"


def build_plan():
    with open(GRAIL_CATALOG) as f:
        grail = json.load(f)

    plan = []
    chosen = {}

    # 1. JC Prelims (2022-2026)
    for it in grail:
        yr = it.get("year") or 0
        if not (2022 <= yr <= 2026):
            continue
        name = it.get("document_name") or ""
        low = name.lower()
        dt = (it.get("doc_type") or {}).get("name", "")
        if dt not in ("Exam Papers",):
            continue
        if any(k in low for k in EXCLUDE_KW):
            continue
        if any(k in low for k in ["a level", "a-level", "alevel", "tys"]):
            continue
        sc = detect_school(name)
        if not sc:
            continue
        paper = detect_paper(name)
        kind = detect_kind(name)
        key = (sc, yr, paper, kind)
        if key not in chosen or it.get("view_count", 0) > chosen[key].get("view_count", 0):
            chosen[key] = it

    for (sc, yr, paper, kind), it in sorted(chosen.items()):
        rel = Path("JCs") / sc / str(yr) / f"{sc}_{yr}_{paper}_{kind}.pdf"
        plan.append(
            {
                "source": "grail",
                "id": it["id"],
                "url": f"https://api.grail.moe/note/download/{it['id']}",
                "school": sc,
                "year": yr,
                "paper": paper,
                "kind": kind,
                "title": it["document_name"],
                "rel_path": str(rel),
            }
        )

    # 2. GCE A-Level (2021-2025) - authoritative worked solutions
    alevel_ids = [
        # 2021
        (19445, 2021, "P1-3", "Ans_RI"),
        (20573, 2021, "P1-3", "Ans_NJC"),
        # 2022
        (19438, 2022, "P1-3", "Ans_RI"),
        (20574, 2022, "P1-3", "Ans_NJC"),
        # 2023
        (19446, 2023, "P1-3", "Ans_RI"),
        (20575, 2023, "P1-3", "Ans_NJC"),
        # 2024
        (19442, 2024, "P1-3", "Ans_RI"),
        # 2025
        (27467, 2025, "P1", "Ans"),
        (27469, 2025, "P2", "Ans"),
        (27468, 2025, "P3", "Ans"),
    ]
    by_id = {it["id"]: it for it in grail}
    for gid, yr, paper, kind in alevel_ids:
        if gid in by_id:
            it = by_id[gid]
            rel = Path("A-Level") / str(yr) / f"ALevel_{yr}_{paper}_{kind}.pdf"
            plan.append(
                {
                    "source": "grail",
                    "id": gid,
                    "url": f"https://api.grail.moe/note/download/{gid}",
                    "school": "A-Level",
                    "year": yr,
                    "paper": paper,
                    "kind": kind,
                    "title": it["document_name"],
                    "rel_path": str(rel),
                }
            )

    return plan


import threading

_RATE_LOCK = threading.Lock()
_LAST_REQ = 0.0
_MIN_INTERVAL = 0.45  # polite pacing (~2.2 req/s) to avoid HTTP 429


def _pace():
    global _LAST_REQ
    with _RATE_LOCK:
        now = time.monotonic()
        wait = _MIN_INTERVAL - (now - _LAST_REQ)
        if wait > 0:
            time.sleep(wait)
        _LAST_REQ = time.monotonic()


def download_one(item):
    dest = PAPERS_DIR / item["rel_path"]
    if dest.exists() and dest.stat().st_size > 1000:
        return (item, "skipped", dest.stat().st_size)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ctx = ssl.create_default_context()
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    for attempt in range(7):
        try:
            _pace()
            req = urllib.request.Request(item["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=45, context=ctx) as resp:
                data = resp.read()
            if len(data) < 500 or not data[:5].startswith(b"%PDF"):
                raise ValueError(f"Not a valid PDF (size={len(data)}, head={data[:20]!r})")
            tmp = dest.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(dest)
            return (item, "ok", len(data))
        except urllib.error.HTTPError as e:
            if e.code in (429, 403, 503) and attempt < 6:
                ra = e.headers.get("Retry-After")
                delay = float(ra) if (ra and ra.isdigit()) else min(60.0, 5.0 * (2 ** attempt))
                time.sleep(delay)
            elif attempt < 6:
                time.sleep(2.0 * (attempt + 1))
            else:
                return (item, f"error: {e}", 0)
        except Exception as e:
            if attempt < 6:
                time.sleep(2.0 * (attempt + 1))
            else:
                return (item, f"error: {e}", 0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    plan = build_plan()
    print(f"Total planned downloads: {len(plan)}")
    matrix = defaultdict(lambda: defaultdict(int))
    for p in plan:
        matrix[p["school"]][p["year"]] += 1
    years = [2021, 2022, 2023, 2024, 2025, 2026]
    print(f"{'School':<9}" + "".join(f"{y:>6}" for y in years) + "  Total")
    for sc in ["A-Level"] + [s[0] for s in SCHOOLS]:
        counts = [matrix[sc][y] for y in years]
        print(f"{sc:<9}" + "".join(f"{c:>6}" for c in counts) + f"{sum(counts):>7}")

    if args.dry_run:
        return

    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    ok = skipped = err = 0
    total_bytes = 0
    manifest = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(download_one, item) for item in plan]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            item, status, size = fut.result()
            if status in ("ok", "skipped"):
                if status == "ok":
                    ok += 1
                else:
                    skipped += 1
                total_bytes += size
                item["size_bytes"] = size
                item["status"] = "ok"
                manifest.append(item)
            else:
                err += 1
                item["status"] = status
                manifest.append(item)
                print(f"  [ERR] {item['rel_path']}: {status}")
            if i % 50 == 0 or i == len(plan):
                print(f"Progress: {i}/{len(plan)} (ok={ok}, skipped={skipped}, err={err}, {total_bytes/1e6:.1f} MB)")

    manifest.sort(key=lambda x: (x["school"], x["year"], x["paper"], x["kind"]))
    with open(PAPERS_DIR / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"Done! Manifest written to {PAPERS_DIR / 'manifest.json'}")


if __name__ == "__main__":
    main()
