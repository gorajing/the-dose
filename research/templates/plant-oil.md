---
class: plant_oils
canonical_class_label: Plant Oils (Cold-Pressed and Refined Whole Seed/Fruit/Nut Oils)
inci_class_examples: [SIMMONDSIA CHINENSIS (JOJOBA) SEED OIL, HELIANTHUS ANNUUS (SUNFLOWER) SEED OIL, ARGANIA SPINOSA KERNEL OIL, RICINUS COMMUNIS (CASTOR) SEED OIL, PERSEA GRATISSIMA (AVOCADO) OIL, OLEA EUROPAEA (OLIVE) FRUIT OIL, COCOS NUCIFERA (COCONUT) OIL, PRUNUS AMYGDALUS DULCIS (SWEET ALMOND) OIL, BUTYROSPERMUM PARKII (SHEA) BUTTER, RUBUS IDAEUS (RASPBERRY) SEED OIL]
typical_ingredient_class_field: emollient
covers_approximate_pct_of_corpus: 6-10%
---

## 2. Class definition + boundaries

Plant oils are whole-oil preparations of named plant species (typically seed, kernel, fruit, or nut oils) used as emollients in cosmetic formulations. Most are triglyceride mixtures (fatty-acid esters of glycerol); the notable exception is jojoba (Simmondsia Chinensis), which is a liquid wax ester rather than a triglyceride. CIR consistently rates plant oils `S` (Safe, unconditional) when not contaminated by sensitization-relevant trace constituents.

`ingredient_class` = `emollient` for all plant oils. Even when an oil also serves a fragrance role (essential oils — typically Lavandula, Rosa, Mentha) it gets a different class; pure triglyceride/wax oils used for skin-conditioning are `emollient`.

**In:** Cold-pressed or refined whole-fruit/seed/kernel/nut oils with named species (e.g., "Helianthus Annuus (Sunflower) Seed Oil", "Argania Spinosa Kernel Oil", "Persea Gratissima (Avocado) Oil"). The CIR assessment scope typically covers the oil + butter + wax + unsaponifiables of one species (Simmondsia Butter + Seed Oil + Wax under one report).

**Out:** Essential oils (Lavandula Angustifolia Oil, Mentha Piperita Oil) — assessed as fragrances, not plant oils. Hydrogenated plant oils (Hydrogenated Vegetable Oil, Hydrogenated Castor Oil) — distinct INCIs, may have separate assessments. Oil-derived isolates (Squalane, Lanolin Alcohol, Tocopherol from oils) — separate ingredients.

**Ambiguous:** Mineral-derived emollients (Petrolatum, Mineral Oil) are NOT plant oils — they're petroleum-derived and have entirely separate regulatory framing. Synthetic emollient esters (Caprylic/Capric Triglyceride, Isopropyl Myristate) are NOT plant oils even when nominally "naturally-derived" — separate class with its own template (`emollient-esters`).

---

## 3. Common source targets

### CIR

- **URL pattern (preferred):** `https://www.cir-safety.org/sites/default/files/QuickReferenceTable_AllConclusionTypes.pdf` (September 2022 QRT). See `docs/ops/cir_qrt_versions.md` for QRT version preference order.
- **Two CIR citation patterns for plant oils:**
  1. **Plant-oil mega-report** (`IJT 36(Suppl. 3):51-129, 2017`) — covers ~12 plant oils as a single 2017 group: Helianthus, Rubus, Ribes, Persea Gratissima, Pistacia Vera, Plukenetia Volubilis, Schinziophyton Rautanenii, Sclerocarya Birrea, Silybum Marianum, plus a few others. Each is named individually in the QRT row → `support_specificity: ingredient_specific`. Use this citation when the QRT row's Citation column points to it.
  2. **Standalone species reports** — older or higher-profile species often have their own reports (Simmondsia/Jojoba: Amended Final Report 09/08, original JACT 11(1):57-74, 1992; Cocos Nucifera: 2023 group; Olea Europaea: separate older assessment). Check the QRT citation column to identify which.
- **Finding pattern:** Plant oils are almost universally `S` (Safe) with no qualifier. They're chemically simple (triglyceride mixtures or jojoba's wax ester), low sensitization risk, long history of safe topical use. The rare exceptions are oils with significant naturally-occurring sensitizers (e.g., walnut/pecan oils sometimes flagged for nut-allergen cross-reactivity — encode in `known_concerns`, not `conditions`).
- **Typical page locations in QRT:** P-section (Persea, Pistacia, Plukenetia, Prunus ~pp. 100-110), S-section (Schinziophyton, Sclerocarya, Silybum, Simmondsia ~pp. 115-120), A-section (Argania ~p. 8), R-section (Rubus, Ricinus ~pp. 110-115), C-section (Cocos, Camellia ~p. 25), H-section (Helianthus ~p. 65). Verify by opening the PDF.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (the QRT row names the specific oil INCI)

### CosIng

- **Annex-listed?** No. Plant oils are general-inventory ingredients with no Annex restrictions. The exception is Peanut Oil (Arachis Hypogaea Oil), which the EU Cosmetics Directive lists in Annex III (Entry 1) requiring purity testing for protein residues — that's a genuine conditional approval for nut allergen risk. Most other plant oils have no Annex listing.
- **Retrieval reality:** CosIng `/details/` URLs are JS-rendered SPAs. **Drop `cosing` from coverage_scope** unless the oil is on Annex III/V (rare; verify before claiming).

### SCCS

- **Likely to have an opinion?** No, for typical plant oils. SCCS opinions cover ingredients under EU regulatory scrutiny — plant oils almost never trigger this. Drop `sccs` from coverage scope.

### PubMed

- **Typical yield:** Variable. High-profile cosmetic oils (jojoba, argan, coconut, olive, shea) have hundreds of dermatology/cosmetic papers. Lesser-known oils (Plukenetia, Schinziophyton, Sclerocarya) may yield only the CIR group report's PubMed-indexed publication.
- **Useful search terms:** `[common name] AND (skin OR cosmetic OR topical OR safety)`. Use the common name (jojoba, argan, sunflower) rather than INCI — Latin names yield mostly botany papers.
- **Typical evidence quality:** `moderate`. CIR S-finding plus 1-2 cosmetic-relevance reviews is enough.
- **`verification_method`:** `web_text` (PubMed abstract)
- **`source_specificity`:** depends on whether the abstract names the species

### Brand pages / EWG

- Skip. Plant oils are uncontroversial; brand framing and EWG scores add no signal beyond CIR.

---

## 4. Class-specific source-record reuse pattern

This is the W3.2 lock+cipher. Two patterns depending on which CIR report covers the oil:

**For oils in the IJT 36(Suppl. 3):51-129, 2017 mega-report**:
- Multiple oils share the SAME `src-cir-qrt` URL (the QRT) and the SAME underlying CIR Final Report PDF.
- Reuse the source records verbatim across mega-report members; only update the QRT excerpt text to the specific oil's QRT row title.
- Examples: Helianthus, Rubus, Persea Gratissima, Sclerocarya, Schinziophyton, Plukenetia Volubilis, Silybum Marianum.

**For oils with standalone CIR reports** (Simmondsia/Jojoba, Cocos Nucifera, Olea Europaea, etc.):
- Each oil has its own CIR Final Report. Source records are unique per oil.
- Reuse only the STRUCTURAL pattern (ingredient_class: "emollient", coverage_scope: ["cir", "pubmed"], CosIng dropped per JS-SPA).

**To determine which pattern applies**: open the QRT for the oil in question. If the Citation column reads `IJT 36(Suppl. 3):51-129, 2017`, it's the mega-report. Otherwise it's a standalone.

**Re-research per ingredient:**
- QRT row text + page number (each oil is on a different alphabetical page)
- CAS number — most plant oils have CAS numbers (often 8XXX-series for natural products); Simmondsia Seed Oil = 90045-98-0; Helianthus Annuus Seed Oil = 8001-21-6
- `chemical_formula`: typically null for oils (mixtures, no single formula)
- Lipid composition / fatty acid profile in `evidence_summary` — this is the marketing-relevant differentiation between oils
- Species-specific notes in `known_benefits`: jojoba = wax-ester chemistry mimics sebum; argan = vitamin E content; rosehip = retinoid content; etc.
- `known_concerns`: contact sensitization in compositae-family-sensitized individuals (sunflower, calendula, chamomile derivatives); ingredient-quality/adulteration notes; class-specific toxicities that DON'T apply topically (e.g., simmondsin oral toxicity for jojoba — flag as not topically relevant, don't suppress)

---

## 5. Validation packet — Argania Spinosa Kernel Oil

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "ARGANIA SPINOSA KERNEL OIL",
    "cas_number": "223747-87-3",
    "common_names": ["Argan oil", "Argania spinosa kernel oil"],
    "chemical_formula": null,
    "ingredient_class": "emollient"
  },
  "coverage_scope": ["cir", "pubmed"],
  "research_metadata": {
    "last_researched_at": "<UTC ISO timestamp>",
    "claude_run": {
      "model": "claude-sonnet-4-6",
      "prompt_version": "plant-oil/1.0",
      "session_id": null
    }
  },
  "sources": [
    {
      "id": "src-cir-qrt",
      "source_type": "cir_report",
      "title": "CIR Quick Reference Table (September 2022) — ARGANIA SPINOSA KERNEL OIL row: Finding=<S>, Citation=<verify>",
      "url": "https://www.cir-safety.org/sites/default/files/QuickReferenceTable_AllConclusionTypes.pdf",
      "publication_date": "2022-09-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "regulatory",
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
      "conditions": null,
      "assessment_date": "<verify>",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Argania Spinosa Kernel Oil | S | | <citation>",
        "page_reference": "QuickReferenceTable_AllConclusionTypes.pdf, p. <verify>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<verify, ingredient-specific only>"],
    "evidence_summary": "Argania Spinosa Kernel Oil is the cold-pressed oil from the kernels of the argan tree (Argania spinosa, Sapotaceae), traditional to Morocco. Lipid profile: ~45% oleic acid, ~35% linoleic acid, plus tocopherols (vitamin E) and squalene as minor unsaponifiables. CIR Expert Panel rated S (Safe).",
    "evidence_quality": "moderate",
    "known_concerns": [],
    "known_benefits": [
      "High vitamin E (tocopherol) content provides antioxidant protection in topical use",
      "Linoleic acid (essential fatty acid) supports skin barrier function",
      "CIR-assessed safe in cosmetic use",
      "Long history of dermatological and cosmetic use; well-tolerated"
    ]
  }
}
```

---

## 6. Notes for future class members

- **The IJT 36(Suppl. 3):51-129, 2017 mega-report** is the load-bearing CIR citation for ~12 plant oils. Worth pre-archiving the PDF as a corpus asset for repeated reference. When authoring a packet for any of those species, the QRT row links to the same Citation.
- **Wax-vs-triglyceride distinction**: jojoba is the corpus's only liquid-wax oil; everything else is triglyceride. This affects skin-feel, oxidative stability, and sometimes regulatory framing (waxes are sometimes assessed under separate "wax" CIR reports). When authoring a wax-shaped oil, verify which CIR report covers it.
- **Allergen-relevant species**: nut-derived oils (almond, peanut, hazelnut, walnut, pecan) carry contact-sensitization risk in nut-allergic individuals. Document in `known_concerns` with the protein-residue framing if applicable. Peanut Oil specifically is on EU Annex III with purity-testing requirement — the only plant oil with a real EU regulatory restriction.
- **"Refined" vs "unrefined" / "cold-pressed" vs "expeller-pressed"**: these processing distinctions don't usually change the CIR assessment (which covers the INCI as a single ingredient), but they do affect the unsaponifiable fraction (vitamin E, polyphenols) that drives marketing claims. Note in `evidence_summary` if relevant.
- **Refresh trigger**: Plant oil CIR assessments tend to be very stable — the 1992 Simmondsia report has been in continuous use for 30+ years. Don't expect refresh triggers unless a specific safety concern surfaces (e.g., simmondsin oral toxicity, which the CIR addressed without changing the oil's topical S finding).
