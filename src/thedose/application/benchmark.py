"""Synthetic corpus generation and benchmark harness.

Generates valid v2 research packets with unique ingredients for
performance testing. Each generated packet passes Pydantic validation
and produces a distinct ingredient (unique INCI name + CAS number).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path


# --------------------------------------------------------------------------- #
# Synthetic packet generation
# --------------------------------------------------------------------------- #
def _compute_cas_check_digit(body: str) -> int:
    """Compute the Luhn-variant check digit for a CAS number body.

    The check digit is (sum of each digit * its 1-based position
    from the right, excluding the check digit itself) mod 10.
    ``body`` is the digit string without separators or check digit.
    """
    total = 0
    position = 1
    for ch in reversed(body):
        total += int(ch) * position
        position += 1
    return total % 10


def generate_synthetic_packet(index: int) -> dict:
    """Generate a valid v2 research packet for a synthetic ingredient.

    Each call produces a unique INCI name and a CAS number with a
    proper Luhn-variant checksum so it passes Pydantic validation.
    """
    inci_name = f"SYNTHETIC_INGREDIENT_{index:05d}"
    # Build a valid CAS number: NNNN-NN + computed check digit.
    # index=0 → body "100001" → valid CAS "10000-1-C" where C is computed.
    first = 1_000_000 + index  # 7-digit body
    # Format as AAAAA-BB (5 digits, dash, 2 digits).
    body = f"{first:07d}"
    body_digits = body  # 7 digits
    check = _compute_cas_check_digit(body_digits)
    cas_number = f"{body_digits[:-2]}-{body_digits[-2:]}-{check}"

    return {
        "schema_version": "2.0",
        "ingredient": {
            "inci_name": inci_name,
            "cas_number": cas_number,
            "common_names": [f"Synthetic {index}"],
            "chemical_formula": f"C{index % 20}H{index % 40}O{index % 10}",
            "ingredient_class": "humectant",
        },
        "coverage_scope": ["cosing", "cir"],
        "research_metadata": {
            "last_researched_at": datetime.now(UTC).isoformat(),
            "claude_run": {
                "model": "benchmark",
                "session_id": f"bench-{index}",
                "prompt_version": "benchmark/1.0",
            },
        },
        "sources": [
            {
                "id": "src-cosing",
                "source_type": "cosing_entry",
                "title": f"CosIng entry: {inci_name}",
                "url": f"https://example.com/cosing/{index}",
                "publication_date": "2024-01-01",
                "retrieved_at": datetime.now(UTC).isoformat(),
                "authority_level": "regulatory",
                "retrieval_method": "web_search",
                "verification_method": "pdf_text",
                "source_specificity": "ingredient_specific",
            },
            {
                "id": "src-cir",
                "source_type": "cir_report",
                "title": f"CIR Safety Assessment: {inci_name}",
                "url": f"https://example.com/cir/{index}",
                "publication_date": "2023-06-01",
                "retrieved_at": datetime.now(UTC).isoformat(),
                "authority_level": "peer_reviewed",
                "retrieval_method": "web_search",
                "verification_method": "pdf_text",
                "source_specificity": "ingredient_specific",
            },
        ],
        "regulatory_entries": [
            {
                "jurisdiction": "cosing",
                "status": "approved",
                "max_concentration": None,
                "conditions": None,
                "assessment_date": "2024-01-15",
                "source_id": "src-cosing",
                "support_origin": "directly_stated",
                "support_specificity": "ingredient_specific",
                "support_excerpt": None,
            },
            {
                "jurisdiction": "cir",
                "status": "approved",
                "max_concentration": 10.0,
                "conditions": None,
                "assessment_date": "2023-06-01",
                "source_id": "src-cir",
                "support_origin": "directly_stated",
                "support_specificity": "ingredient_specific",
                "support_excerpt": None,
            },
        ],
        "safety_thresholds": [
            {
                "product_type": "leave_on",
                "safe_concentration": 10.0 + (index % 50),
                "threshold_source": "CIR",
                "threshold_date": "2023-06-01",
                "source_id": "src-cir",
                "support_origin": "directly_stated",
                "support_specificity": "ingredient_specific",
                "support_excerpt": None,
            },
        ],
        "byproducts": [],
        "evidence": {
            "pubmed_pmids": [f"PM{index:08d}"],
            "evidence_summary": f"Synthetic evidence summary for ingredient {index}.",
            "evidence_quality": "moderate",
            "known_concerns": [],
            "known_benefits": ["hydration"],
        },
    }


def generate_corpus(output_dir: Path, count: int) -> int:
    """Write N synthetic packets to output_dir. Returns count written."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        packet = generate_synthetic_packet(i)
        path = output_dir / f"ingredient_{i:05d}.json"
        path.write_text(json.dumps(packet, indent=2))
    return count


# --------------------------------------------------------------------------- #
# Benchmark timing
# --------------------------------------------------------------------------- #
@dataclass
class BenchmarkResult:
    operation: str
    elapsed_seconds: float
    items_processed: int

    @property
    def per_item_ms(self) -> float:
        if self.items_processed == 0:
            return 0.0
        return (self.elapsed_seconds / self.items_processed) * 1000


@dataclass
class BenchmarkReport:
    corpus_size: int
    results: list[BenchmarkResult] = field(default_factory=list)
    total_seconds: float = 0.0
