---
description: Research a cosmetic ingredient and produce a v2 research packet for TheDose
argument-hint: <INCI name or common name>
---

You are producing a research packet for the ingredient: **$ARGUMENTS**

Your job is to research this cosmetic ingredient across authoritative sources and write a valid v2.0 research packet JSON to `research/<slug>.json` where `<slug>` is the lowercased INCI name with hyphens (e.g., `glycerin`, `cetearyl-alcohol`, `phenoxyethanol`).

The packet will be consumed by TheDose's `batch-import-research` pipeline. The pipeline validates the packet with Pydantic, applies the admissibility rule matrix, and either promotes the claims to accepted truth or routes them to the `§8.3 rejected` path. Your job is to produce research that passes admissibility, not just research that loads.

---

## Non-negotiable research rules

These rules come from hard-won experience on this corpus. They are inlined below (not referenced from external notes) so the command is self-contained and portable. Violating them produces packets that silently degrade corpus quality.

### 1. CIR source discipline — use the Quick Reference Table

**Do NOT** try to fetch individual CIR ingredient reports. The `cir-safety.org` ingredient pages are JavaScript SPAs that return only navigation boilerplate to WebFetch, and individual report PDFs bundle multiple ingredients under opaque filenames.

**Do** use the **CIR Quick Reference Table** (QRT):
- URL pattern: `https://www.cir-safety.org/sites/default/files/QRT-<date>.pdf` (e.g., `QRT-122017revised072018.pdf`)
- WebFetch returns binary; use the saved temp-path from the result with the Read tool and the `pages` parameter
- The QRT is ~120 pages, alphabetically sorted, four columns: Ingredient Name | Finding | Detail | Citation
- Finding enum maps to `RegulatoryStatus`:
  - `S` = Safe → `approved`, no conditions
  - `SQ` = Safe Qualified → `approved`, conditions populated from Detail column
  - `U` / `UNS` = Unsafe → `restricted`
  - `I` = Insufficient data → `restricted` (conservative)
- Citation column cites JACT or IJT; if it says `"confirmed MM/YY"` that's a re-review
- Source type: `cir_report`, authority_level: `peer_reviewed`

### 2. CosIng is unreachable — drop the scope rather than fake it

The EU Commission's CosIng database is a JS-rendered SPA at every ingredient-specific URL. WebFetch returns CSS/loader boilerplate, not data. **You cannot directly verify a CosIng entry for a non-Annex ingredient.**

**The correct response:**
- If CosIng cannot be directly verified, **drop `cosing` from `coverage_scope` entirely**
- Do NOT keep it with `status: "not_assessed"` — that status is for "checked the database and the ingredient isn't listed" (a completed research pass with a negative finding), NOT for "couldn't reach the database"
- Accept that readiness will fail for ingredients missing CosIng. That failure is correct information, not a bug

**Exception:** Annex-listed restricted ingredients (preservatives, UV filters, colorants, banned/restricted substances) MIGHT be fetchable through the Annex list URLs. Worth attempting for those categories; still likely to fail.

### 3. Coverage_scope integrity — only claim what you verified

For each scope you put in `coverage_scope`, ask: "Did I directly verify the source content for THIS specific ingredient?"

- Yes → keep the scope, build the `regulatory_entry` from the verified content
- No → drop the scope. Do not fudge with `not_assessed`.

This principle applies at every packet layer, not just `coverage_scope`:
- `sources[*].title` — does the title make an ingredient-specific claim the URL actually supports?
- `sources[*].source_type` — does the semantic type match what the URL actually is?
- `regulatory_entries[*].status` — is the status supported by directly-verified content?
- `regulatory_entries[*].conditions` — is this restriction text, or methodology commentary leaking in?

### 4. Admissibility support metadata — classify honestly

Every source gets `verification_method` and `source_specificity`. Every regulatory entry, threshold, and byproduct gets `support_origin` and `support_specificity`. **Wrong classification is worse than missing data** — it inflates apparent evidence quality.

**Source `verification_method`** (how you read the source):
- `pdf_text` — fetched a PDF and read the text content
- `web_text` — fetched an HTML page and read the rendered text
- `api_structured` — called a structured API
- `manual_read` — you can describe the content but couldn't verify it through tooling this session
- `generic_page` — the URL was a general-reference page, not ingredient-specific

**Source `source_specificity`**:
- `ingredient_specific` — this specific document is about this specific ingredient (CIR safety assessment titled for this ingredient, SCCS opinion SCCS/XXXX/YY on this ingredient, a PubMed study whose title names this ingredient)
- `document_specific` — the document covers a broader topic but has an ingredient-specific section (e.g., a preservatives review chapter on phenoxyethanol)
- `general_reference` — a catch-all reference work (general toxicology textbook, CosIng general inventory listing)

**Claim `support_origin`** (the nature of the evidence):
- `directly_stated` — the source explicitly states the claim (CIR QRT row literally says "Safe", SCCS opinion literally says "safe for use up to X%")
- `regulatory_inference` — you inferred the regulatory status from an authoritative source that didn't use that exact word (e.g., CosIng listing with no Annex restriction → inferred `approved`)
- `secondary_reference` — the source cites another source for the claim (review paper citing the CIR finding)
- `general_knowledge` — the claim is common knowledge, not cited (**avoid this — it produces inadmissible claims**)

**Claim `support_specificity`**:
- `ingredient_specific` — the source discusses this exact ingredient by name
- `class_specific` — the source discusses the chemical class but not this specific ingredient
- `general_reference` — the source is a general reference that doesn't single out this ingredient

**Enum discipline — do not invent new values.**

Sources and claims use similar-looking but DIFFERENT enum fields:
- `source.source_specificity`: `ingredient_specific` | `document_specific` | `general_reference`
- `claim.support_specificity`: `ingredient_specific` | `class_specific` | `general_reference`

The middle value differs (`document_specific` for sources; `class_specific` for claims). Confusing these — e.g., putting `document_specific` on a claim — means the claim falls through to `_UNKNOWN_COMBINATION` in the matrix and becomes silently inadmissible. When in doubt, use `ingredient_specific` (if the source truly names the ingredient) or `class_specific`/`general_reference` for claims.

### 5. Admissibility rule matrix

The importer uses this matrix (from `src/thedose/application/admissibility.py`):

| support_origin + support_specificity | Outcome |
|--------------------------------------|---------|
| `directly_stated` + `ingredient_specific` | **admissible** |
| `regulatory_inference` + `ingredient_specific` | admissible, marked inferred-authoritative |
| `directly_stated` + `class_specific` | **inadmissible** (too broad) |
| `directly_stated` + `general_reference` | **inadmissible** (too broad) |
| `secondary_reference` + anything | inadmissible for regulatory/threshold, evidence-tier only |
| `general_knowledge` + anything | **inadmissible** (no source) |

**What this means practically:** A claim only gets into accepted truth if it came from a directly-stated, ingredient-specific source. A CIR safety assessment titled "Final Report on the Safety Assessment of Cetearyl Alcohol" is directly_stated + ingredient_specific. A general toxicology textbook chapter mentioning cetearyl alcohol as one example is general_knowledge + class_specific.

---

## The research workflow

### Step 1: Identify the ingredient

Determine the canonical INCI name, CAS number, and ingredient class. Web search is fine. If the user gave a common name, look up the INCI.

### Step 2: Plan coverage scope

Start with this conservative scope: `["cir", "pubmed"]`. Add `"cosing"` only if the ingredient is likely Annex-listed (preservative, UV filter, colorant, banned substance). Add `"sccs"` only if an SCCS opinion plausibly exists. Drop any scope you cannot directly verify by the end of research.

### Step 3: Fetch CIR QRT

- Fetch `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf` with WebFetch
- Use the Read tool on the temp-path with `pages` to navigate alphabetically
- Find the row for the ingredient
- Map the Finding column to `RegulatoryStatus`
- Copy the Detail column into `conditions` (if `SQ`) or leave null (if `S`)
- Cite the JACT/IJT reference from the Citation column

### Step 4: Fetch SCCS opinion (if applicable)

SCCS publishes opinions at `https://health.ec.europa.eu/publications/`. Search for `SCCS opinion <ingredient-name>`. If you find one, WebFetch the PDF and read it. Source type `sccs_opinion`, authority_level `regulatory`.

### Step 5: Fetch PubMed evidence

Search PubMed (`https://pubmed.ncbi.nlm.nih.gov/?term=<ingredient>`) for safety-relevant studies. Include 2-5 studies with PMIDs in the evidence section. Each PubMed study used as a regulatory source gets its own entry in `sources[]`.

### Step 6: Build the packet

Output structure (all fields required unless noted):

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "INCI_NAME_ALL_CAPS",
    "cas_number": "NNN-NN-N or null",
    "common_names": ["Common Name 1", "Common Name 2"],
    "chemical_formula": "CxHyOz or null",
    "ingredient_class": "preservative|surfactant|emollient|humectant|uv_filter|fragrance|colorant|active or null"
  },
  "coverage_scope": ["cir", "pubmed"],
  "research_metadata": {
    "last_researched_at": "<current UTC ISO timestamp>",
    "claude_run": {
      "model": "claude-sonnet-4-6",
      "session_id": null,
      "prompt_version": "research-ingredient/1.0"
    }
  },
  "sources": [
    {
      "id": "src-cir-qrt",
      "source_type": "cir_report",
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — <INGREDIENT> row: Finding=<S|SQ|U|I>, Citation=<JACT ref>",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "<current UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    }
  ],
  "regulatory_entries": [
    {
      "jurisdiction": "cir",
      "status": "approved",
      "max_concentration": null,
      "conditions": "<Detail column text if SQ, else null>",
      "assessment_date": null,
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "<literal row text from QRT>",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex, any deterministic hash of excerpt_text is fine>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<PMID>", "<PMID>"],
    "evidence_summary": "<1-3 sentence plain-English summary of the evidence>",
    "evidence_quality": "extensive|moderate|limited|none",
    "known_concerns": ["<concern>", ...],
    "known_benefits": ["<benefit>", ...]
  }
}
```

### Step 7: Validate before writing

Before calling Write, run through the integrity checklist:
1. Every scope in `coverage_scope` has at least one corresponding `regulatory_entry`
2. Every `source_id` referenced from a claim exists in `sources[]`
3. Every claim's `support_origin`/`support_specificity` honestly reflects what the source actually said
4. No `general_knowledge` origins (they're guaranteed inadmissible)
5. CAS number has a valid Luhn-variant check digit (the pattern `\d{2,7}-\d{2}-\d` is necessary but not sufficient)
6. INCI name is all caps
7. `ingredient_class` uses one of the enum values (lowercase)

### Step 8: Write the file

Write to `research/<slug>.json` where `<slug>` is the lowercased INCI name with spaces → hyphens. For ingredients with multiple INCI words, use hyphens between them (e.g., `CETEARYL ALCOHOL` → `cetearyl-alcohol.json`).

### Step 9a: Verify excerpts against archived sources — **mandatory**

Before calling the packet done, run the source verification gate on just this packet:

```sh
uv run python docs/ops/scripts/verify_sources.py --packet <slug>
```

The gate reads each source, extracts the archived content (or fetches live), and checks whether your `support_excerpt.excerpt_text` literally appears at the claimed `page_reference`.

**Required outcome:** `✓ live`, `✓ archived`, or `✓ document`. Anything else means the packet is not verified and must be fixed before it is considered complete.

Handling each failure mode:

| Gate output | What it means | What to do |
|---|---|---|
| `✗ MISMATCH` | Your excerpt does not appear in the source. Either transcription error in the excerpt, or the claim isn't actually supported by that source. | Re-read the archived PDF at that page. Either correct the excerpt to literal source text, or re-source the claim entirely. If neither can be done, drop the scope. |
| `⚠ page-drift` | The excerpt *actually verifies* at a different page than you claimed. The verifier guarantees the `candidate_page` is a page where the full excerpt matches — not just where the ingredient name appears. | Update the `page_reference` to the candidate page. |
| `⚠ unavailable` | The live URL failed and no archive exists. | Retry the fetch, or swap to a mirror URL (e.g., PubMed → Europe PMC). If the source is permanently gone, drop it. |
| `~ partial` | At least one excerpt verified, but at least one other excerpt is `live_unavailable`/`no_content`/other non-success. The packet is not fully trust-checkable. | Address the failing excerpt per the rows above. A packet is not complete while any excerpt is non-verified — do not accept `partial` as done. |

**Do NOT weaken the excerpt to pass the gate.** The excerpt is a specific claim at a specific location. If the verifier fails, the fix is to correct the metadata or change the source — never to paraphrase the excerpt into something vaguer that happens to appear somewhere in the document.

**Do NOT skip this step.** Every authoring-time verification failure prevented here is a cleanup task you don't pay for at packet 500.

### Step 9b: Verify admissibility with packet-info

After writing, run:

```sh
uv run thedose packet-info research/<slug>.json
```

The predicted outcome should be `ACTIVE`. If it's `REJECTED`, inspect the per-claim predictions and fix the support metadata classification before calling the packet done.

### Step 10: Report the result

Tell the operator:
- File written: `research/<slug>.json`
- Source verification gate outcome (`verified_live`, `verified_archived`, or `verified_document`)
- Predicted admissibility outcome from `packet-info`
- Coverage scope (what you verified)
- Any scopes you attempted and dropped (and why)

---

## Anti-patterns to avoid

- **Inventing CAS numbers** — only use CAS numbers you verified from an authoritative source
- **Using `not_assessed` as a fig leaf** — drop the scope instead
- **Citing PubMed abstracts without reading them** — use retrieval_method `web_search` and verification_method `web_text` only for content you actually read
- **Claiming `extensive` evidence quality for 1-2 sources** — `limited` or `moderate` is more honest
- **Passing methodology commentary as `conditions`** — conditions is for regulatory restriction text only
- **Inflating `ingredient_specific` for broad reviews** — if the review covers an ingredient class, the specificity is `class_specific`

Remember: a small packet that honestly passes admissibility is worth more than a large packet that silently rejects everything.
