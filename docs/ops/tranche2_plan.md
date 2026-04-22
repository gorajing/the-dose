# Grind Tranche 2 — Dispatch Plan

**Status:** Prepared 2026-04-20 (overnight). Ready to dispatch in the
morning after Jin reviews the sub-batch chunks.

**Branch:** continue on `grind-tranche-1` or open `grind-tranche-2`
(decide before dispatch).

**Target:** 50 packets net-new on disk. Frequency band 5-7
(rank 99-154 in `docs/ops/ingredient-queue.csv`).

**Selection rule:** all `non_trivial=yes`, queue `research_status !=
done`, slug not already in `research/`.

**Cadence reminder:** matrix-revision checkpoint #2 due immediately
after this tranche completes. Acknowledged-edge-case watch list (from
checkpoint #1):
- TiO2 nano-form `grade_specific` proposal — watch for similar
  grade-distinction cases (zinc oxide if it appears).
- No grade-distinction candidates appear in this tranche's selection.

## Sub-batch grouping

Five sub-batches, 8-12 each, grouped by template-reusability so each
sub-batch shares context.

### Sub-batch 1 — direct-template fits (10) — fastest

Each maps to an existing class template in `research/templates/`.

| INCI | Slug | Template |
|---|---|---|
| Glycolic Acid | glycolic-acid | organic-acids |
| Ferulic Acid | ferulic-acid | antioxidants |
| Octyldodecanol | octyldodecanol | fatty-alcohols |
| Acacia Senegal Gum | acacia-senegal-gum | polysaccharide-thickeners |
| Dimethicone Crosspolymer | dimethicone-crosspolymer | silicones |
| Benzyl Alcohol | benzyl-alcohol | preservatives |
| Benzoic Acid | benzoic-acid | preservatives |
| Sodium Phytate | sodium-phytate | chelators |
| Polyglyceryl-3 Methylglucose Distearate | polyglyceryl-3-methylglucose-distearate | emollient-esters |
| Dicaprylyl Carbonate | dicaprylyl-carbonate | emollient-esters |

### Sub-batch 2 — humectant-class (8)

Two sugar polyols, urea, an HA derivative, and four amino acids. The
amino acids are a new pattern; first one (Glycine) authored carefully
will set the de-facto template for the next four.

| INCI | Slug | Template / Strategy |
|---|---|---|
| Trehalose | trehalose | humectants (sugar polyol — close fit) |
| Xylitol | xylitol | humectants (sugar polyol — close fit) |
| Urea | urea | humectants (close fit) |
| Hydrolyzed Hyaluronic Acid | hydrolyzed-hyaluronic-acid | humectants (close fit) |
| Glycine | glycine | NEW PATTERN — amino_acid; author this one first, full care |
| Proline | proline | reuse glycine pattern |
| Alanine | alanine | reuse glycine pattern |
| Serine | serine | reuse glycine pattern |

### Sub-batch 3 — esters, fatty, niche actives (10)

| INCI | Slug | Template / Strategy |
|---|---|---|
| Isodecyl Neopentanoate | isodecyl-neopentanoate | emollient-esters |
| Butyloctyl Salicylate | butyloctyl-salicylate | organic-acids OR emollient-esters (salicylate ester) |
| Isoceteth-20 | isoceteth-20 | no template — alkyl ether nonionic |
| Palmitic Acid | palmitic-acid | organic-acids (close fit — fatty acid) |
| Hydroxyacetophenone | hydroxyacetophenone | preservatives (close fit — antimicrobial booster) |
| Tetrahexyldecyl Ascorbate | tetrahexyldecyl-ascorbate | antioxidants (close fit — Vit C ester) |
| Threonine | threonine | reuse Sub-batch 2's amino_acid pattern |
| Hydrogenated Lecithin | hydrogenated-lecithin | no template — phospholipid emulsifier |
| Coconut Alkanes | coconut-alkanes | no template — alkane hydrocarbon mixture |
| Isododecane | isododecane | no template — branched alkane |

### Sub-batch 4 — botanical, plant, specialty actives (10)

Heaviest research load — botanicals and ceramide-class extensions
typically need full-care no-template runs.

| INCI | Slug | Template / Strategy |
|---|---|---|
| Glycyrrhiza Glabra Root Extract | glycyrrhiza-glabra-root-extract | NEW PATTERN — botanical_extract (full care) |
| Dipotassium Glycyrrhizate | dipotassium-glycyrrhizate | no template — glycyrrhizin salt |
| Rosmarinus Officinalis Leaf Extract | rosmarinus-officinalis-leaf-extract | reuse Glycyrrhiza pattern (botanical_extract) |
| Aloe Barbadensis Leaf Extract | aloe-barbadensis-leaf-extract | reuse botanical_extract pattern (note: Leaf JUICE already done; this is the Extract — verify CIR scope distinction) |
| Simmondsia Chinensis Seed Oil | simmondsia-chinensis-seed-oil | NEW PATTERN — plant_oil (full care) |
| Bisabolol | bisabolol | no template — sesquiterpene alcohol |
| Madecassoside | madecassoside | no template — triterpenoid saponin |
| Ceramide AP | ceramide-ap | reuse ceramide-np packet as starting context |
| Ceramide EOP | ceramide-eop | reuse ceramide-np packet as starting context |
| Behentrimonium Methosulfate | behentrimonium-methosulfate | no template — cationic conditioner |

### Sub-batch 5 — inorganic, synthetic polymer, niche (12)

Mostly no-template; expect uneven coverage. Inorganic salts often have
limited CIR / SCCS coverage; document conservatively.

| INCI | Slug | Template / Strategy |
|---|---|---|
| Mica | mica | no template — inorganic mineral pigment |
| Magnesium Sulfate | magnesium-sulfate | no template — inorganic salt |
| Potassium Phosphate | potassium-phosphate | no template — inorganic salt |
| Petrolatum | petrolatum | no template — refined petroleum jelly |
| Polyacrylamide | polyacrylamide | no template — synthetic polymer (acrylamide-monomer concern) |
| Sodium Polyacrylate | sodium-polyacrylate | no template — synthetic polymer |
| Polyacrylate Crosspolymer-6 | polyacrylate-crosspolymer-6 | no template — synthetic polymer (cross with Acrylates Crosspolymer learnings) |
| Ammonium Polyacryloyldimethyl Taurate | ammonium-polyacryloyldimethyl-taurate | no template — synthetic polymer |
| C13-14 Isoparaffin | c13-14-isoparaffin | no template — hydrocarbon |
| Laureth-7 | laureth-7 | no template — ethoxylated alcohol (1,4-dioxane byproduct concern) |
| Dimethyl Isosorbide | dimethyl-isosorbide | no template — solvent |
| Alcohol Denat | alcohol-denat | no template — denatured ethanol |

## Class summary (50 candidates)

```
 16  other / niche (synthetic polymer, hydrocarbon, inorganic salt — mostly no template)
  5  amino_acid                  (NEW PATTERN — Glycine first, propagate)
  4  thickener_polymer           (1 polysaccharide template fit, 3 synthetic no-template)
  3  botanical_extract           (NEW PATTERN — Glycyrrhiza first, propagate)
  2  skin_lipid_ceramide         (extend ceramide-np)
  2  ph_buffer                   (no template)
  2  preservative                (preservatives template)
  2  sugar_polyol                (humectants close fit)
  2  skin_active                 (no template)
  1× vitamin_c, phospholipid, petroleum_emollient, cationic_conditioner,
     fatty_acid, silicone, nonionic_emulsifier, mineral_pigment, plant_oil,
     exfoliating_acid, fatty_alcohol, emollient_ester
```

## Template-creation candidates (post-tranche)

If Tranche 2 confirms recurrence, these become new class templates per
the W3.2 pattern:

- **amino_acid** — 5 packets in this tranche; multiple more in queue.
  Template authoring after Glycine + 1-2 more validate the pattern.
- **botanical_extract** — 3 packets here, 50+ in the deeper queue.
  Highest priority for new template after this tranche.
- **plant_oil** — 1 here but lots upcoming. Template would need to
  cover lipid composition + oxidative stability + allergen profile.

## Dispatch instructions for morning

1. **Decide branch.** Continue on `grind-tranche-1` (single-branch
   simplicity) or open `grind-tranche-2` (cleaner per-tranche history).
   Prior tranche kept everything on one branch.

2. **Update queue first.** Mark Tranche 2 candidates as `in_progress`
   in `docs/ops/ingredient-queue.csv` to prevent collision if anything
   else dispatches in parallel.

3. **Dispatch sub-batch 1 first.** Direct-template fits — fastest
   feedback loop, builds momentum, validates the dispatch protocol
   before harder ones. 10 parallel Sonnet agents.

4. **Sub-batch 2 second.** Author Glycine first (single agent, careful)
   to establish amino_acid pattern, then dispatch the remaining 4
   amino acids together with the humectants in parallel.

5. **Sub-batches 3, 4, 5 can fan out** once 1 and 2 are landing.
   Sub-batch 4 has the highest research load — consider doing it
   in two waves.

6. **Verify and import** as each sub-batch lands. Run
   `verify_sources.py` on each, batch import via
   `import-research`, smoke-test by rendering a few in the web build.

7. **Checkpoint #2** triggers automatically when the Tranche 2 net-new
   count hits 50. Log to `docs/ops/matrix_checkpoint_log.md`.

## What this tranche probably won't unlock

- Pre-launch sprint trigger is at packet 800. After Tranche 2 the
  corpus will be ~145 packets. Sprint trigger is ~13 tranches away
  (~3 months at weekly cadence).
- New template adoption (amino_acid, botanical_extract) likely happens
  during Tranche 3 or 4 — not as part of this tranche's deliverables.
