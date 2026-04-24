# CIR QRT Versions — Discovered, Preferred, Fallback

**Status:** Documentation addendum (2026-04-23). Created in response to
Tranche 2 surfacing 7+ post-2018 CIR publications and discovering two
newer QRT versions in active use by dispatched agents.

## TL;DR

CIR maintains its Quick Reference Table as a living document. The current
runbook anchors to **`QRT-122017revised072018.pdf`** (the December 2017
QRT, revised July 2018), but **at least two newer QRT versions exist and
are usable**:

| Version | Filename | Coverage gain | Status |
|---|---|---|---|
| **December 2025** | (verified by THA agent at p. 454) | Latest; includes Tetrahexyldecyl Ascorbate (2022 assessment), all 2017-2025 amendments | **Newest** |
| **September 2022** | `QuickReferenceTable_AllConclusionTypes.pdf` | Includes Hydroxyacetophenone (2022), early post-2018 amendments | Confirmed in active agent use |
| **December 2017 / July 2018** | `QRT-122017revised072018.pdf` | Original runbook anchor; missing all 2018+ assessments | Fallback only |

**Recommendation:** New packets should preferentially use the newest QRT
version available. Existing packets citing the 2017/2018 URL are NOT
broken — those rows are still authoritative; the 2022/2025 versions add
rows but don't invalidate older ones.

---

## Why this matters

Tranche 2 (sub-batches 1-3) surfaced **7 CIR publications NOT in the
2017/2018 QRT** that ARE in newer versions:

| Ingredient | Assessment | Publication year | New QRT version |
|---|---|---|---|
| Sodium Phytate | Polyol Phosphates group | 2024 (PMID 39046084) | Sept 2022 (still didn't have this; Dec 2025 likely does) |
| Hydrolyzed Hyaluronic Acid | Hyaluronates group `FR_Hyaluronates_062023.pdf` | 2023 | Sept 2022 (no, postdates); Dec 2025 yes |
| Xylitol | Mannitol/Sorbitol/Xylitol group | 2020/2025 (PMID 39555956) | Both |
| Trehalose | Sugars/Disaccharides group | 2014/2019 (PMID 31170840) | Both |
| Hydrogenated Lecithin | Phosphoglycerides update | 2020 (PMID 32975152) | Both |
| Hydroxyacetophenone | Final Report | Oct 2022 | Sept 2022 (yes, just-in-time) |
| Tetrahexyldecyl Ascorbate | Standalone | 2022 (in IJT 41(S2):57S-75S) | Dec 2025 (only) |
| Butyloctyl Salicylate | Salicylates amended | 2025 (PMID 41243163) | Dec 2025 only |

Plus the Sept 2022 QRT has fuller "Detail" column text for SQ verdicts
than the 2017/2018 version — useful for capturing conditions accurately.

## Lookup preference order

When dispatching research-ingredient agents:

1. **Try Dec 2025 QRT first** for any ingredient. If found, use it.
2. **Fall back to Sept 2022** (`QuickReferenceTable_AllConclusionTypes.pdf`)
   if the ingredient is older than December 2025 publication.
3. **Fall back to Dec 2017/July 2018** (`QRT-122017revised072018.pdf`) if
   the ingredient is older than September 2022 publication AND wasn't in
   the September version.

## Templates that need updates

Currently the following templates hardcode the 2017/2018 URL:

- `research/templates/preservatives.md`
- `research/templates/organic-acids.md`
- `research/templates/silicones.md`
- `research/templates/glycols.md`
- `research/templates/fatty-alcohols.md`
- `research/templates/chelators.md`
- `research/templates/polysaccharide-thickeners.md`
- `research/templates/amino-acid.md` (just authored)
- And presumably the others

**Update strategy** (out of scope for tonight; queue for Tranche-3 housekeeping):
- Keep the 2017/2018 URL as the validation packet citation (for backwards
  compatibility — those rows ARE in the older QRT)
- Add a "QRT version notes" section to each template pointing to
  `docs/ops/cir_qrt_versions.md`
- For new ingredients post-2018, agents should use the newer QRT URL

## What this doc does NOT do

- Does NOT migrate existing packets to cite newer QRT URLs (those are
  still valid; existing snapshots reference the 2017/2018 URL by hash)
- Does NOT update the runbook prose itself (separate change)
- Does NOT verify SHA hashes of the newer QRTs (they're served from
  cir-safety.org with no version-pinning; treat as living documents)

## Provenance — how this was discovered

Tranche 2 dispatched agents systematically verified CIR claims by
fetching live QRTs. Three agents independently surfaced newer versions:

- **Hydroxyacetophenone agent** (sub-batch 3): fetched the September 2022
  QRT after finding the 2017/2018 version had no row for the ingredient.
- **Tetrahexyldecyl Ascorbate agent** (sub-batch 3): fetched the December
  2025 QRT after the September 2022 version also lacked a THA row.
- **Glycyrrhiza Glabra Root Extract agent** (sub-batch 4 wave 1): used
  the September 2022 QRT for fuller Detail column text on SQ verdicts.

Plus the Ferulic Acid agent (sub-batch 1) noted the Sept 2022 QRT existed
but didn't switch to it (correctly — ferulic acid is absent from both
versions).

## Action items

- [ ] (Tranche 3) Update template `URL pattern` sections to point to
      `docs/ops/cir_qrt_versions.md`
- [ ] (Tranche 3+) Optional: refresh existing packets with newer QRT
      citations only when re-research happens for other reasons (don't
      bulk-refresh just for citation updates)
- [ ] (Pre-launch sprint) Decide whether to pin a SHA hash of "the QRT we
      consider current" — the living-doc nature creates a small audit-
      trail concern
