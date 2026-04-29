#!/usr/bin/env python3
"""Verify source integrity and excerpt traceability for research packets.

Prefers archived source copies over live fetches. When a live URL 403s
but an archived copy exists, the verification still passes — this is
the whole point of source archival.

Usage:
    python -m thedose.ops.verify_sources [--packet NAME]
    python -m thedose.ops.verify_sources --report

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
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def _candidate_workspace_roots() -> list[Path]:
    """Return likely workspace roots for source-tree and installed runs."""
    cwd = Path.cwd().resolve()
    candidates = [cwd, *cwd.parents]

    # Source-tree fallback: src/thedose/ops/verify_sources.py sits under the
    # repository root, but installed wheels live under site-packages. Checking
    # both keeps the historical repo-script workflow and packaged CLI workflow.
    module_path = Path(__file__).resolve()
    candidates.extend(module_path.parents)
    return candidates


def _discover_workspace_root() -> Path:
    """Find the workspace containing research/ and web/ verification state."""
    env_root = os.environ.get("THEDOSE_REPO_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()

    for root in _candidate_workspace_roots():
        if (root / "research").is_dir() and (root / "web").is_dir():
            return root

    # If neither the cwd nor source-tree parents look like a TheDose
    # workspace, let the normal file reads/writes fail against cwd with a
    # concrete path rather than silently anchoring to site-packages.
    return Path.cwd().resolve()


REPO_ROOT = _discover_workspace_root()
PACKET_DIR = REPO_ROOT / "research"
ARCHIVE_DIR = REPO_ROOT / "web" / "archives"
REPORT_PATH = REPO_ROOT / "web" / "verification.json"

# Cache fetched/loaded content within a run
_content_cache: dict[str, tuple[bytes, str]] = {}


# --------------------------------------------------------------------------- #
# R2 storage layer (optional; graceful degradation if not configured)
# --------------------------------------------------------------------------- #
# If R2 env vars are present, new live fetches are also uploaded to the R2
# primary bucket with content-addressed key archives/{sha256}.{ext}. Reads
# check local first (fast, 90-day grace period), then R2 if available. If
# neither, fall through to live fetch.

_r2_storage = None


def _get_r2_storage():
    """Return an R2Storage instance if configured, else None."""
    global _r2_storage
    if _r2_storage is not None:
        return _r2_storage

    if not os.environ.get("R2_ACCOUNT_ID"):
        return None

    try:
        # Local import so this script still runs without boto3 when R2 isn't configured
        sys.path.insert(0, str(REPO_ROOT / "src"))
        from thedose.infrastructure.r2_storage import R2Storage  # type: ignore

        _r2_storage = R2Storage()
        return _r2_storage
    except Exception as e:
        print(f"[!] R2 configured but could not initialize: {e}", file=sys.stderr)
        return None


def load_archived(sha256_prefix: str, full_sha: str | None = None) -> tuple[bytes, str] | None:
    """Try to load archived content.

    Checks local archive first (by 16-char prefix, legacy scheme), then R2
    (by full sha256, if available). Graceful degradation: R2 lookup only
    happens if R2_ACCOUNT_ID is set and the full sha is known.
    """
    # Local first (fast, 90-day grace period per docs/ops/r2_retention_policy.md)
    for ext in ("pdf", "html"):
        path = ARCHIVE_DIR / f"{sha256_prefix}.{ext}"
        if path.exists():
            content = path.read_bytes()
            sha = hashlib.sha256(content).hexdigest()
            return content, sha

    # R2 fallback (only if we have the full sha256)
    storage = _get_r2_storage()
    if storage is not None and full_sha:
        for ext in ("pdf", "html"):
            key = f"archives/{full_sha}.{ext}"
            try:
                content = storage.get_object(
                    bucket=storage.config.primary_bucket, key=key
                )
                sha = hashlib.sha256(content).hexdigest()
                return content, sha
            except Exception:
                continue  # try next extension, or fall through to None

    return None


def upload_to_r2(content: bytes, sha: str, url: str) -> bool:
    """Upload content to R2 primary bucket. Returns True on success.

    Best-effort: R2 unavailable or upload errors do not break verification.
    The local archive still serves during the 90-day grace period.
    """
    storage = _get_r2_storage()
    if storage is None:
        return False

    ext = "pdf" if url.lower().endswith(".pdf") else "html"
    key = f"archives/{sha}.{ext}"
    content_type = "application/pdf" if ext == "pdf" else "text/html"

    try:
        # head_object is cheap; skip upload if already present
        existing = storage.head_object(
            bucket=storage.config.primary_bucket, key=key
        )
        if existing is not None:
            return True

        storage.put_object(
            bucket=storage.config.primary_bucket,
            key=key,
            content=content,
            content_type=content_type,
            expected_sha256=sha,
        )
        return True
    except Exception as e:
        print(f"[!] R2 upload failed for {key}: {e}", file=sys.stderr)
        return False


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

    # Try archive first (local by 16-char prefix, then R2 by full sha256)
    if known_hash:
        archived = load_archived(known_hash[:16], full_sha=known_hash)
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

        # Save to local archive (legacy 16-char prefix scheme)
        ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
        ext = "pdf" if url.lower().endswith(".pdf") else "html"
        archive_path = ARCHIVE_DIR / f"{sha[:16]}.{ext}"
        if not archive_path.exists():
            archive_path.write_bytes(content)

        # Best-effort upload to R2 primary bucket (content-addressed full sha256).
        # Failures here are logged but do not fail verification — local copy
        # remains authoritative during the 90-day grace period.
        r2_uploaded = upload_to_r2(content, sha, url)

        return {
            "content": content,
            "sha256": sha,
            "provenance": "live",
            "archive": archive_path.name,
            "r2_uploaded": r2_uploaded,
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


def extract_pdf_all_pages(pdf_bytes: bytes) -> list[str]:
    """Return per-page text for a PDF as a 1-indexed list (index 0 is blank)."""
    import fitz

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    return [""] + [doc[i].get_text() for i in range(len(doc))]


def extract_html_text(html_bytes: bytes) -> str:
    """Return visible text from HTML content.

    Crude but sufficient for substring verification: strips tags and
    collapses whitespace. Intentionally not a full HTML parser.
    """
    try:
        html = html_bytes.decode("utf-8", errors="replace")
    except Exception:
        html = html_bytes.decode("latin-1", errors="replace")
    # Strip script/style blocks entirely
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    # Strip all tags
    text = re.sub(r"<[^>]+>", " ", html)
    # Decode common HTML entities
    text = (
        text.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
        .replace("&nbsp;", " ")
    )
    text = re.sub(r"\s+", " ", text)
    return text


def parse_page_reference(page_ref: str | None) -> int | None:
    """Extract page number from a page reference like 'QRT-..., p. 78'.

    Returns None for descriptive references (e.g., "QRT-..., Salicylic Acid row").
    Downstream callers fall back to document-scope verification in that case.
    """
    if not page_ref:
        return None
    m = re.search(r"\bp\.?\s*(\d+)\b", page_ref, re.IGNORECASE)
    return int(m.group(1)) if m else None


def normalize_for_match(s: str) -> str:
    """Normalize text for robust substring matching across PDF rendering drift.

    Collapses whitespace, unifies hyphen/dash variants, lowercases. Preserves
    enough structure that genuine paraphrase still fails.
    """
    # Unify all dash-like characters to a single hyphen
    s = re.sub(r"[\u2010-\u2015\u2212\-]+", "-", s)
    # Collapse all whitespace to single space
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def norm_citation(s: str) -> str:
    """Normalize citation text for fuzzy matching against PDF extraction.

    Unifies Unicode dash variants (U+2010 hyphen, U+2011 non-breaking
    hyphen, U+2013 en-dash, U+2014 em-dash, U+2015 horizontal bar,
    U+2212 minus) to ASCII hyphen — necessary because CIR QRT PDFs
    inconsistently use en-dashes vs hyphens in citation page ranges
    (e.g., "1‐50" vs "1-50"). Without this, agents have to manually
    carry the exact dash variant in their excerpt, which is brittle
    and a recurring authoring error (surfaced by Aloe Barbadensis Leaf
    Extract agent in Tranche 2 sub-batch 4).
    """
    # Unify all dash-like characters to ASCII hyphen FIRST
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", s)
    s = re.sub(r"[\s:;.]+", " ", s)
    s = re.sub(r"\s*-\s*", "-", s)
    s = re.sub(r"\s*\(\s*", "(", s)
    s = re.sub(r"\s*\)\s*", ") ", s)
    return s.strip().lower()


def verify_excerpt_against_text(
    excerpt_text: str,
    haystack_text: str,
    ingredient_name: str,
    accepted_aliases: list[str] | None = None,
) -> dict:
    """Check whether the excerpt's key claims appear in the haystack text.

    The haystack can be a single PDF page, a full PDF document, or the
    visible text of an HTML page. This function does not impose a tier —
    the caller decides whether a successful match is page-specific or
    document-scope.

    Uses two-pass matching: strict literal first, then a normalized pass
    that unifies whitespace and hyphen variants to survive PDF rendering
    drift. Genuine paraphrases still fail both passes.

    The `ingredient_found` check accepts the canonical INCI name OR any
    of the `accepted_aliases` (typically the packet's `common_names`).
    This handles cases where the source uses a known synonym, trade name,
    or chemical-name form rather than the cosmetic INCI:
      - "DESM" instead of "Diethylhexyl Syringylidenemalonate"
      - "Iron oxide" (singular) instead of "IRON OXIDES" (plural INCI)
      - Greek "β-Carotene" instead of Latin "BETA-CAROTENE"
    Without alias support, these produce false-mismatch verification
    statuses on packets that ARE properly source-backed (Codex P2
    finding on PR #5; cases: Iron Oxides, Beta-Carotene, DESM).
    """
    hay_lower = haystack_text.lower()
    hay_norm = normalize_for_match(haystack_text)

    # Codex P1 (PR #5 + #6, 4th review pass): alias substring matching can
    # silently promote unrelated text to "verified" when an alias is short
    # or appears as a fragment of unrelated words. Examples:
    #   - common_names=["OT"] (Ethylhexyl Triazone) matches "totally"
    #   - common_names=["HA"] matches "behavioral"
    #   - common_names=["D5"] matches "version d5.1"
    # Without token-boundary enforcement, ingredient_found=True alone
    # (when finding/citation checks are absent) returns status=verified —
    # weakening the verification gate. Fix:
    #   1. Skip aliases ≤2 characters (too short for safe matching)
    #   2. Use word-boundary matching for ALL candidates (including the
    #      canonical INCI, since even full INCI names like "WATER" could
    #      collide with substrings like "underwater" in unrelated contexts)
    #
    # Token boundaries are non-alphanumeric or string start/end. This
    # uses regex lookarounds rather than \b because some INCIs/aliases
    # contain characters \b doesn't treat as word chars (slashes, plus
    # signs in "PEG-40", etc.).
    def _matches_with_token_boundary(needle: str, hay: str) -> bool:
        if not needle:
            return False
        # Use regex lookarounds for token-boundary semantics that work
        # across non-word characters (numbers, hyphens, slashes).
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(needle.lower())
            + r"(?![a-z0-9])"
        )
        return bool(re.search(pattern, hay))

    candidate_names = [ingredient_name] + list(accepted_aliases or [])
    ingredient_found = False
    for candidate in candidate_names:
        if not candidate:
            continue
        # Skip ultra-short candidates: 2-char strings like "HA", "OT" are
        # too prone to collision with unrelated text fragments.
        if len(candidate.strip()) <= 2:
            continue
        c_lower = candidate.lower()
        c_norm = normalize_for_match(candidate)
        if (
            _matches_with_token_boundary(c_lower, hay_lower)
            or _matches_with_token_boundary(c_norm, hay_norm)
        ):
            ingredient_found = True
            break

    checks = {
        "ingredient_found": ingredient_found,
    }

    finding_match = re.search(
        r"\|\s*(SQ[/,;]UNS|SQ|UNS|S|U|I|Z)\s*\|", excerpt_text
    )
    if finding_match:
        finding = finding_match.group(1)
        parts = [p.strip() for p in re.split(r"[/,;]", finding)]
        # A finding code is present in the haystack if any line contains one
        # of the parts as a standalone token (bounded by pipes or whitespace).
        checks["finding_found"] = any(
            re.search(rf"[|\s]{re.escape(p)}[|\s]", haystack_text) is not None
            for p in parts if p
        )
    else:
        checks["finding_found"] = None

    citation_match = re.search(
        r"((?:IJT|JACT)\s+\d+[^,]+,\s*\d{4})", excerpt_text
    )
    if citation_match:
        checks["citation_found"] = (
            norm_citation(citation_match.group(1)) in norm_citation(haystack_text)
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


def find_verifying_page(
    pdf_pages: list[str],
    excerpt_text: str,
    ingredient_name: str,
    exclude_page: int,
    accepted_aliases: list[str] | None = None,
) -> int | None:
    """Find a page where the full excerpt ACTUALLY VERIFIES, not just a page
    where the ingredient name appears.

    This is the difference between "metadata drift" (excerpt is real, just
    pointed at the wrong page) and "mismatch" (excerpt doesn't support the
    claim anywhere in the document). Emitting page_drift_flagged requires
    the stronger evidence: run verify_excerpt_against_text against the
    candidate page, and only surface the candidate if it would verify.

    Without this check, a multi-page CIR report that mentions the ingredient
    in a TOC, chapter intro, or bibliography would look like "repairable
    drift" when the excerpt is actually a true mismatch.
    """
    # Same token-boundary + length-floor discipline as
    # verify_excerpt_against_text: skip ≤2-char candidates and use
    # word-boundary regex to avoid false-positive page selections.
    candidate_names = [
        c for c in ([ingredient_name] + list(accepted_aliases or []))
        if c and len(c.strip()) > 2
    ]
    name_patterns = [
        re.compile(r"(?<![a-z0-9])" + re.escape(c.lower()) + r"(?![a-z0-9])")
        for c in candidate_names
    ]
    norm_patterns = [
        re.compile(
            r"(?<![a-z0-9])"
            + re.escape(normalize_for_match(c))
            + r"(?![a-z0-9])"
        )
        for c in candidate_names
    ]
    for i in range(1, len(pdf_pages)):
        if i == exclude_page:
            continue
        page = pdf_pages[i]
        page_lower = page.lower()
        page_norm = normalize_for_match(page)
        # Quick reject: skip pages where NONE of the candidate names
        # (canonical INCI or any alias) appear with token boundaries.
        if not any(
            p_lower.search(page_lower) or p_norm.search(page_norm)
            for p_lower, p_norm in zip(name_patterns, norm_patterns)
        ):
            continue
        trial = verify_excerpt_against_text(
            excerpt_text, page, ingredient_name, accepted_aliases
        )
        if trial["status"] == "verified":
            return i
    return None


def verify_packet(packet_path: Path, prev_report: dict | None = None) -> dict:
    """Verify a single packet's sources and excerpts."""
    packet = json.loads(packet_path.read_text())
    ingredient_name = packet["ingredient"]["inci_name"]
    # Codex P2 (PR #5): the verifier's substring-match limitation produces
    # false-mismatch verification statuses on packets where the source uses
    # a synonym or trade name (DESM for diethylhexyl-syringylidenemalonate),
    # a singular form for a plural INCI (Iron oxide for IRON OXIDES), or a
    # Greek-letter form for a Latin-spelled INCI (β-Carotene for BETA-CAROTENE).
    # Pass `common_names` as accepted aliases so any of those substrings can
    # satisfy the ingredient_found check.
    accepted_aliases: list[str] = list(
        packet["ingredient"].get("common_names") or []
    )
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
        provenance = source_info.get("provenance", "unknown")

        if not has_content:
            # No bytes to verify against
            if source_info.get("fetch_status") == "error":
                check["verification"] = {
                    "status": "live_unavailable",
                    "error": source_info.get("error", ""),
                }
            else:
                check["verification"] = {"status": "no_content"}
            result["excerpt_checks"].append(check)
            continue

        cache_key = source_info.get("sha256") or source_url
        cached = _content_cache.get(cache_key)
        if not cached:
            check["verification"] = {"status": "no_content"}
            result["excerpt_checks"].append(check)
            continue

        content_bytes, _ = cached

        if is_pdf:
            pdf_pages = extract_pdf_all_pages(content_bytes)

            if page_num:
                # Page-specific verification path — the strong tier.
                page_text = extract_page_text(content_bytes, page_num)
                match_result = verify_excerpt_against_text(
                    excerpt["excerpt_text"],
                    page_text,
                    ingredient_name,
                    accepted_aliases,
                )
                if match_result["status"] == "verified":
                    match_result["status"] = (
                        "verified_archived"
                        if provenance == "archive"
                        else "verified_live"
                    )
                    check["verification"] = match_result
                else:
                    # Page check failed. Only promote to page_drift_flagged if
                    # the excerpt ACTUALLY VERIFIES on a different page. A page
                    # where only the ingredient name appears (TOC, bibliography)
                    # is not evidence of drift — it's still a mismatch.
                    candidate = find_verifying_page(
                        pdf_pages,
                        excerpt["excerpt_text"],
                        ingredient_name,
                        exclude_page=page_num,
                        accepted_aliases=accepted_aliases,
                    )
                    if candidate:
                        match_result["status"] = "page_drift_flagged"
                        match_result["candidate_page"] = candidate
                        match_result["claimed_page"] = page_num
                        check["verification"] = match_result
                    else:
                        # True mismatch — excerpt is not verifiable anywhere
                        # in the document, including the claimed page.
                        check["verification"] = match_result
            else:
                # Descriptive page reference — fall back to document-scope search.
                full_text = "\n".join(pdf_pages)
                match_result = verify_excerpt_against_text(
                    excerpt["excerpt_text"],
                    full_text,
                    ingredient_name,
                    accepted_aliases,
                )
                if match_result["status"] == "verified":
                    match_result["status"] = "verified_document"
                    match_result["reason"] = "page_ref_descriptive"
                check["verification"] = match_result
        else:
            # HTML source — document-scope search only. There is no page concept
            # for HTML, so successful verification is verified_document tier.
            text = extract_html_text(content_bytes)
            match_result = verify_excerpt_against_text(
                excerpt["excerpt_text"],
                text,
                ingredient_name,
                accepted_aliases,
            )
            if match_result["status"] == "verified":
                match_result["status"] = "verified_document"
                match_result["reason"] = "html_source"
            check["verification"] = match_result

        result["excerpt_checks"].append(check)

    # Determine overall packet status. The packet trust claim is per-source:
    # every excerpt must succeed at some tier for the packet to go green. A
    # single failing, drifted, or unavailable excerpt disqualifies the whole
    # packet, because shipping a green badge on a packet with one broken
    # source is exactly the "silent weakening" failure mode we're preventing.
    #
    # Order of precedence for failure states:
    #   mismatch > page_drift_flagged > any-not-verified (partial) >
    #   all-live-unavailable (distinct terminal state) > all-verified
    excerpt_statuses = [
        c.get("verification", {}).get("status")
        for c in result["excerpt_checks"]
    ]
    success_statuses = {"verified_archived", "verified_live", "verified_document"}

    if not result["excerpt_checks"]:
        result["status"] = "unverifiable_legacy"
    elif "mismatch" in excerpt_statuses:
        result["status"] = "mismatch"
    elif "page_drift_flagged" in excerpt_statuses:
        result["status"] = "page_drift_flagged"
    elif all(s == "live_unavailable" for s in excerpt_statuses):
        result["status"] = "live_unavailable"
    elif all(s in success_statuses for s in excerpt_statuses):
        # Every excerpt verified. Packet takes the WEAKEST tier across its
        # excerpts (no silent upgrade to a stronger claim than any source
        # individually supports).
        if any(s == "verified_document" for s in excerpt_statuses):
            result["status"] = "verified_document"
        elif any(s == "verified_live" for s in excerpt_statuses):
            result["status"] = "verified_live"
        else:
            result["status"] = "verified_archived"
    else:
        # Mixed state: at least one verified + at least one failure
        # (live_unavailable, no_content, skipped, etc.). Non-green.
        result["status"] = "partial"

    return result


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Verify source traceability")
    parser.add_argument(
        "--packet",
        help=(
            "Verify a single packet by stem name (resolves against the "
            "research/ directory). Use --file when the packet file lives "
            "outside research/ — for example, when the post-import hook "
            "verifies a packet from a staging directory."
        ),
    )
    parser.add_argument(
        "--file",
        type=Path,
        help=(
            "Verify a single packet by direct file path. Use this when "
            "the packet file isn't in research/ (e.g., post-import hook "
            "called from batch-import-research with a staging-dir source). "
            "The file's basename stem is used as the verification entry key."
        ),
    )
    parser.add_argument(
        "--report", action="store_true", help="Show existing report summary"
    )
    args = parser.parse_args()
    # Codex P2 (PR #9): --packet and --file are mutually exclusive entry
    # points to the same single-packet verification path. --packet was the
    # original (assumed packets live in research/); --file makes the script
    # honest about packets imported from arbitrary locations.
    if args.packet and args.file:
        print("--packet and --file are mutually exclusive", file=sys.stderr)
        sys.exit(2)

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
    single_mode = bool(args.packet or args.file)
    if args.file:
        p = args.file
        if not p.exists():
            print(f"Packet file not found: {p}")
            sys.exit(1)
        if not p.is_file() or p.suffix != ".json":
            print(f"--file must point to a .json packet file: {p}")
            sys.exit(1)
        packets = [p]
    elif args.packet:
        p = PACKET_DIR / f"{args.packet}.json"
        if not p.exists():
            print(f"Packet not found: {p}")
            sys.exit(1)
        packets = [p]
    else:
        packets = sorted(PACKET_DIR.glob("*.json"))

    print(f"Verifying {len(packets)} packets...")
    print()

    # Single-packet mode (either --packet or --file) preserves the rest of
    # the existing report so the authoring-time workflow doesn't truncate
    # verification state for the other 270+ packets.
    if single_mode and prev_report:
        report = {
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "packets": dict(prev_report.get("packets", {})),
        }
    else:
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
                "verified_document": "✓ document",
                "mismatch": "✗ MISMATCH",
                "page_drift_flagged": "⚠ page-drift",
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
