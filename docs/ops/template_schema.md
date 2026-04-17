# Class Template Schema

**Status:** Authoritative for class templates authored in Phase 0 [W3.1]. Individual templates at `research/templates/{class}.md` follow this shape.

Class templates reduce per-packet research time 20–40% by giving the production-runtime model (Sonnet after calibration passes) a structured starting point for ingredients in a known class. They encode hard-won experience about what sources to hit, what verdicts to expect, and where edge cases typically hide.

**Templates are starting points, not endpoints.** Every ingredient still requires direct source verification. A template tells the researcher *where to look first*, not *what to conclude*.

## Required sections

Each template is a single markdown file with these sections in this order.

### 1. Frontmatter

```yaml
---
class: <slug matching filename>
canonical_class_label: <human-readable label>
inci_class_examples: [<comma-separated INCI names>]
typical_ingredient_class_field: <one of: active|emollient|humectant|preservative|surfactant|uv_filter|fragrance|colorant>
covers_approximate_pct_of_corpus: <estimate, e.g., "8%">
---
```

### 2. Class definition + boundaries

One to three paragraphs. Answer:
- What chemically defines this class?
- What ingredient_class field value applies?
- What are the typical functions in cosmetic formulations?
- What's definitely IN the class, what's definitely OUT, and what's genuinely ambiguous?

Call out common misclassifications. If two ingredient classes have overlap (e.g., some glycols are both humectants AND preservative boosters), note it and explain how to classify edge cases.

### 3. Common source targets

For each jurisdiction in the typical coverage_scope, list:
- URL pattern or search path
- What to expect (e.g., "CIR QRT group assessment entry" vs "individual CIR report")
- Known retrieval quirks ("CIR QRT rows for this class usually span pages X–Y")
- Typical `verification_method` and `source_specificity` values

Example structure:

```
#### CIR
- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** Usually a single QRT row per ingredient with Finding=S. Some ingredients in this class share a group assessment (citation cites the assessment that covers multiple class members).
- **Typical page range in QRT:** <alphabetical location>
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (QRT row names the ingredient)

#### CosIng
- **Annex-listed?** <Yes/No/Depends>
- **If No:** Drop `cosing` from coverage_scope. Do NOT use `not_assessed` as a fig leaf.
- **If Yes:** <URL pattern for the Annex entry, what to look for>

#### SCCS
- **Likely to have an opinion?** <Yes/No/Depends>
- **Search path:** <if yes, how to find it>

#### PubMed
- **Typical yield:** <e.g., "3-8 safety-relevant studies per ingredient">
- **Useful search terms:** <class-specific query hints>
- **Known high-value PMIDs for this class:** <list if applicable>
```

### 4. Typical regulatory verdict patterns

What do packets in this class usually look like after production research? E.g.:

```
- CIR: approved (Finding=S, no conditions) — 85% of class
- CIR: approved with conditions (Finding=SQ) — 15% of class, usually concentration caps
- SCCS: opinion exists — 10% of class (mostly the borderline-restricted members)
- Known conflicts between jurisdictions: <rare/common, examples>
```

This is a prior, not a conclusion. Individual ingredients still need direct verification.

### 5. Class-specific admissibility gotchas

Specific patterns where the admissibility matrix is easy to misapply for this class. Examples:

```
- **Group assessment citations.** CIR QRT rows in this class often cite a *group* assessment (e.g., "IJT 31(S2):147-168, 2012" covers all 1,2-glycols). The QRT ROW is still ingredient-specific because it lists the specific ingredient by name. But the underlying assessment PDF is class-specific. When classifying:
  - The QRT row → `ingredient_specific`
  - A direct citation of the group assessment → `class_specific`, inadmissible for the specific ingredient unless the assessment has an ingredient-specific section

- **Trade-name ambiguity.** This class has several common trade names per ingredient. Use the INCI exclusively; trade names go in `common_names[]`.

- **Class_specific vs ingredient_specific in review papers.** Toxicology reviews of "preservatives in cosmetics" discuss this class broadly; a paper naming the specific ingredient 3+ times with its own section → `ingredient_specific`; a paper with a single mention → `class_specific`.
```

### 6. Known class edge cases

Ingredients in this class that routinely produce surprising packets. For each:
- INCI name
- What's surprising (e.g., NaOH has a split CIR finding — different statuses for the ingredient vs. pH-adjusted trace residue)
- How to handle it

This is where the NaOH-analyzer test case lives for the relevant class.

### 7. Class-specific glossary

Terms a researcher needs to understand for this class. Not a generic glossary — only terms that are frequently misused or misunderstood *in this class's sources*.

Example (for chelators):
- **Chelation constant (Kd)** — not a safety metric; irrelevant to regulatory status
- **Sequestration ratio** — same as above
- **Trace heavy-metal scavenging** — a use-case description, not a claim
- **"Cosmetic grade"** — not a regulatory status; means "passes a supplier's typical purity spec"

### 8. Example packet skeleton

A minimal reference packet for an archetypal member of the class. Not filled in with real data — just field shape showing which fields are typically populated vs. null for this class.

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "<INCI>",
    "cas_number": "<usually a single canonical CAS>",
    "common_names": ["<1-3 typical trade names>"],
    "chemical_formula": "<usually populated for this class>",
    "ingredient_class": "<the typical class field value>"
  },
  "coverage_scope": ["cir", "pubmed"],
  "research_metadata": { /* unchanged */ },
  "sources": [
    { /* CIR QRT entry */ },
    { /* 1-2 PubMed entries if evidence warrants */ }
  ],
  "regulatory_entries": [
    { /* CIR entry, usually directly_stated + ingredient_specific */ }
  ],
  "safety_thresholds": [ /* usually empty for this class */ ],
  "byproducts": [ /* usually empty; populate if class has known impurities */ ],
  "evidence": {
    "pubmed_pmids": ["<1-3 PMIDs>"],
    "evidence_summary": "<1-3 sentence summary>",
    "evidence_quality": "moderate",
    "known_concerns": [],
    "known_benefits": []
  }
}
```

## Template lifecycle

**Creation:** Author during Phase 0 [W3.2] by pulling patterns from 3–5 already-completed packets in the class.

**Validation:** In [W3.3], produce one new packet using the template as starting point. Confirm it passes the verification gate and `packet-info` predicts ACTIVE.

**Updates during Grind Phase:** Templates can be updated without triggering the freeze-list amendment process, BUT:
- Updates that change classification guidance (changing the support_specificity rule for a class) are effectively matrix revisions — log to `deferred_judgment/`, review at checkpoint
- Updates that add new source paths or gotchas are fine — these don't affect admissibility

**Post-launch:** The deferred classes (UV filters, surfactants, fragrance components, novel/actives) get templates when we hit them, not before.

## What NOT to put in a template

- **Pre-concluded verdicts.** The template says "ingredients in this class usually get approved"; it does NOT say "this ingredient is approved." Every ingredient is researched.
- **Opinions about ingredient safety.** The template is a research starting point, not a position statement.
- **Marketing language.** "Effective for...", "known for its...". None of that.
- **Unverified source URLs.** Only URLs you've actually used and that returned substantive content.
- **Shortcuts that skip verification.** The template tells you *where to look*, not *what to trust*.

## Reference implementations

The first 10 templates are authored in [W3.2]:

1. `research/templates/glycols.md`
2. `research/templates/fatty-alcohols.md`
3. `research/templates/polysaccharide-thickeners.md`
4. `research/templates/organic-acids.md`
5. `research/templates/chelators.md`
6. `research/templates/preservatives.md`
7. `research/templates/silicones.md`
8. `research/templates/emollient-esters.md`
9. `research/templates/humectants.md`
10. `research/templates/antioxidants.md`

Start with `humectants.md` — glycerin is already a well-researched archetype, which makes authoring easier.
