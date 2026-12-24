#!/usr/bin/env python3
"""
Fetch the official SEAB H2 Chemistry syllabus PDFs:
  - Current syllabus: 9476 (2026 onwards)
  - Previous syllabus: 9729 (up to 2025, private candidates 2026)
Saves them to syllabus/9476_y26_sy.pdf and syllabus/9729_y26_sy.pdf.
"""
import re
import ssl
import urllib.request
from pathlib import Path

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Chemistry")
SYLLABUS_DIR = BASE_DIR / "syllabus"
SYLLABUS_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
}

CTX = ssl.create_default_context()


def fetch_bytes(url: str, timeout: int = 25):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        return resp.read(), resp.geturl()


def try_download_pdf(urls, dest: Path) -> bool:
    for url in urls:
        try:
            data, final_url = fetch_bytes(url)
            if data[:4] == b"%PDF" and len(data) > 50_000:
                dest.write_bytes(data)
                print(f"OK   {dest.name} ({len(data)/1024:.1f} KB) <- {final_url}")
                return True
            else:
                print(f"SKIP {url} (not PDF, len={len(data)})")
        except Exception as e:
            print(f"MISS {url} ({e})")
    return False


def discover_seab_links(page_url: str, code: str):
    found = []
    try:
        html_bytes, _ = fetch_bytes(page_url)
        html = html_bytes.decode("utf-8", errors="ignore")
        for m in re.finditer(
            r'href=["\']([^"\']*' + re.escape(code) + r'[^"\']*\.pdf[^"\']*)["\']',
            html,
            re.IGNORECASE,
        ):
            href = m.group(1)
            if href.startswith("/"):
                href = "https://www.seab.gov.sg" + href
            if href not in found:
                found.append(href)
    except Exception as e:
        print(f"Page fetch failed {page_url}: {e}")
    return found


def main():
    school_2026 = "https://www.seab.gov.sg/gce-a-level/a-level-syllabuses-examined-for-school-candidates-2026/"
    private_2026 = "https://www.seab.gov.sg/gce-a-level/a-level-syllabuses-examined-for-private-candidates-2026/"

    links_9476 = discover_seab_links(school_2026, "9476") + discover_seab_links(private_2026, "9476")
    links_9729 = discover_seab_links(school_2026, "9729") + discover_seab_links(private_2026, "9729")

    print("Discovered 9476 links:", links_9476)
    print("Discovered 9729 links:", links_9729)

    ok_9476 = try_download_pdf(links_9476, SYLLABUS_DIR / "9476_y26_sy.pdf")
    ok_9729 = try_download_pdf(links_9729, SYLLABUS_DIR / "9729_y26_sy.pdf")
    print(f"\nSummary: 9476={ok_9476}, 9729={ok_9729}")


if __name__ == "__main__":
    main()
