# Grind Tranche 5 — Dispatch Plan

**Branch:** `grind-tranche-5` (off clean `main` at `e32edc8`; PR #5 + #6 merged)
**Start corpus:** 258 packets
**Target:** Tactical mini-tranche focused on resolving overdue watch-list items + template completion + fragrance-allergen expansion. Soft target: 30-50 packets across 3-5 sub-batches.

## Strategic priorities (ordered by aging-policy severity)

1. **🔴 Methylparaben SCCS refresh** — flagged in checkpoint #1 (2026-04-20), unresolved through #2/#3/#4. Per the watch-list aging policy from checkpoint #4, this MUST resolve in Tranche 5 sub-batch 1 OR be formally deferred to pre-launch sprint. Acting on it now.
2. **2nd hydrolyzed-protein sample** to enable formalizing `research/templates/hydrolyzed-protein.md` (currently has only HWP from Tranche 4)
3. **Fragrance allergen expansion** — Farnesol, Isoeugenol from the original 26-allergen EU Annex III list (extending the 5 done in Tranche 3 sub-batch 9)
4. **High-frequency botanical fills** — pending freq-3 entries (Cucumis Sativus, Chamomilla, Hedera Helix, Saccharum Officinarum)
5. **Verifier substring-match fix** — Iron Oxides + Beta-Carotene + DESM motivated this; implement as side commit in this tranche per checkpoint #4 watch-list policy

## Sub-batch design

### Sub-batch 13 — overdue refresh + template completion + propagation (10)

| INCI | Type | Notes |
|---|---|---|
| **Methylparaben** | REFRESH | 4-checkpoint overdue SCCS miscitation fix; CIR + SCCS re-cite + EU Annex V max 0.4% |
| **Hydrolyzed Soy Protein** | hydrolyzed_protein 2nd sample | Enables formalizing hydrolyzed-protein.md template; should match HWP class boundary patterns |
| Farnesol | fragrance_allergen | EU Annex III; original 26 list; uses fragrance-allergens.md template |
| Isoeugenol | fragrance_allergen | EU Annex III; original 26 list; PROHAPTEN like Eugenol (bioactivation, not autoxidation) |
| Lavandula Angustifolia Oil | plant_oil | Rank 263, freq 3; contains linalool + linalyl acetate (fragrance allergens themselves) |
| Cucumis Sativus (Cucumber) Fruit Extract | botanical_extract | Rank 221, freq 3 |
| Chamomilla Recutita (Matricaria) Flower Extract | botanical_extract | Rank 283, freq 3; chamazulene + bisabolol active constituents |
| Hedera Helix Extract | botanical_extract | Rank 277, freq 3; ivy — contains hederin saponins |
| Cellulose Gum | thickener_polymer | Rank 264, freq 3 (Sodium Carboxymethyl Cellulose) |
| Saccharum Officinarum Extract | botanical_extract | Rank 266, freq 3; sugarcane — contains glycolic acid trace |

**Dispatch discipline (lessons from Tranche 4):**
- DO NOT pre-supply CAS values (3 typos in T4 sub-batch 11 alone)
- DO NOT pre-supply specific Annex entry numbers (EU Annex V got renumbered "Entry 8" → "Reference 4")
- DO NOT assert CIR coverage exists without verification
- DO inline schema reminders for safety_thresholds (`product_type/safe_concentration/threshold_source/threshold_date`) and source_type enum values

### Beyond sub-batch 13

- **Sub-batch 14**: more high-frequency botanicals + 1 more fragrance allergen for safety margin
- **Sub-batch 15**: methodology page exemplar work (Aqua/Parfum/Alcohol) — NOT packet research, web work
- Verifier `common_names` substring-match fix as side commit when convenient

## Templates to formalize this tranche

- **hydrolyzed-protein.md** (after Hydrolyzed Soy Protein lands; will have 2 samples — minimum threshold for class formalization is debatable, but with HWP's strong multi-jurisdiction pattern + Soy as 2nd, it's worth formalizing now)

## Watch list status going in

Per checkpoint #4 aging policy, items >2 checkpoints must resolve or formally defer:

- **Methylparaben SCCS miscitation** (4 checkpoints): RESOLVING THIS TRANCHE (sub-batch 13)
- **TiO2 nano-form sub-scope** (4 checkpoints): close at next checkpoint if no new evidence
- **Verifier substring-match limitation** (3 confirmed cases): IMPLEMENTING THIS TRANCHE
- **Captcha-class fetcher hardening**: still queued for pre-launch sprint
