"""Audit PubMed PMIDs in Phase-0-era packets for fabrication.

Motivated by the Methylparaben refresh in Tranche 5 sub-batch 13 which
discovered that 3 of 4 PMIDs in the original Phase-0 packet pointed at
completely unrelated papers (PMID 34921565 = phenoxyethanol paper, etc.).

This script:
1. Identifies all packets with `last_researched_at` < 2026-04-18 (Phase-0 cutoff)
2. For each PubMed source, extracts the PMID from the URL
3. Fetches the actual paper title via NCBI E-utilities (esummary)
4. Compares against the packet's source.title field
5. Buckets findings: pass / mismatch / dead / drift / fetch-error

Output: docs/ops/phase0_pmid_audit_report.json — actionable list of packets
needing refresh, with per-source detail.

NCBI rate-limit: 3 req/sec for unauthenticated; ~50s wall time for 128 PMIDs.

Reference: deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
RESEARCH_DIR = REPO_ROOT / "research"
REPORT_PATH = REPO_ROOT / "docs/ops/phase0_pmid_audit_report.json"
PHASE0_CUTOFF = datetime.fromisoformat("2026-04-18T00:00:00")

NCBI_ESUMMARY_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    "?db=pubmed&id={pmid}&retmode=json"
)

# Be polite to NCBI even though we're well under the published 3 req/s limit.
NCBI_DELAY_SECONDS = 0.4


def extract_pmid(url: str) -> str | None:
    """Extract PMID from a pubmed.ncbi.nlm.nih.gov URL.

    Returns None for URLs that are valid published-paper sources but use
    a different format than the canonical PubMed pattern:
    - PubMed Central: pmc.ncbi.nlm.nih.gov/articles/PMC<id>/
    - DOI / journal direct: journals.<publisher>.com/...
    - Other identifiers: arxiv, medrxiv, biorxiv, etc.

    Callers should treat None-return as "non-PubMed source" rather than
    "fabrication suspect" — these may be legitimate citations under a
    different addressing scheme.
    """
    m = re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)/?", url)
    return m.group(1) if m else None


def is_legitimate_non_pubmed_source(url: str) -> bool:
    """Detect URL patterns that are valid published-paper sources but
    not addressed by PMID. These should NOT count as fabrication suspects.

    Adds discrimination beyond extract_pmid() returning None — distinguishes
    "legitimate non-PMID URL" (PMC, journal DOI, preprint server) from
    "malformed or unverifiable URL" (which would be a real concern).
    """
    legitimate_patterns = [
        r"pmc\.ncbi\.nlm\.nih\.gov/articles/PMC\d+",
        r"journals\.(?:sagepub|tandfonline|wiley|elsevier)\.com/",
        r"www\.(?:sciencedirect|tandfonline|wiley|nature|cell|nejm)\.com/",
        r"link\.springer\.com/",
        r"academic\.oup\.com/",
        r"onlinelibrary\.wiley\.com/",
        r"(?:arxiv|biorxiv|medrxiv)\.org/",
        r"doi\.org/10\.",
    ]
    return any(re.search(p, url) for p in legitimate_patterns)


def fetch_pmid_metadata(pmid: str) -> dict[str, Any] | None:
    """Fetch paper metadata via NCBI esummary. Returns None on fetch error."""
    url = NCBI_ESUMMARY_URL.format(pmid=pmid)
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "TheDose-PMID-Audit/1.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        result = data.get("result", {})
        # esummary returns the paper under the PMID key
        paper = result.get(pmid)
        if not paper or paper.get("error"):
            return {"_error": paper.get("error", "not_in_result") if paper else "not_in_result"}
        return paper
    except urllib.error.HTTPError as e:
        return {"_error": f"http_{e.code}"}
    except Exception as e:
        return {"_error": f"exception_{type(e).__name__}"}


def normalize_text(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace for fuzzy match."""
    text = re.sub(r"[^\w\s]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def extract_terms(text: str) -> set[str]:
    """Extract ≥4-char alphanumeric tokens for token-set comparison."""
    return {t for t in re.findall(r"[a-z0-9]{4,}", text.lower())}


def assess_match(
    packet_source_title: str,
    ingredient_inci: str,
    actual_title: str,
    actual_authors: str,
    pmid: str,
) -> tuple[str, str]:
    """Bucket a (claim, actual) pair into pass/mismatch/drift/uncertain.

    Returns (status, rationale).

    Heuristic:
    - Extract terms from packet's source.title (the claim) and ingredient INCI
    - Extract terms from actual PubMed title + authors
    - If ingredient name appears in actual title/abstract: PASS (the source is about the right thing)
    - Else if any of the packet's title terms (>=4 chars) appear in actual title: DRIFT (close enough to be a typo or version mismatch)
    - Else: MISMATCH (the PMID points at unrelated content)
    """
    actual_lower = actual_title.lower()
    actual_terms = extract_terms(actual_title + " " + actual_authors)
    ingredient_terms = extract_terms(ingredient_inci)
    claim_terms = extract_terms(packet_source_title)

    # Strongest signal: does the ingredient name appear in the actual paper's title?
    # (We need at least one substantive term match — short stopwords don't count.)
    ingredient_overlap = ingredient_terms & actual_terms
    if ingredient_overlap:
        return "pass", f"ingredient terms in actual title: {sorted(ingredient_overlap)[:3]}"

    # Weaker signal: does any term from the packet's source.title appear in actual?
    # This catches "right paper, slightly miscited" cases (e.g., wrong year, wrong author spelling).
    claim_overlap = claim_terms & actual_terms
    if len(claim_overlap) >= 3:
        return "drift", f"weak overlap with claim: {sorted(claim_overlap)[:5]}"

    # No meaningful overlap → likely mismatch
    return "mismatch", (
        f"actual_title=\"{actual_title[:80]}...\" "
        f"vs claimed=\"{packet_source_title[:80]}...\" "
        f"vs ingredient=\"{ingredient_inci}\""
    )


def audit_packet(packet_path: Path) -> list[dict[str, Any]]:
    """Audit all PubMed sources in a single packet. Returns list of findings."""
    packet = json.loads(packet_path.read_text())
    inci = packet["ingredient"]["inci_name"]
    findings: list[dict[str, Any]] = []
    for source in packet.get("sources", []):
        if source.get("source_type") != "pubmed_study":
            continue
        url = source.get("url", "")
        pmid = extract_pmid(url)
        if not pmid:
            # Distinguish legitimate non-PMID URLs (PMC, journal DOIs,
            # preprint servers) from malformed/unverifiable URLs.
            status = (
                "non_pmid_legitimate"
                if is_legitimate_non_pubmed_source(url)
                else "no_pmid_in_url"
            )
            findings.append({
                "packet": packet_path.name,
                "ingredient": inci,
                "source_id": source.get("id"),
                "claimed_title": source.get("title", ""),
                "url": url,
                "pmid": None,
                "status": status,
                "rationale": (
                    "Valid non-PubMed source URL (PMC/journal DOI/preprint)"
                    if status == "non_pmid_legitimate"
                    else "URL doesn't match any recognized published-paper pattern"
                ),
            })
            continue
        time.sleep(NCBI_DELAY_SECONDS)
        meta = fetch_pmid_metadata(pmid)
        if meta is None or meta.get("_error"):
            err = (meta or {}).get("_error", "unknown")
            findings.append({
                "packet": packet_path.name,
                "ingredient": inci,
                "source_id": source.get("id"),
                "claimed_title": source.get("title", ""),
                "pmid": pmid,
                "status": "dead" if "404" in err or "not_in_result" in err else "fetch_error",
                "rationale": err,
            })
            continue
        actual_title = meta.get("title", "")
        actual_authors = " ".join(
            a.get("name", "") for a in meta.get("authors", [])
        )
        status, rationale = assess_match(
            source.get("title", ""),
            inci,
            actual_title,
            actual_authors,
            pmid,
        )
        findings.append({
            "packet": packet_path.name,
            "ingredient": inci,
            "source_id": source.get("id"),
            "pmid": pmid,
            "claimed_title": source.get("title", "")[:200],
            "actual_title": actual_title[:200],
            "actual_authors": actual_authors[:120],
            "status": status,
            "rationale": rationale,
        })
    return findings


def main() -> None:
    findings: list[dict[str, Any]] = []
    packet_files = sorted(RESEARCH_DIR.glob("*.json"))
    phase0_packets = []
    for f in packet_files:
        try:
            d = json.loads(f.read_text())
            last = (
                d.get("research_metadata", {})
                .get("last_researched_at", "")
                .replace("Z", "")
                .replace("+00:00", "")
            )
            if last and datetime.fromisoformat(last) < PHASE0_CUTOFF:
                phase0_packets.append(f)
        except Exception:
            continue

    print(f"Auditing {len(phase0_packets)} Phase-0-era packets...")
    print()
    for i, f in enumerate(phase0_packets, 1):
        packet_findings = audit_packet(f)
        if not packet_findings:
            continue
        # Print packet summary as we go
        statuses = [pf["status"] for pf in packet_findings]
        if any(s in ("mismatch", "dead", "fetch_error", "no_pmid_in_url") for s in statuses):
            marker = "🔴"
        elif any(s == "drift" for s in statuses):
            marker = "🟡"
        else:
            marker = "🟢"
        print(f"  [{i}/{len(phase0_packets)}] {marker} {f.name}: {dict((s, statuses.count(s)) for s in set(statuses))}")
        findings.extend(packet_findings)

    # Bucket summary
    by_status: dict[str, int] = {}
    for fnd in findings:
        by_status[fnd["status"]] = by_status.get(fnd["status"], 0) + 1

    print()
    print("=" * 60)
    print("AUDIT SUMMARY")
    print("=" * 60)
    print(f"Total PubMed sources audited: {len(findings)}")
    for status, count in sorted(by_status.items(), key=lambda x: -x[1]):
        print(f"  {status}: {count}")

    # Identify packets needing refresh (any mismatch / dead source / unrecognized URL)
    # NOTE: `non_pmid_legitimate` is excluded — those are valid PMC / journal DOI
    # / preprint URLs that just don't fit the PMID extraction regex.
    bad_packets = sorted({
        fnd["packet"]
        for fnd in findings
        if fnd["status"] in ("mismatch", "dead", "fetch_error", "no_pmid_in_url")
    })
    print()
    print(f"Packets with at least one bad PMID: {len(bad_packets)}")
    for p in bad_packets:
        print(f"  - {p}")

    # Write report
    report = {
        "audited_at": datetime.utcnow().isoformat() + "Z",
        "phase0_cutoff": PHASE0_CUTOFF.isoformat(),
        "packet_count_audited": len(phase0_packets),
        "source_count_audited": len(findings),
        "by_status": by_status,
        "packets_needing_refresh": bad_packets,
        "findings": findings,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2))
    print()
    print(f"Report written: {REPORT_PATH}")


if __name__ == "__main__":
    main()
