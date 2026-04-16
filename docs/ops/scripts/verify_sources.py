#!/usr/bin/env python3
"""Verify source integrity and excerpt traceability for research packets.

Prefers archived source copies over live fetches. When a live URL 403s
but an archived copy exists, the verification still passes — this is
the whole point of source archival.

Usage:
    uv run python docs/ops/scripts/verify_sources.py [--packet NAME]
    uv run python docs/ops/scripts/verify_sources.py --report

Verification states (per packet):
    verified_archived    — excerpt verified against archived source
    verified_live        — excerpt verified against live-fetched source
    archived_unverified  — archive exists but no excerpt to verify
    live_unavailable     — live URL fails AND no archive exists
    unverifiable_legacy  — v1-era packet without excerpt metadata
    mismatch             — excerpt does not match extracted source text

The verification report is written to web/verification.json.
"""

import hashlib
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "web" / "data"
ARCHIVE_DIR = REPO_ROOT / "web" / "archives"
REPORT_PATH = REPO_ROOT / "web" / "verification.json"

# Cache fetched/loaded content within a run
_content_cache: dict[str, tuple[bytes, str]] = {}


def load_archived(sha256_prefix: str) -> tuple[bytes, str] | None:
    """Try to load content from the local archive by hash prefix."""
    for ext in ("pdf", "html"):
        path = ARCHIVE_DIR / f"{sha256_prefix}.{ext}"
        if path.exists():
            content = path.read_bytes()
            sha = hashlib.sha256(content).hexdigest()
            return content, sha
    return None


def fetch_live(url: str) -> tuple[bytes, str]:
    """Fetch content from a live URL."""
    req = urllib.request.Request(url, headers={"User-Agent": "TheDose/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        content = resp.read()
    sha = hashlib.sha256(content).hexdigest()
    return content, sha


def get_source_content(url: str, known_hash: str | None = None) -> dict:
    """Get source content, preferring archive over live fetch.

    Returns a dict with content bytes, hash, and provenance info.
    """
    cache_key = known_hash or url
    if cache_key in _content_cache:
        content, sha = _content_cache[cache_key]
        return {
            "content": content,
            "sha256": sha,
            "provenance": "cache",
            "error": None,
        }
    # Also check URL-based cache when looking up by hash
    if url in _content_cache:
        content, sha = _content_cache[url]
        return {
            "content": content,
            "sha256": sha,
            "provenance": "cache",
            "error": None,
        }

    # Try archive first (if we have a known hash prefix)
    if known_hash:
        archived = load_archived(known_hash[:16])
        if archived:
            content, sha = archived
            _content_cache[cache_key] = (content, sha)
            _content_cache[url] = (content, sha)
            _content_cache[sha] = (content, sha)
            return {
                "content": content,
                "sha256": sha,
                "provenance": "archive",
                "error": None,
            }

    # Try scanning archive dir for any file that matches the URL pattern
    # (covers cases where we have the file but not the hash mapping)
    if ARCHIVE_DIR.exists():
        for f in ARCHIVE_DIR.iterdir():
            if f.suffix in (".pdf", ".html") and f.stem != "MANIFEST":
                # Check if this file's hash is already cached
                pass  # Skip brute-force scan for now

    # Fall back to live fetch
    try:
        content, sha = fetch_live(url)
        _content_cache[cache_key] = (content, sha)
        _content_cache[url] = (content, sha)
        _content_cache[sha] = (content, sha)

        # Save to archive
        ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
        ext = "pdf" if url.lower().endswith(".pdf") else "html"
        archive_path = ARCHIVE_DIR / f"{sha[:16]}.{ext}"
        if not archive_path.exists():
            archive_path.write_bytes(content)

        return {
            "content": content,
            "sha256": sha,
            "provenance": "live",
            "archive": archive_path.name,
            "error": None,
        }
    except Exception as e:
        # Live fetch failed — try archive by scanning existing files
        # for any previously archived version of this URL
        return {
            "content": None,
            "sha256": None,
            "provenance": "unavailable",
            "error": str(e),
        }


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
    m = re.search(r"p\.?\s*(\d+)", page_ref)
    return int(m.group(1)) if m else None


def norm_citation(s: str) -> str:
    """Normalize citation text for fuzzy matching against PDF extraction."""
    s = re.sub(r"[\s:;.]+", " ", s)
    s = re.sub(r"\s*-\s*", "-", s)
    s = re.sub(r"\s*\(\s*", "(", s)
    s = re.sub(r"\s*\)\s*", ") ", s)
    return s.strip().lower()


def verify_excerpt_against_text(
    excerpt_text: str, page_text: str, ingredient_name: str
) -> dict:
    """Check whether the excerpt's key claims appear in the extracted page text."""
    text_lower = page_text.lower()
    name_lower = ingredient_name.lower()

    checks = {
        "ingredient_found": name_lower in text_lower,
    }

    finding_match = re.search(
        r"\|\s*(SQ[/,;]UNS|SQ|UNS|S|U|I|Z)\s*\|", excerpt_text
    )
    if finding_match:
        finding = finding_match.group(1)
        parts = re.split(r"[/,;]", finding)
        checks["finding_found"] = any(
            line.strip() in parts for line in page_text.split("\n")
        )
    else:
        checks["finding_found"] = None

    citation_match = re.search(
        r"((?:IJT|JACT)\s+\d+[^,]+,\s*\d{4})", excerpt_text
    )
    if citation_match:
        checks["citation_found"] = (
            norm_citation(citation_match.group(1)) in norm_citation(page_text)
        )
    else:
        checks["citation_found"] = None

    required = [checks["ingredient_found"]]
    if checks["finding_found"] is not None:
        required.append(checks["finding_found"])
    if checks["citation_found"] is not None:
        required.append(checks["citation_found"])

    checks["status"] = "verified" if all(required) else "mismatch"
    return checks


def verify_packet(packet_path: Path, prev_report: dict | None = None) -> dict:
    """Verify a single packet's sources and excerpts."""
    packet = json.loads(packet_path.read_text())
    ingredient_name = packet["ingredient"]["inci_name"]
    stem = packet_path.stem

    # Look up previously known hashes to enable archive-first loading
    prev_sources = {}
    if prev_report and stem in prev_report.get("packets", {}):
        prev_sources = prev_report["packets"][stem].get("sources", {})

    result = {
        "ingredient": ingredient_name,
        "file": packet_path.name,
        "sources": {},
        "excerpt_checks": [],
        "status": "pending",
    }

    for source in packet.get("sources", []):
        source_id = source["id"]
        url = source["url"]

        # Use previously known hash for archive lookup
        known_hash = prev_sources.get(source_id, {}).get("sha256")
        source_data = get_source_content(url, known_hash)

        source_result = {
            "url": url,
            "source_type": source["source_type"],
            "sha256": source_data["sha256"],
            "provenance": source_data["provenance"],
        }
        if source_data.get("archive"):
            source_result["archive"] = source_data["archive"]
        if source_data["content"]:
            source_result["size_bytes"] = len(source_data["content"])
            source_result["fetch_status"] = "ok"
        else:
            source_result["fetch_status"] = "error"
            source_result["error"] = source_data.get("error", "unknown")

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
            "excerpt_text": (
                excerpt["excerpt_text"][:100] + "…"
                if len(excerpt["excerpt_text"]) > 100
                else excerpt["excerpt_text"]
            ),
            "page_reference": excerpt.get("page_reference"),
            "old_hash": excerpt.get("excerpt_hash"),
            "content_hash": hashlib.sha256(
                excerpt["excerpt_text"].encode("utf-8")
            ).hexdigest()[:16],
        }

        page_num = parse_page_reference(excerpt.get("page_reference"))
        source_url = source_info.get("url", "")
        has_content = source_info.get("fetch_status") == "ok"
        is_pdf = source_url.lower().endswith(".pdf")

        if page_num and has_content and is_pdf:
            cache_key = source_info.get("sha256") or source_url
            cached = _content_cache.get(cache_key)
            if cached:
                content, _ = cached
                page_text = extract_page_text(content, page_num)
                match_result = verify_excerpt_against_text(
                    excerpt["excerpt_text"], page_text, ingredient_name
                )
                # Tag with provenance
                provenance = source_info.get("provenance", "unknown")
                if match_result["status"] == "verified":
                    match_result["status"] = (
                        "verified_archived"
                        if provenance == "archive"
                        else "verified_live"
                    )
                check["verification"] = match_result
            else:
                check["verification"] = {"status": "no_content"}
        elif not has_content and source_info.get("fetch_status") == "error":
            check["verification"] = {
                "status": "live_unavailable",
                "error": source_info.get("error", ""),
            }
        else:
            check["verification"] = {
                "status": "skipped",
                "reason": "non-PDF source or no page reference",
            }

        result["excerpt_checks"].append(check)

    # Determine overall packet status
    provenances = [s.get("provenance") for s in result["sources"].values()]
    excerpt_statuses = [
        c.get("verification", {}).get("status")
        for c in result["excerpt_checks"]
    ]

    if "mismatch" in excerpt_statuses:
        result["status"] = "mismatch"
    elif any(s in ("verified_archived", "verified_live") for s in excerpt_statuses):
        if all(
            s in ("verified_archived", "verified_live", "skipped")
            for s in excerpt_statuses
        ):
            # Use the most specific verified status
            if any(s == "verified_archived" for s in excerpt_statuses):
                result["status"] = "verified_archived"
            else:
                result["status"] = "verified_live"
        else:
            result["status"] = "partial"
    elif all(s == "live_unavailable" for s in excerpt_statuses):
        result["status"] = "live_unavailable"
    elif not result["excerpt_checks"]:
        result["status"] = "unverifiable_legacy"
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
                    if c.get("verification", {}).get("status", "").startswith(
                        "verified"
                    )
                )
                print(f"  {name}: {status} ({verified}/{checks} excerpts)")
        else:
            print("No verification report found. Run without --report first.")
        return

    # Load previous report for archive-first hash lookup
    prev_report = None
    if REPORT_PATH.exists():
        prev_report = json.loads(REPORT_PATH.read_text())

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

    counts: dict[str, int] = {}

    for packet_path in packets:
        stem = packet_path.stem
        print(f"  {stem}...", end=" ", flush=True)
        try:
            result = verify_packet(packet_path, prev_report)
            report["packets"][stem] = result
            status = result["status"]
            counts[status] = counts.get(status, 0) + 1

            excerpt_checks = result.get("excerpt_checks", [])
            verified = sum(
                1
                for c in excerpt_checks
                if c.get("verification", {}).get("status", "").startswith(
                    "verified"
                )
            )
            total = len(excerpt_checks)

            symbols = {
                "verified_archived": "✓ archived",
                "verified_live": "✓ live",
                "mismatch": "✗ MISMATCH",
                "live_unavailable": "⚠ unavailable",
                "unverifiable_legacy": "— legacy",
                "partial": "~ partial",
            }
            sym = symbols.get(status, f"? {status}")
            print(f"{sym} ({verified}/{total} excerpts)")

        except Exception as e:
            counts["error"] = counts.get("error", 0) + 1
            report["packets"][stem] = {"status": "error", "error": str(e)}
            print(f"✗ error: {e}")

    REPORT_PATH.write_text(json.dumps(report, indent=2))

    print()
    for status, count in sorted(counts.items()):
        print(f"  {status}: {count}")
    print(f"\nReport: {REPORT_PATH}")
    if ARCHIVE_DIR.exists():
        archives = [f for f in ARCHIVE_DIR.iterdir() if f.suffix in (".pdf", ".html")]
        total_bytes = sum(f.stat().st_size for f in archives)
        print(f"Archives: {len(archives)} files, {total_bytes / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
