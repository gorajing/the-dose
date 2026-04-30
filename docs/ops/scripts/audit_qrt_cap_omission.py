"""Audit packets for missing concentration caps that may exist in the
underlying CIR Final Report but were dropped during the QRT abbreviation.

Motivated by the Rosmarinus refresh in Tranche 7 sub-batch 15, which
discovered that the CIR Sept 2022 QRT for Rosmarinus Officinalis Leaf
Extract abbreviates the SQ verdict by collapsing the 0.2% leave-on
numerical cap into the generic "non-sensitizing" qualifier. The Final
Report has the cap explicitly; the QRT row dropped it. An agent reading
only the QRT row encodes status=approved with no cap, losing material
safety information.

This script runs the Phase 1 (predicate-only) pass:
1. Walks research/*.json
2. Filters to candidate packets matching the cap-omission signal:
     - regulatory_entry.jurisdiction == "cir"
     - status in {approved, restricted}
     - max_concentration is null
     - safety_thresholds[] is empty
     - conditions text contains qualifier language
       ("non-sensitizing", "non-irritating", "when formulated to",
        "qualified", or other rule-of-thumb cues from the deferred-
        judgment doc)
3. For each candidate, classifies CIR sources (QRT vs Final Report)
4. Buckets findings + outputs a triage report

The script does NOT fetch or parse FR PDFs in this Phase 1 pass — that's
deliberate. The deferred-judgment doc proposes Phase 2 as automated FR
parsing if the manual triage volume turns out to be unsustainable. For
now, the script's job is to surface the candidates and the FR URLs Jin
needs to spot-check.

Output: docs/ops/qrt_cap_omission_audit_report.json — actionable list of
packets potentially missing concentration caps, with per-packet detail.

Per CLAUDE.md "agents propose, Jin approves": this script is advisory
only. Exit code is always 0; the report is the deliverable.

Reference: deferred_judgment/2026-04-28-cir-qrt-cap-omission-rosmarinus.md
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
RESEARCH_DIR = REPO_ROOT / "research"
REPORT_PATH = REPO_ROOT / "docs/ops/qrt_cap_omission_audit_report.json"

# Qualifier text patterns that suggest the FR may have a numerical cap
# the QRT abbreviation dropped. These are the linguistic signals identified
# in the Rosmarinus deferred-judgment doc plus a few common variants
# observed during the initial scan of the corpus.
QUALIFIER_PATTERNS = [
    "non-sensitizing",
    "non-irritating",
    "when formulated to",
    "to be non-",
    "qualified",
    "if formulated to",
]

# CIR QRT URLs follow these patterns. cir_report sources NOT matching these
# are treated as Final Report (FR)-like sources — the underlying document the
# QRT abbreviates from. Some older packets also cite CIR final reports as
# PubMed/IJT records rather than cir_report PDFs; title heuristics catch those
# so the audit does not incorrectly down-bucket them as QRT-only.
QRT_URL_PATTERNS = [
    "QRT-",
    "QuickReferenceTable",
    "quickreferencetable",
]


def is_qrt_url(url: str) -> bool:
    """Return True if a URL points at the QRT abbreviation document."""
    return any(p in url for p in QRT_URL_PATTERNS)


def is_cir_final_report_source(source: dict[str, Any]) -> bool:
    """Return True when a source is usable as CIR FR-like cross-check material.

    Most packets encode CIR final reports as source_type=cir_report PDFs. Some
    older packets cite the same CIR/IJT safety assessments through PubMed, so
    source_type alone undercounts ready-to-check candidates. Keep the PubMed
    branch conservative: include CIR-style final/safety assessment titles and
    exclude RIFM fragrance reviews, read-across papers, and product-specific
    confirmation studies.
    """
    source_type = source.get("source_type")
    url = source.get("url", "")
    if source_type == "cir_report":
        return not is_qrt_url(url)

    if source_type != "pubmed_study":
        return False

    title = source.get("title", "")
    lower = title.lower()
    if any(
        excluded in lower
        for excluded in (
            "rifm",
            "fragrance ingredient safety assessment",
            "read-across safety assessment",
            "confirmation of",
        )
    ):
        return False

    has_safety_assessment = (
        "safety assessment" in lower or "final report" in lower
    )
    has_cir_signal = (
        "as used in cosmetics" in lower
        or "as used in cosmetic products" in lower
        or re.search(r"\bijt\b", title, flags=re.IGNORECASE) is not None
        or "int j toxicol" in lower
        or ("final report" in lower and "safety assessment" in lower)
        or (
            "amended safety assessment" in lower
            and ("cosmetic" in lower or "ijt" in lower)
        )
    )
    return has_safety_assessment and has_cir_signal


def has_qualifier_text(conditions: str | None) -> bool:
    """Return True if the conditions text contains qualifier language
    that suggests an FR cap may have been dropped during QRT abbreviation.
    """
    if not conditions:
        return False
    lower = conditions.lower()
    return any(q in lower for q in QUALIFIER_PATTERNS)


def classify_cir_sources(packet: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    """Split CIR sources into (qrt_sources, fr_sources).

    cir_report sources whose URL matches QRT patterns are classified as QRT
    abbreviations. Other cir_report sources, plus CIR-style PubMed/IJT safety
    assessments, are treated as FR-like cross-check material.
    """
    qrt: list[dict[str, Any]] = []
    fr: list[dict[str, Any]] = []
    for source in packet.get("sources", []):
        url = source.get("url", "")
        if source.get("source_type") == "cir_report" and is_qrt_url(url):
            qrt.append(source)
        elif is_cir_final_report_source(source):
            fr.append(source)
    return qrt, fr


def audit_packet(packet_path: Path) -> dict[str, Any] | None:
    """Audit a single packet. Returns a finding dict if the packet matches
    the cap-omission predicate; None otherwise.

    The finding dict captures everything Jin needs to triage manually:
    the packet slug, INCI, the offending regulatory entry's encoded
    fields, and the FR URLs to cross-check against.
    """
    try:
        packet = json.loads(packet_path.read_text())
    except Exception as exc:
        return {
            "packet": packet_path.name,
            "ingredient": None,
            "bucket": "parse_error",
            "rationale": str(exc),
        }

    # Find the CIR regulatory entry (if any) that triggers the predicate.
    # Packets can have multiple regulatory_entries (different jurisdictions);
    # we only audit the cir entry here.
    triggering_entry = None
    for entry in packet.get("regulatory_entries", []):
        if entry.get("jurisdiction") != "cir":
            continue
        if entry.get("status") not in ("approved", "restricted"):
            continue
        if entry.get("max_concentration") is not None:
            continue
        if entry.get("safety_thresholds"):
            continue
        if not has_qualifier_text(entry.get("conditions")):
            continue
        triggering_entry = entry
        break

    if triggering_entry is None:
        return None  # Not a candidate

    qrt_sources, fr_sources = classify_cir_sources(packet)

    # Bucket the candidate based on what cross-check material is available:
    #   needs_fr_check -> has at least one FR source; manual review feasible
    #   qrt_only       -> only QRT source(s) cited; can't cross-check from
    #                     the packet itself, would need to find the FR
    #                     (softer flag, but still a candidate)
    #   no_cir_source  -> shouldn't happen given the predicate (the entry
    #                     is jurisdiction=cir), but caught defensively
    if fr_sources:
        bucket = "needs_fr_check"
        rationale = (
            "CIR FR-like source cited; manual: open cited FR PDF or PubMed/IJT "
            "record, search for percentage near INCI, compare against packet "
            "conditions/max_concentration."
        )
    elif qrt_sources:
        bucket = "qrt_only"
        rationale = (
            "Only QRT cited (no FR in packet sources). May be safe to assume "
            "no cap, OR FR may have a cap that wasn't checked. Locate the "
            "FR for this ingredient via cir-safety.org and cross-check."
        )
    else:
        bucket = "no_cir_source"
        rationale = (
            "Predicate hit but no cir_report source found in packet. "
            "Likely a packet structure inconsistency worth investigating."
        )

    return {
        "packet": packet_path.name,
        "ingredient": packet["ingredient"]["inci_name"],
        "bucket": bucket,
        "rationale": rationale,
        "current_encoding": {
            "status": triggering_entry.get("status"),
            "max_concentration": triggering_entry.get("max_concentration"),
            "conditions": triggering_entry.get("conditions"),
        },
        "qrt_sources": [
            {
                "id": s.get("id"),
                "source_type": s.get("source_type"),
                "url": s.get("url"),
                "title": s.get("title", "")[:120],
            }
            for s in qrt_sources
        ],
        "fr_sources": [
            {
                "id": s.get("id"),
                "source_type": s.get("source_type"),
                "url": s.get("url"),
                "title": s.get("title", "")[:120],
            }
            for s in fr_sources
        ],
    }


def main() -> None:
    packet_files = sorted(RESEARCH_DIR.glob("*.json"))
    print(f"Auditing {len(packet_files)} packets for QRT cap-omission signal...")
    print()

    candidates: list[dict[str, Any]] = []
    bucket_counts: dict[str, int] = {}

    for path in packet_files:
        finding = audit_packet(path)
        if finding is None:
            continue
        candidates.append(finding)
        bucket = finding["bucket"]
        bucket_counts[bucket] = bucket_counts.get(bucket, 0) + 1
        # One-line summary as we go (don't dump full finding to stdout —
        # the JSON report has full detail; stdout is for at-a-glance).
        marker = {
            "needs_fr_check": "🔍",
            "qrt_only": "⚠️ ",
            "no_cir_source": "❓",
            "parse_error": "💥",
        }.get(bucket, "  ")
        ingredient = finding.get("ingredient") or "(unknown ingredient)"
        print(f"  {marker} {ingredient[:50]:50s}  [{bucket}]")

    report = {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "predicate": {
            "jurisdiction": "cir",
            "status_in": ["approved", "restricted"],
            "max_concentration_is": None,
            "safety_thresholds_empty": True,
            "qualifier_patterns": QUALIFIER_PATTERNS,
        },
        "totals": {
            "packets_scanned": len(packet_files),
            "candidates": len(candidates),
            **bucket_counts,
        },
        "candidates": candidates,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2))

    print()
    print(f"Scanned: {len(packet_files)} packets")
    print(f"Candidates: {len(candidates)}")
    for bucket, count in sorted(bucket_counts.items()):
        print(f"  {bucket}: {count}")
    print()
    print(f"Report: {REPORT_PATH}")
    print()
    print(
        "Next step (per CLAUDE.md): Jin reviews each `needs_fr_check` candidate "
        "by opening the cited FR PDF or PubMed/IJT record, searching for "
        "percentage limits near the INCI name, and refreshing packets where caps "
        "were dropped. Refresh PRs ride on the CI gate (pytest, projection, "
        "audit, sync drift)."
    )


if __name__ == "__main__":
    main()
