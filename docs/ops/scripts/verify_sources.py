#!/usr/bin/env python3
"""Verify source integrity and excerpt traceability for research packets.

Fetches source documents, computes content hashes, extracts text from
cited pages, and fuzzy-matches excerpt claims against extracted text.

Usage:
    uv run python docs/ops/scripts/verify_sources.py [--packet NAME]
    uv run python docs/ops/scripts/verify_sources.py --report

The verification report is written to web/verification.json.
"""

import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "web" / "data"
ARCHIVE_DIR = REPO_ROOT / "web" / "archives"
REPORT_PATH = REPO_ROOT / "web" / "verification.json"

# Cache fetched URLs within a run to avoid re-downloading shared sources
_fetch_cache: dict[str, tuple[bytes, str]] = {}


def fetch_and_hash(url: str) -> tuple[bytes, str]:
    if url in _fetch_cache:
        return _fetch_cache[url]
    req = urllib.request.Request(url, headers={"User-Agent": "TheDose/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        content = resp.read()
    sha = hashlib.sha256(content).hexdigest()
    _fetch_cache[url] = (content, sha)
    return content, sha


def extract_page_text(pdf_bytes: bytes, page_num: int) -> str:
    """Extract text from a specific 1-indexed page of a PDF."""
    import fitz

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if page_num < 1 or page_num > len(doc):
        return ""
    page = doc[page_num - 1]
    return page.get_text()


def parse_page_reference(page_ref: str | None) -> int | None:
    """Extract page number from a page reference like 'QRT-..., p. 78'."""
    if not page_ref:
        return None
    import re

    m = re.search(r"p\.?\s*(\d+)", page_ref)
    return int(m.group(1)) if m else None


def verify_excerpt_against_text(
    excerpt_text: str, page_text: str, ingredient_name: str
) -> dict:
    """Check whether the excerpt's key claims appear in the extracted page text.

    Returns a dict with match details and a pass/fail status.
    The QRT PDF extracts as sequential lines (ingredient -> finding -> citation),
    so we check for the presence of key tokens rather than exact string match.
    """
    text_lower = page_text.lower()
    name_lower = ingredient_name.lower()

    checks = {
        "ingredient_found": name_lower in text_lower,
    }

    # Extract the finding letter (S, SQ, UNS, etc.) from the excerpt
    import re

    finding_match = re.search(
        r"\|\s*(SQ[/,]UNS|SQ|UNS|S|U|I|Z)\s*\|", excerpt_text
    )
    if finding_match:
        finding = finding_match.group(1)
        # For split findings like "SQ/UNS", check for either part
        parts = re.split(r"[/,]", finding)
        checks["finding_found"] = any(
            line.strip() in parts for line in page_text.split("\n")
        )
    else:
        checks["finding_found"] = None

    # Check for citation text (e.g., "IJT 24(S5):1-31, 2005")
    citation_match = re.search(
        r"((?:IJT|JACT)\s+\d+[^,]+,\s*\d{4})", excerpt_text
    )
    if citation_match:
        citation_fragment = citation_match.group(1)
        # Normalize: collapse whitespace, strip colons/semicolons/dashes
        # that vary between hand-typed excerpts and PDF text extraction
        def norm(s: str) -> str:
            s = re.sub(r"[\s:;.]+", " ", s)
            s = re.sub(r"\s*-\s*", "-", s)
            s = re.sub(r"\s*\(\s*", "(", s)
            s = re.sub(r"\s*\)\s*", ") ", s)
            return s.strip().lower()

        checks["citation_found"] = norm(citation_fragment) in norm(page_text)
    else:
        checks["citation_found"] = None

    # Overall status
    required = [checks["ingredient_found"]]
    if checks["finding_found"] is not None:
        required.append(checks["finding_found"])
    if checks["citation_found"] is not None:
        required.append(checks["citation_found"])

    checks["status"] = "verified" if all(required) else "mismatch"
    return checks


def verify_packet(packet_path: Path) -> dict:
    """Verify a single packet's sources and excerpts."""
    packet = json.loads(packet_path.read_text())
    ingredient_name = packet["ingredient"]["inci_name"]
    result = {
        "ingredient": ingredient_name,
        "file": packet_path.name,
        "sources": {},
        "excerpt_checks": [],
        "status": "pending",
    }

    source_map = {s["id"]: s for s in packet.get("sources", [])}

    for source in packet.get("sources", []):
        source_id = source["id"]
        url = source["url"]
        source_result = {"url": url, "source_type": source["source_type"]}

        try:
            content, sha256 = fetch_and_hash(url)
            source_result["sha256"] = sha256
            source_result["size_bytes"] = len(content)
            source_result["fetch_status"] = "ok"

            # Archive the content
            ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
            ext = "pdf" if url.lower().endswith(".pdf") else "html"
            archive_path = ARCHIVE_DIR / f"{sha256[:16]}.{ext}"
            if not archive_path.exists():
                archive_path.write_bytes(content)
            source_result["archive"] = archive_path.name

        except Exception as e:
            source_result["fetch_status"] = "error"
            source_result["error"] = str(e)

        result["sources"][source_id] = source_result

    # Verify excerpts from regulatory entries
    for entry in packet.get("regulatory_entries", []):
        excerpt = entry.get("support_excerpt")
        if not excerpt:
            continue

        source_id = entry.get("source_id", "")
        source_info = result["sources"].get(source_id, {})
        check = {
            "source_id": source_id,
            "excerpt_text": excerpt["excerpt_text"][:100] + "…"
            if len(excerpt["excerpt_text"]) > 100
            else excerpt["excerpt_text"],
            "page_reference": excerpt.get("page_reference"),
            "old_hash": excerpt.get("excerpt_hash"),
        }

        # Compute real excerpt hash
        real_hash = hashlib.sha256(
            excerpt["excerpt_text"].encode("utf-8")
        ).hexdigest()[:16]
        check["content_hash"] = real_hash

        # Try to verify against extracted PDF text
        page_num = parse_page_reference(excerpt.get("page_reference"))
        if (
            page_num
            and source_info.get("fetch_status") == "ok"
            and source_info.get("url", "").lower().endswith(".pdf")
        ):
            url = source_info["url"]
            content, _ = _fetch_cache.get(url, (None, None))
            if content:
                page_text = extract_page_text(content, page_num)
                match_result = verify_excerpt_against_text(
                    excerpt["excerpt_text"], page_text, ingredient_name
                )
                check["verification"] = match_result
            else:
                check["verification"] = {"status": "no_content"}
        else:
            check["verification"] = {
                "status": "skipped",
                "reason": "non-PDF source or no page reference",
            }

        result["excerpt_checks"].append(check)

    # Overall status
    fetch_statuses = [
        s.get("fetch_status") for s in result["sources"].values()
    ]
    excerpt_statuses = [
        c.get("verification", {}).get("status") for c in result["excerpt_checks"]
    ]

    if "error" in fetch_statuses:
        result["status"] = "fetch_error"
    elif "mismatch" in excerpt_statuses:
        result["status"] = "mismatch"
    elif all(s == "verified" for s in excerpt_statuses if s not in ("skipped", "no_content")):
        result["status"] = "verified" if any(s == "verified" for s in excerpt_statuses) else "unverifiable"
    else:
        result["status"] = "partial"

    return result


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Verify source traceability")
    parser.add_argument("--packet", help="Verify a single packet by stem name")
    parser.add_argument(
        "--report", action="store_true", help="Show existing report summary"
    )
    args = parser.parse_args()

    if args.report:
        if REPORT_PATH.exists():
            report = json.loads(REPORT_PATH.read_text())
            print(f"Last run: {report['verified_at']}")
            for name, r in report["packets"].items():
                status = r["status"]
                checks = len(r.get("excerpt_checks", []))
                verified = sum(
                    1
                    for c in r.get("excerpt_checks", [])
                    if c.get("verification", {}).get("status") == "verified"
                )
                print(f"  {name}: {status} ({verified}/{checks} excerpts verified)")
        else:
            print("No verification report found. Run without --report first.")
        return

    packets = []
    if args.packet:
        p = DATA_DIR / f"{args.packet}.json"
        if not p.exists():
            print(f"Packet not found: {p}")
            sys.exit(1)
        packets = [p]
    else:
        packets = sorted(DATA_DIR.glob("*.json"))

    print(f"Verifying {len(packets)} packets...")
    print()

    report = {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "packets": {},
    }

    verified_count = 0
    error_count = 0

    for packet_path in packets:
        stem = packet_path.stem
        print(f"  {stem}...", end=" ", flush=True)
        try:
            result = verify_packet(packet_path)
            report["packets"][stem] = result

            status = result["status"]
            excerpt_checks = result.get("excerpt_checks", [])
            verified_excerpts = sum(
                1
                for c in excerpt_checks
                if c.get("verification", {}).get("status") == "verified"
            )
            total_excerpts = len(excerpt_checks)

            if status == "verified":
                verified_count += 1
                print(f"✓ verified ({verified_excerpts}/{total_excerpts} excerpts)")
            elif status == "fetch_error":
                error_count += 1
                print(f"✗ fetch error")
            elif status == "mismatch":
                error_count += 1
                print(f"✗ MISMATCH ({verified_excerpts}/{total_excerpts} excerpts)")
            else:
                print(f"~ {status} ({verified_excerpts}/{total_excerpts} excerpts)")
        except Exception as e:
            error_count += 1
            report["packets"][stem] = {"status": "error", "error": str(e)}
            print(f"✗ error: {e}")

    # Write report
    REPORT_PATH.write_text(json.dumps(report, indent=2))

    print()
    print(f"Results: {verified_count} verified, {error_count} errors, {len(packets) - verified_count - error_count} other")
    print(f"Report: {REPORT_PATH}")
    if ARCHIVE_DIR.exists():
        archives = list(ARCHIVE_DIR.iterdir())
        total_bytes = sum(f.stat().st_size for f in archives)
        print(f"Archives: {len(archives)} files, {total_bytes / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
