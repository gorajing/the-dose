---
packet: titanium-dioxide
claim_index: N/A
support_origin: directly_stated
support_specificity: class_specific
matrix_classification: INADMISSIBLE_CLASS_SPECIFIC
reviewer_suggestion: ADMISSIBLE
created_at: 2026-04-17
acknowledged_at: 2026-04-20
ingredient: TITANIUM DIOXIDE
jurisdiction: sccs
---

> **Checkpoint #1 (2026-04-20):** Acknowledged as edge case, not yet a
> matrix gap. The proposed amendment (`grade_specific` / `nano_form`
> sub-scope) is structurally interesting but rests on a single packet so
> far. Watch for similar grade-distinction cases in upcoming tranches
> (zinc oxide, iron oxides, silica, other UV filters with nano forms).
> If 2-3 more accumulate by checkpoint #4 (~packet 200), promote to a
> matrix revision proposal at that checkpoint.

## Why the matrix outcome feels wrong

SCCS opinions SCCS/1516/13 (2013) and SCCS/1583/17 (2017) evaluate TiO2 *nano form* as a UV filter in sunscreens and conclude it does not pose risk via dermal route at up to 25%. These opinions are ingredient-specific to nano-form TiO2 but not to the general "TITANIUM DIOXIDE" INCI entry (which covers both non-nano and nano grades). Under the current admissibility model, these nano-form opinions cannot be used as ingredient_specific claims for a general TITANIUM DIOXIDE packet — they would be class_specific at best.

The packet currently uses only SCCS/1617/20, which covers pigmentary (non-nano) TiO2 in the inhalation route context. This leaves the nano-grade dermal safety evidence from SCCS/1516/13 and SCCS/1583/17 unused.

## Source context

- SCCS/1516/13 (July 2013): TiO2 nano UV filter in sunscreens at up to 25% not posing risk. Nano-grade only.
- SCCS/1583/17 (2017): revision/update of nano-form TiO2 UV filter opinion. Nano-grade only.
- SCCS/1617/20 (October 2020): pigmentary TiO2 inhalation-route opinion. Covers non-nano and notes applicability constraints.
- SCCS/1661/23 (May 2024): scientific advice on TiO2 in oral cosmetic products; raises genotoxicity concerns for most grades in oral route.

## Suggested matrix amendment (if any)

Consider adding a nano_form sub-scope or a grade_specific flag that allows nano-form SCCS opinions to be admitted as ingredient_specific for a nano-grade product, while remaining class_specific for a general TiO2 packet. This would require product-level or formulation-level ingredient records that distinguish nano vs. non-nano grade.

## Additional edge case: France E171 pre-ban

France's 2020 national action on TiO2 (E171 food additive pre-ban) was directed at the oral/ingestion route and the food additive form, not cosmetic use. The known_concerns field in the packet notes this to avoid confusion, but no regulatory entry was modeled for it because the French measure does not constitute a cosmetic-use restriction under Regulation 1223/2009. Future EU oral cosmetic restrictions (if SCCS/1661/23 triggers rule changes for toothpastes/lipsticks) should trigger a packet re-research.
