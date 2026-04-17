"""Tabulate calibration test results into a consolidated report.

[W2.4] — TheDose Phase 0. Walks calibration/sonnet/ and
calibration/reviews/, tabulates disagreement rates and verdicts,
writes docs/ops/calibration_results.md.

Usage:
    uv run python scripts/calibration_metrics.py

Input files expected:
- calibration/sample.json        (sample roster)
- calibration/sonnet/*.json      (Sonnet-produced packets)
- calibration/reviews/*.md       (Opus review artifacts)
- research/*.json                (original Opus-era packets for comparison)

Output:
- docs/ops/calibration_results.md (overwrites)
- Exit 0 if disagreement rate < 5% (Sonnet-primary approved)
- Exit 1 if disagreement rate >= 5% (escalate to Opus-primary or hybrid)
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

CALIB_DIR = Path("calibration")
SONNET_DIR = CALIB_DIR / "sonnet"
REVIEWS_DIR = CALIB_DIR / "reviews"
RESEARCH_DIR = Path("research")
OUTPUT_PATH = Path("docs/ops/calibration_results.md")
SAMPLE_PATH = CALIB_DIR / "sample.json"

GATE_THRESHOLD = 0.05  # 5% per the spec's calibration gate


# --------------------------------------------------------------------------- #
# Parsing
# --------------------------------------------------------------------------- #
@dataclass
class ReviewSummary:
    ingredient: str
    sonnet_claims: int
    original_claims: int
    class_disagreements: int
    outcome_disagreements: int
    missed_sources: int
    verdict: str
    review_path: Path


_PATTERNS = {
    "sonnet_claims": re.compile(
        r"Total claims in Sonnet packet:\s*(\d+)", re.IGNORECASE
    ),
    "original_claims": re.compile(
        r"Total claims in original packet:\s*(\d+)", re.IGNORECASE
    ),
    "class_disagreements": re.compile(
        r"Classification disagreements:\s*(\d+)", re.IGNORECASE
    ),
    "outcome_disagreements": re.compile(
        r"Admissibility[- ]outcome disagreements:\s*(\d+)", re.IGNORECASE
    ),
    "missed_sources": re.compile(
        r"Missed sources(?:[^:]*):\s*(\d+)", re.IGNORECASE
    ),
    "verdict": re.compile(
        r"Overall verdict:\s*([a-z\-]+)", re.IGNORECASE
    ),
}


def parse_review(path: Path) -> ReviewSummary | None:
    """Extract disagreement counts from a single Opus review markdown."""
    text = path.read_text()
    ingredient = path.stem

    vals: dict = {}
    for field, pattern in _PATTERNS.items():
        m = pattern.search(text)
        if m is None:
            print(
                f"  [!] {path.name}: could not parse {field}; skipping this review",
                file=sys.stderr,
            )
            return None
        val = m.group(1).strip()
        vals[field] = int(val) if field != "verdict" else val.lower()

    return ReviewSummary(
        ingredient=ingredient,
        sonnet_claims=vals["sonnet_claims"],
        original_claims=vals["original_claims"],
        class_disagreements=vals["class_disagreements"],
        outcome_disagreements=vals["outcome_disagreements"],
        missed_sources=vals["missed_sources"],
        verdict=vals["verdict"],
        review_path=path,
    )


# --------------------------------------------------------------------------- #
# Aggregation
# --------------------------------------------------------------------------- #
@dataclass
class Aggregate:
    n_packets: int
    total_sonnet_claims: int
    total_original_claims: int
    total_class_disagreements: int
    total_outcome_disagreements: int
    total_missed_sources: int
    verdict_counts: dict
    reviews: list[ReviewSummary]

    @property
    def class_disagreement_rate(self) -> float:
        if self.total_sonnet_claims == 0:
            return 0.0
        return self.total_class_disagreements / self.total_sonnet_claims

    @property
    def outcome_disagreement_rate(self) -> float:
        if self.total_sonnet_claims == 0:
            return 0.0
        return self.total_outcome_disagreements / self.total_sonnet_claims


def aggregate(reviews: list[ReviewSummary]) -> Aggregate:
    verdicts: dict = {}
    for r in reviews:
        verdicts[r.verdict] = verdicts.get(r.verdict, 0) + 1

    return Aggregate(
        n_packets=len(reviews),
        total_sonnet_claims=sum(r.sonnet_claims for r in reviews),
        total_original_claims=sum(r.original_claims for r in reviews),
        total_class_disagreements=sum(r.class_disagreements for r in reviews),
        total_outcome_disagreements=sum(r.outcome_disagreements for r in reviews),
        total_missed_sources=sum(r.missed_sources for r in reviews),
        verdict_counts=verdicts,
        reviews=reviews,
    )


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def render_report(agg: Aggregate) -> str:
    class_rate = agg.class_disagreement_rate
    outcome_rate = agg.outcome_disagreement_rate
    passed = max(class_rate, outcome_rate) < GATE_THRESHOLD

    lines = []
    lines.append("# Calibration Results — Sonnet vs. Opus")
    lines.append("")
    lines.append(
        f"**Gate threshold:** <{GATE_THRESHOLD:.0%} classification or "
        f"admissibility-outcome disagreement"
    )
    lines.append(f"**Verdict:** {'**PASS** — Sonnet-primary approved' if passed else '**FAIL** — escalate to Opus-primary or hybrid'}")
    lines.append("")

    # Top-line
    lines.append("## Headline metrics")
    lines.append("")
    lines.append(f"- Packets reviewed: {agg.n_packets}")
    lines.append(f"- Total claims across Sonnet packets: {agg.total_sonnet_claims}")
    lines.append(f"- Classification disagreements: {agg.total_class_disagreements} ({class_rate:.2%})")
    lines.append(
        f"- Admissibility-outcome disagreements: "
        f"{agg.total_outcome_disagreements} ({outcome_rate:.2%})"
    )
    lines.append(f"- Missed authoritative sources (cumulative): {agg.total_missed_sources}")
    lines.append("")

    # Verdict breakdown
    lines.append("## Verdict breakdown")
    lines.append("")
    for verdict, count in sorted(agg.verdict_counts.items()):
        lines.append(f"- {verdict}: {count}")
    lines.append("")

    # Per-packet table
    lines.append("## Per-packet detail")
    lines.append("")
    lines.append(
        "| Ingredient | Sonnet claims | Original claims | Class disagreements | "
        "Outcome disagreements | Missed sources | Verdict |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for r in sorted(agg.reviews, key=lambda x: x.ingredient):
        lines.append(
            f"| {r.ingredient} | {r.sonnet_claims} | {r.original_claims} | "
            f"{r.class_disagreements} | {r.outcome_disagreements} | "
            f"{r.missed_sources} | {r.verdict} |"
        )
    lines.append("")

    # Gate decision section
    lines.append("## Gate decision")
    lines.append("")
    if passed:
        lines.append(
            f"Classification disagreement rate is **{class_rate:.2%}**, below the "
            f"{GATE_THRESHOLD:.0%} threshold. **Sonnet-primary is approved** for "
            f"the Grind Phase research workflow."
        )
        lines.append("")
        lines.append("Next steps:")
        lines.append(
            "- Copy calibration/sonnet/*.json to calibration/gold-standard/ as "
            "the permanent dual-verified reference"
        )
        lines.append(
            "- Update the research runbook's `research_metadata.claude_run.model` "
            "default to `claude-sonnet-4-6`"
        )
        lines.append(
            "- Proceed to [W3.2] class template authoring with Sonnet as the "
            "production runtime for validation packets"
        )
    else:
        lines.append(
            f"Classification disagreement rate is **{class_rate:.2%}**, at or above "
            f"the {GATE_THRESHOLD:.0%} threshold. **Sonnet-primary is NOT approved.**"
        )
        lines.append("")
        lines.append("Contingency options:")
        lines.append(
            "- **Opus-primary:** use Opus for all research production; recalibrate "
            "Grind Phase throughput to ~5–7/day; 30K timeline roughly doubles."
        )
        lines.append(
            "- **Hybrid by class complexity:** use Sonnet for simple classes "
            "(glycols, fatty alcohols, emollients) where calibration passed; "
            "use Opus for classes where disagreement was concentrated."
        )

    lines.append("")

    # Caveats
    lines.append("## Caveats")
    lines.append("")
    lines.append(
        "- This is a sample of "
        f"{agg.n_packets} packets, not the full corpus. The disagreement rate "
        "estimate has a confidence interval that narrows as more packets are "
        "evaluated."
    )
    lines.append(
        "- \"Missed sources\" counts Sonnet-omitted sources the Opus reviewer "
        "considered authoritative. Not all missed sources are disagreements — "
        "some are defensible differences in source roster."
    )
    lines.append(
        "- Hallucinated process narration (Sonnet describing actions it didn't "
        "take) is a separate concern from data-integrity disagreement. This "
        "metric does not capture it."
    )
    lines.append("")

    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main() -> int:
    if not REVIEWS_DIR.exists():
        print(f"ERROR: {REVIEWS_DIR} does not exist", file=sys.stderr)
        return 1

    review_paths = sorted(REVIEWS_DIR.glob("*.md"))
    if not review_paths:
        print(f"ERROR: no review files in {REVIEWS_DIR}", file=sys.stderr)
        return 1

    print(f"Parsing {len(review_paths)} reviews...")
    reviews = []
    for path in review_paths:
        review = parse_review(path)
        if review is not None:
            reviews.append(review)

    if not reviews:
        print("ERROR: no reviews could be parsed", file=sys.stderr)
        return 1

    agg = aggregate(reviews)
    report = render_report(agg)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(report)
    print(f"Wrote {OUTPUT_PATH}")
    print()

    class_rate = agg.class_disagreement_rate
    outcome_rate = agg.outcome_disagreement_rate
    passed = max(class_rate, outcome_rate) < GATE_THRESHOLD

    print(f"Classification disagreement rate: {class_rate:.2%}")
    print(f"Outcome disagreement rate:        {outcome_rate:.2%}")
    print(f"Gate threshold:                   {GATE_THRESHOLD:.2%}")
    print(f"Decision: {'PASS' if passed else 'FAIL'}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
