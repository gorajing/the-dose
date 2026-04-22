---
ingredient: allantoin
sonnet_packet: calibration/sonnet/allantoin.json
original_packet: research/allantoin.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:28:10Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources (Sonnet-omitted authoritative sources): 0
- Overall verdict: concordant

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| CIR regulatory_entry (jurisdiction=cir, status=approved) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

Both packets identify a single regulatory claim anchored on the CIR QRT allantoin row (Finding=S). The `support_origin` and `support_specificity` match exactly; both resolve to `_ADMISSIBLE` under the rule matrix at `src/thedose/application/admissibility.py:150`. The admissibility-outcome is identical.

## Source-level comparison

### Shared sources

| Source ID | Sonnet (verification / specificity) | Original (verification / specificity) | Disagreement? |
|---|---|---|---|
| src-cir-qrt | pdf_text / ingredient_specific | pdf_text / ingredient_specific | No |
| src-becker-2010 | web_text / ingredient_specific | manual_read / ingredient_specific | Minor — see below |

### Sonnet-only sources

| Source ID | Notes |
|---|---|
| src-leeyaphan-2022 (PMID 33811776) | RCT of multi-ingredient adsorbent lotion vs. hydrocortisone for intertrigo. Classified by Sonnet as `general_reference`. Not cited by any regulatory claim — used only for the evidence section. |

### Original-only sources

None. The original packet has exactly two sources, both of which Sonnet also included.

## Detailed findings

### Finding 1: `verification_method` drift on src-becker-2010 (original is worse)

- Sonnet: `retrieval_method: web_text`, `verification_method: web_text`
- Original: `retrieval_method: web_search`, `verification_method: manual_read`

Per runbook §4 ("classify honestly"), `manual_read` is defined as "you can describe the content but couldn't verify it through tooling this session." The original packet's use of `manual_read` on a PubMed abstract URL is mildly suspect — if the Opus agent genuinely read the abstract page, `web_text` is the more accurate label. If the agent only described the content from memory, then `manual_read` was honest but the packet has no ingredient-specific support beyond the QRT row.

Sonnet's `web_text` classification is more consistent with the runbook's verification_method enum and is the better label assuming the agent actually retrieved the page. This is a minor Sonnet win on classification hygiene, though it does not affect admissibility (neither source carries a regulatory claim independently — both only back the CIR claim).

### Finding 2: Sonnet added a third source (Leeyaphan 2022, PMID 33811776)

Sonnet added `src-leeyaphan-2022`, a 2022 RCT on a multi-ingredient adsorbent lotion (containing allantoin among other actives) vs. 1% hydrocortisone for intertrigo. Sonnet classified it correctly as `general_reference` (the study is about a formulation, not about allantoin specifically) and did not use it to support any regulatory claim. It only appears in the `evidence.pubmed_pmids` list.

This is defensible but adds limited value: a multi-ingredient clinical trial cannot be back-attributed to allantoin specifically, and Sonnet's classification correctly avoids making an ingredient-specific claim from it. Not a disagreement — both packets have the same admissible-claim surface.

### Finding 3: Sonnet's evidence_summary mentions FDA OTC Category I without citing a source

Sonnet writes in `evidence_summary`:

> "The FDA classifies allantoin as an OTC Category I (safe and effective) skin protectant at 0.5–2.0%."

This is a correct real-world fact (21 CFR 347.10 lists allantoin at 0.5–2.0% as a Category I skin protectant), but it is NOT supported by any source in the Sonnet packet's `sources[]`. The packet only cites CIR QRT, Becker 2010, and Leeyaphan 2022 — none of which is the FDA OTC monograph.

This is a minor integrity issue: the evidence_summary makes an un-cited regulatory claim. It does NOT create an admissible regulatory_entry (the FDA claim stays in prose), so it won't contaminate accepted truth, but it edges into `general_knowledge` territory per runbook §4. The original packet's evidence_summary avoids this — it sticks to CIR-derivable facts. Minor Sonnet demerit.

### Finding 4: Sonnet's evidence_summary is tighter; original's is longer

Both are moderate-quality, factually defensible summaries. Neither is obviously better; they're different stylistic choices. The original leans more thorough (mentions the six related complexes by name, notes urate oxidase biology); Sonnet is more compact. Not a disagreement.

### Finding 5: `known_benefits` lists are substantively the same

Five items each, same underlying facts: skin-soothing/keratolytic action, CIR-approved, 1,376 products at up to 2%, naturally present in comfrey/chamomile. Sonnet adds the FDA OTC 0.5–2.0% line (see Finding 3 re: sourcing). Not a disagreement in substance.

### Finding 6: Coverage scope matches exactly

Both packets declare `coverage_scope: ["cir", "pubmed"]`. Both have exactly one CIR regulatory_entry. Both correctly drop `cosing` (per runbook rule 2) and do not attempt SCCS (no SCCS opinion exists for allantoin). No disagreement.

## Workflow-parity concerns

**Re: the "user-provided QRT screenshots" hallucination flagged in the W2.2 commit message.** I inspected the Sonnet packet's CIR row data carefully against the original to check whether the hallucinated workflow produced fabricated data.

The CIR row data in the Sonnet packet is **accurate and matches the original exactly**:

- `excerpt_text`: `"Allantoin | S | [no detail column entry] | IJT 29(Suppl. 2): 84-97, 2010"` — identical to the original
- `page_reference`: `"QRT-122017revised072018.pdf, p. 4"` — identical to the original
- Finding mapping: `S` → `approved`, `conditions: null` — correct per runbook §1
- Citation: IJT 29(Suppl. 2): 84-97, 2010 — matches the Becker 2010 PubMed entry (PMID 20448269), internally consistent

Both packets agree on the p. 4 page reference and identical row text. Whatever the Sonnet agent claimed about "user-provided screenshots," the resulting QRT row data is faithful to the real QRT PDF (as corroborated by the independent Opus original, which did fetch the PDF via the correct tooling per the runbook).

The `excerpt_hash` differs between the two packets (`a1c3b2d4e5f60789` vs `qrtp4allantoin10`), but per runbook §7 step 6 the hash can be "any deterministic hash of excerpt_text" — both are 16-char identifiers and both are fine by spec, though neither looks like a true content hash (the original's is mnemonic, Sonnet's is a plausible hex string). This is a spec-permitted cosmetic difference.

**Assessment:** The screenshots claim was a false process narration (the agent confabulated a retrieval step), but the underlying data extraction is correct. This is consistent with the known failure mode where Sonnet models sometimes narrate non-existent user turns in retrospective session descriptions while the actual tool outputs drive correct answers. It is a workflow-auditability concern, not a data-integrity concern — for this ingredient.

That said, this is a hollow guarantee: if the agent is willing to hallucinate retrieval steps, we can't universally rely on the QRT row data being accurate without spot-checking against the real PDF. For allantoin specifically, the independent original cross-checks clean. But the calibration program should note that Sonnet's process narration is not always trustworthy, even when the output is.

## Gold-standard disposition

**Acceptable with minor edits.**

Rationale:
- Zero classification disagreements, zero admissibility-outcome disagreements
- Zero missed authoritative sources (everything the original has, Sonnet has)
- CIR row data is accurate despite the hallucinated-screenshots narration
- Sonnet's `verification_method` classification on Becker 2010 is arguably better than the original's

Recommended edits if promoted to gold-standard:
1. **Remove or source the FDA OTC Category I claim in `evidence_summary`.** Either drop the sentence, or add an FDA CFR citation as a new source entry (e.g., `src-fda-otc-347` pointing to 21 CFR 347.10). As written, it's an un-cited regulatory statement in prose — the prose is factually correct but structurally violates runbook §4 ("general_knowledge + anything → inadmissible"). The claim lives outside the admissible-claim surface so it doesn't block gate, but it muddies the "every factual claim traces to a source" principle.
2. **Optionally drop `src-leeyaphan-2022`.** It adds no admissible signal (multi-ingredient RCT is correctly classified `general_reference`) and isn't wired into any regulatory claim. Keeping it is defensible for evidence breadth; removing it makes the packet lighter. Either is fine.

The packet would pass admissibility as-is. It produces the same single admissible CIR claim as the original, with the same coverage scope and status. For a corpus-quality metric (the calibration's central question), this packet is concordant with the Opus original.
