# Grind Tranche 3 — Dispatch Plan

**Branch:** `grind-tranche-3` (off `main` at `ffd078b`)
**Start corpus:** 143 packets
**Target:** Push through as many as possible today (Jin's stretch goal, 2026-04-25). Soft target: 100-120 packets across 8-10 sub-batches. Hard floor: 50 (matches prior tranche cadence).
**Strategy:** Hybrid (option d) — front-load template-propagation clusters for momentum, mid-stream schema-fix stress tests, new-pattern establishers as sequential exemplars.

## Sub-batch design

### Sub-batch 1 — pure propagation, fastest momentum (10)

All template-driven. Should land 5-10x faster per agent than no-template runs.

| INCI | Pattern | Prior |
|---|---|---|
| Aspartic Acid | amino_acid | reuse glycine.json source records |
| Valine | amino_acid | reuse glycine.json |
| Isoleucine | amino_acid | reuse glycine.json |
| Histidine | amino_acid | reuse glycine.json |
| Phenylalanine | amino_acid | reuse glycine.json |
| Eucalyptus Globulus Leaf Oil | plant_oil | use plant-oil.md template |
| Pelargonium Graveolens Flower Oil | plant_oil | plant-oil.md |
| Cananga Odorata Flower Oil | plant_oil | plant-oil.md |
| Glycine Soja (Soybean) Oil | plant_oil | plant-oil.md |
| Panax Ginseng Root Extract | botanical_extract | use botanical-extract.md |

### Sub-batch 2 — ceramides + ferments NEW PATTERN + inorganic (10)

| INCI | Pattern | Notes |
|---|---|---|
| Ceramide 3 | ceramide | reuse ceramide-np pattern |
| Prunus Amygdalus Dulcis Oil | plant_oil | plant-oil.md (1 more for class) |
| Sucrose | sugar_polyol | reuse trehalose pattern |
| Mannitol | sugar_polyol | reuse trehalose pattern |
| Linoleic Acid | fatty_acid | reuse stearic-acid / palmitic-acid pattern |
| Myristic Acid | fatty_acid | reuse fatty-acids group |
| Leuconostoc/Radish Root Ferment Filtrate | **ferment NEW PATTERN** | sequential first; sets template |
| Bifida Ferment Lysate | ferment | reuses Leuconostoc pattern |
| Sodium Citrate | ph_buffer | small inorganic salt |
| Dipotassium Phosphate | ph_buffer | reuse potassium-phosphate pattern |

### Sub-batch 3 — schema-fix stress test (10)

The most strategic sub-batch — exercises schema-fix multi-entry encoding in production.

| INCI | Pattern | Schema-fix relevance |
|---|---|---|
| **Zinc Oxide** | UV filter / mineral_pigment | EU Annex VI cap + possible nano-form distinction (parallels TiO2) |
| Ethylparaben | preservative | EU Annex V; paraben-class regulatory complexity |
| Iodopropynyl Butylcarbamate (IPBC) | preservative | EU Annex V with concentration + product-type restrictions |
| Caprylhydroxamic Acid | preservative | newer-class preservative; possible no-CIR-coverage |
| Dehydroacetic Acid | preservative | EU Annex V listed |
| Ethyl Hexanediol | preservative | rinse-off restrictions |
| Potassium Hydroxide | other (NaOH-adjacent) | parallels NaOH conditional-use case |
| Lanolin Alcohol | other | refining-history-style restrictions possible |
| Cocamidopropyl Betaine | surfactant | impurity / nitrosamine concerns |
| Hydrogenated Polyisobutene | petroleum_emollient | parallels Petrolatum's multi-jurisdiction case |

### Sub-batch 4 — peptides NEW PATTERN + propagation (10)

| INCI | Pattern | Notes |
|---|---|---|
| Palmitoyl Tetrapeptide-7 | **peptide NEW PATTERN** | sequential first |
| Palmitoyl Pentapeptide-4 | peptide | reuse Tetrapeptide-7 pattern |
| Beta-Glucan | other | polysaccharide active |
| Carrageenan | thickener_polymer | natural gum |
| Phospholipids | other | broader than hydrogenated lecithin (sub-batch 3) |
| PCA | nmf_component | reuse glycerin/humectant pattern |
| Sodium Acetylated Hyaluronate | humectant_ha | HA derivative; reuse hyaluronate group |
| Cyclomethicone | silicone | reuse silicones template |
| Aluminum Starch Octenylsuccinate | other | starch derivative |
| Cetearyl Glucoside | nonionic_emulsifier | sugar-based surfactant |

### Sub-batch 5 — mixed cleanup (10)

| INCI | Pattern | Notes |
|---|---|---|
| Polyisobutene | petroleum_emollient | sister to hydrogenated polyisobutene |
| PEG-40 Hydrogenated Castor Oil | nonionic_emulsifier | ethoxylated castor oil |
| Methyl Gluceth-20 | other | methyl glucose ether |
| PPG-12/SMDI Copolymer | thickener_polymer | synthetic polymer |
| Bis-PEG-18 Methyl Ether Dimethyl Silane | silicone | PEG-modified silicone |
| Caprylyl Methicone | silicone | branched silicone |
| Sodium Acrylate/Acryloyldimethyl Taurate Copolymer | thickener_polymer | parallels Ammonium Polyacryloyldimethyl Taurate |
| Ammonium Acryloyldimethyltaurate/VP Copolymer | thickener_polymer | same family |
| Ascorbyl Glucoside | vitamin_c | C-derivative |
| Glyceryl Polyacrylate | other | polymer |

### Beyond sub-batch 5 — depending on time/quality

If sub-batches 1-5 land cleanly (50 packets = parity with prior tranches), continue:

- **Sub-batch 6** — more amino acids + sugar polyols (Glucose, Anhydroxylitol, Xylitylglucoside)
- **Sub-batch 7** — peptides + ferments (more samples to formalize templates)
- **Sub-batch 8-10** — backlog cleanup, mineral/inorganic, fatty alcohols

### Sub-batch 9 — fragrance allergen NEW PATTERN + completeness gaps (10)

Pre-staged 2026-04-25 mid-tranche while sub-batch 8 was in flight.

| INCI | Pattern | Notes |
|---|---|---|
| **Limonene** | **fragrance_allergen NEW PATTERN** | sequential exemplar; EU Annex III fragrance allergen with mandatory disclosure thresholds (0.001% leave-on / 0.01% rinse-off) |
| Linalool | fragrance_allergen | reuses Limonene pattern (post-exemplar) |
| Geraniol | fragrance_allergen | reuses Limonene pattern |
| Citral | fragrance_allergen | reuses Limonene pattern |
| Citronellol | fragrance_allergen | reuses Limonene pattern |
| **Iron Oxides** | **mineral_pigment exemplar #2** | sister to Zinc Oxide pattern from sub-batch 3; 21 CFR 73.2250 listing |
| Aqua | solvent | rank 1 (118 products); trivial but essential for completeness |
| Calendula Officinalis Flower Extract | botanical_extract | reuses Glycyrrhiza Inflata template |
| Chondrus Crispus Extract | botanical_extract | algae sub-pattern of botanical extracts |
| Glycyrrhiza Glabra Root Extract | botanical_extract | **REFRESH** — Glabra was already in corpus; agent upgraded to verified_archived + added glabridin/licochalcone-A distinction. **Glycyrrhiza Inflata is the actual gap** — moved to sub-batch 10 candidates |

**Dispatch strategy:** Dispatch all 10 in parallel with Limonene's prompt explicitly indicating "exemplar — other fragrance allergens will follow your structure". Accept some structural drift; clean up post-hoc if needed. Templating fragrance_allergen.md after this lands.

### Sub-batch 10 — coverage cleanup + makeup expansion (10)

Pre-staged 2026-04-25 (provisional; may rebalance based on sub-batch 9 results).

Candidates to mix from:
- **Glycyrrhiza Inflata Root Extract** (gap discovered during sub-batch 9; same CIR group as Glabra but signature constituent is licochalcone A, not glabridin)
- More fragrance allergens (Eugenol, Coumarin, Benzyl Benzoate)
- More mineral pigments / makeup (CI 77019, CI 77491, CI 77492 — color index numbers)
- Botanical extract propagation (Portulaca Oleracea, Pyrus Malus, Algae Extract)
- High-frequency gaps (Parfum at rank 131, Alcohol at rank 63)
- Coverage refresh: hyaluronate-style for stale citations

## Templates to formalize (after this tranche)

Per W3.2 cadence:
- **ferment** (after sub-batch 2's Leuconostoc + Bifida + 1 more in tranche 4)
- **peptide** (after sub-batch 4's Palmitoyl Tetra/Penta + 1 more in tranche 4)

## Dispatch protocol

Per the lessons from sub-batches 1-5 of Tranche 2:
1. Sequential sub-batch landings (don't dispatch sub-batch N+1 before N is verified + imported)
2. Use prior packets as structural priors for class-share agents (e.g., glycine.json for amino acids)
3. Hard constraints in every prompt: F5E3 conditions discipline, coverage_scope honesty, no speculative excerpts, multi-entry encoding now permitted (schema fix)
4. After each sub-batch lands: run pytest, web build smoke, commit + push
5. Don't formalize new templates until 3+ class samples validate
