#!/usr/bin/env python3
"""
Parse both official SEAB H2 Chemistry syllabus PDFs:
  - syllabus/9476_y26_sy.pdf (Current syllabus 9476, 2026+)
  - syllabus/9729_y26_sy.pdf (Previous syllabus 9729, up to 2025 / private 2026)
Saves syllabus/syllabus_reference.json and prints the official Content Overview.
"""
import json
import re
from pathlib import Path
import fitz

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Chemistry")
SYLLABUS_DIR = BASE_DIR / "syllabus"


def extract_overview_and_headings(pdf_name: str, code: str):
    doc = fitz.open(str(SYLLABUS_DIR / pdf_name))
    pages = [p.get_text("text") or "" for p in doc]
    doc.close()

    overview_text = ""
    for i, txt in enumerate(pages):
        if "CONTENT OVERVIEW" in txt:
            overview_text = "\n".join(pages[i : min(i + 3, len(pages))])
            break

    # Extract numbered topic headings from Subject Content section
    start_idx = 0
    end_idx = len(pages)
    for i, txt in enumerate(pages):
        if i >= 8 and "SUBJECT CONTENT" in txt:
            start_idx = i
            break
    for i in range(start_idx + 1, len(pages)):
        if re.search(r"^\s*PRACTICAL\s+ASSESSMENT\b", pages[i], re.MULTILINE):
            end_idx = i
            break

    full = "\n".join(pages[start_idx:end_idx])
    # Collect lines before "Content"
    lines = [ln.strip() for ln in full.splitlines() if ln.strip()]
    topics = []
    cur_section = ""
    for idx, ln in enumerate(lines):
        if re.match(r"^(?:CORE\s+IDEA|EXTENSION\s+TOPICS?)\b", ln, re.IGNORECASE):
            cur_section = ln
        if ln == "Content":
            # Look back up to 5 lines for heading
            hdr = []
            for back in range(1, min(6, idx + 1)):
                cand = lines[idx - back]
                if re.match(r"^(?:CORE\s+IDEA|EXTENSION\s+TOPICS?|\d{4}\s+CHEMISTRY|SUBJECT\s+CONTENT)", cand, re.IGNORECASE):
                    break
                if re.fullmatch(r"\d{1,2}", cand) and back >= 3:
                    break
                hdr.insert(0, cand)
            title = " ".join(hdr).strip()
            topics.append({"section": cur_section, "title": title})

    return {
        "code": code,
        "overview_excerpt": overview_text[:3000],
        "topic_count": len(topics),
        "topics": topics,
    }


def main():
    ref = {
        "9476": extract_overview_and_headings("9476_y26_sy.pdf", "9476"),
        "9729": extract_overview_and_headings("9729_y26_sy.pdf", "9729"),
    }
    out = SYLLABUS_DIR / "syllabus_reference.json"
    out.write_text(json.dumps(ref, indent=2))
    print(f"Wrote {out}")
    for code in ("9476", "9729"):
        print(f"\n=== {code} ({ref[code]['topic_count']} content blocks) ===")
        for i, t in enumerate(ref[code]["topics"], 1):
            print(f"  {i:2d}. [{t['section']}] {t['title']}")


if __name__ == "__main__":
    main()
