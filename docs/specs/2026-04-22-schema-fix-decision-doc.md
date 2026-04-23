# Schema Fix Decision Doc — Drop UNIQUE + Aggregate

**Status:** Draft / for Jin's decisions before implementation.
**Date:** 2026-04-22 (after Tranche 2 sub-batch 2 lands)
**References:**
- `docs/specs/2026-04-20-structured-conditional-approval-proposal.md` — the original proposal + audit-corrected update section
- `src/thedose/infrastructure/persistence/models/research_snapshot.py:137` — the UNIQUE constraint
- `src/thedose/domain/scoring/dimensions.py:202` — `assess_regulatory_consensus`
- `src/thedose/domain/ingredients/entities.py:153` — `get_regulatory_entry_for`

## What this doc is

The proposal lists three options (A: product-type field; B: full discriminated union; intermediate: drop UNIQUE + aggregate). Per yesterday's audit-corrected discussion, we picked the **intermediate** path. This doc pins the open implementation decisions BEFORE I touch code, so the actual fix is mechanical.

**What this doc is NOT**: a full design spec. It assumes the intermediate path is decided and the proposal's framing is current.

---

## Open decisions (Jin to confirm)

### Decision 1: Aggregation semantics in `get_regulatory_entry_for`

Today (`src/thedose/domain/ingredients/entities.py:153`):

```python
def get_regulatory_entry_for(self, jurisdiction: Jurisdiction) -> RegulatoryEntry | None:
    """Return the regulatory entry for a given jurisdiction, or None."""
    for e in self.regulatory_entries:
        if e.jurisdiction is jurisdiction:
            return e
    return None
```

After dropping the UNIQUE constraint, an ingredient may have N entries for one jurisdiction. The signature has to evolve. Three concrete options:

**(D1-a) Return list, callers aggregate**

```python
def get_regulatory_entries_for(self, jurisdiction: Jurisdiction) -> list[RegulatoryEntry]:
```

Callers (web `getVerdictTier`, `assess_regulatory_consensus`) decide aggregation per their use case. Most flexible; pushes complexity to consumers.

**(D1-b) Aggregate inside, return synthetic single entry**

```python
def get_regulatory_entry_for(self, jurisdiction: Jurisdiction) -> RegulatoryEntry | None:
    """Returns a synthetic entry aggregating all entries for the jurisdiction.
    max_concentration = min of non-null caps; status = most-restrictive; conditions = '; '-joined."""
```

Callers stay unchanged. But the synthetic entry is a fiction (no real `source_id` for it), and the aggregation rules are baked into the entity layer.

**(D1-c) Both — keep singular method + add plural**

Backwards-compatible: `get_regulatory_entry_for` returns the most-restrictive entry; `get_regulatory_entries_for` returns the full list.

**My recommendation: D1-a** (return list). Aggregation rules belong at the consumer level because the right rule differs:
- For `assess_regulatory_consensus`: collapse-to-effective-status (one-per-jurisdiction logical consensus)
- For web verdict pill: pick most-restrictive cap + conditions display
- For product-page rendering with product context: filter to the relevant per-product cap

Pushing aggregation into the entity hides those distinct rules.

**Cost of D1-a**: 2 callsites need updates (`get_regulatory_entry_for` is currently called only in tests according to my grep — need to verify). The web `getVerdictTier` already iterates `regulatory_entries` directly, so it's already pluralized.

---

### Decision 2: `assess_regulatory_consensus` aggregation rule

Currently (`src/thedose/domain/scoring/dimensions.py:202-264`):

```python
entries = ingredient.regulatory_entries
assessed = [e for e in entries if e.status is not RegulatoryStatus.not_assessed]
statuses = {e.status for e in assessed}
checked_count = len(assessed)
# checks banned, len(statuses) > 1 = discrepancy, etc.
```

With multiple entries per jurisdiction, **`checked_count` will inflate the "jurisdictions assessed" count**. Today benzyl alcohol with 2 cosing entries would show `checked_count = 3` (1 CIR + 2 cosing) and could wrongly cross `JURISDICTIONS_FOR_CONSENSUS` (presumed 3) on what's really 2 distinct jurisdictions.

Fix shape:

```python
# Group by jurisdiction first
by_jurisdiction = defaultdict(list)
for e in assessed:
    by_jurisdiction[e.jurisdiction].append(e)

# Per-jurisdiction effective status (decision point: how to aggregate?)
effective_statuses = {
    j: most_restrictive_status(entries) for j, entries in by_jurisdiction.items()
}

checked_count = len(by_jurisdiction)  # distinct jurisdictions, not entry count
```

**Decision: how to aggregate status within a jurisdiction?**

Cases I can imagine:
- All same status (e.g., 2 cosing entries both `restricted` — benzyl alcohol case): effective = `restricted`. Easy.
- Mixed status within a jurisdiction (one `approved` + one `restricted`): effective = `restricted` (most-restrictive). Defensible.
- One `not_assessed` + one `approved`: filter out not_assessed, effective = `approved`. Already standard.

**My recommendation:** `most_restrictive_status` = ranked priority `banned > restricted > approved > not_assessed`; pick the highest-ranked status present.

This aligns with F5E3's "keep tier coarse" — within a jurisdiction, the most-restrictive view is the conservative one.

---

### Decision 3: Backfill scope for benzyl + benzoic

Two existing packets are tactically collapsed (one cosing entry each, prose in conditions):
- `research/benzoic-acid.json` — three caps (leave-on 0.5%, oral 1.7%, rinse-off 2.5%) collapsed to one cosing entry at 0.5%
- `research/benzyl-alcohol.json` — preservative cap + allergen disclosure collapsed to one cosing entry at 1.0%

Two backfill options post-schema-fix:

**(D3-a) Re-research and split into multiple entries**

Author benzoic acid as 3 cosing entries (one per product type); benzyl alcohol as 2 cosing entries (Annex V + Annex III). More work; data is already gathered so really just packet-edit work.

**(D3-b) Leave collapsed; only future packets use multi-entry**

Existing packets stay as-is; the schema can now represent multi-entry but we don't re-encode the back-catalog.

**My recommendation: D3-a, scoped narrowly.** Re-encode the 2 existing packets to use multiple entries. Reasons:
- The data is already in the packet (in conditions text + safety_thresholds); just restructuring
- Avoids inconsistency where future packets use multi-entry but back-catalog uses prose
- Both ingredients are high-frequency; the consumer-facing display improvement is real
- ~15 min of work per packet, no new research

---

### Decision 4: ProductType enum addition (`oral`)

Current enum (`src/thedose/domain/products/value_objects.py:62-70`):

```python
class ProductType(Enum):
    leave_on = "leave_on"
    rinse_off = "rinse_off"
    lip = "lip"
    eye = "eye"
    baby = "baby"
    spray_inhalation = "spray_inhalation"
```

Adding `oral = "oral"` enables benzoic acid's oral cap to be represented in `safety_thresholds` properly (currently dropped + captured in conditions).

**Pros**: small enum addition; restores oral product safety scoring (currently `unassessable` for oral hygiene products containing benzoic acid).
**Cons**: any switch/match statements on ProductType would need an `oral` arm. Need to grep to confirm scope.

**Decision: add or defer?**

**My recommendation: ADD**. The cost is small and the data loss without it is real (oral hygiene products with benzoic acid are silently misscored as `unassessable` instead of evaluated against the 1.7% oral cap).

---

### Decision 5: Migration mechanics

Alembic migration to drop the UNIQUE constraint. Mechanical:

```python
def upgrade():
    op.drop_constraint(
        "uq_snapshot_regulatory_entries_jurisdiction",  # verify actual name
        "snapshot_regulatory_entries",
        type_="unique"
    )

def downgrade():
    op.create_unique_constraint(
        "uq_snapshot_regulatory_entries_jurisdiction",
        "snapshot_regulatory_entries",
        ["snapshot_id", "ingredient_id", "jurisdiction"]
    )
```

**No data migration needed** — existing data has at most 1 entry per (snapshot, ingredient, jurisdiction) by construction (the constraint enforced it). The migration just relaxes the constraint going forward.

**Decision: keep `downgrade()` operational?** Standard practice. No reason not to.

---

## Test scope

After the fix, these new tests are needed:

1. **Domain layer** (`tests/unit/domain/`)
   - `test_assess_regulatory_consensus_multi_entry_per_jurisdiction.py`
     - 2 cosing entries (both restricted) → `checked_count=1`, not 2
     - 1 cosing entry approved + 1 cosing entry restricted → effective=restricted
     - banned-somewhere still wins
   - `test_get_regulatory_entries_for_returns_list.py` (if D1-a chosen)

2. **Integration layer** (`tests/integration/`)
   - `test_import_packet_with_multi_entry_per_jurisdiction.py`
     - Import a packet with 2 cosing entries; verify both persist
     - Verify the (snapshot, ingredient, jurisdiction) tuple isn't blocked

3. **Backfill verification**
   - Re-imported benzyl-alcohol.json shows 2 cosing entries (preservative + allergen)
   - Re-imported benzoic-acid.json shows 3 cosing entries (leave-on, oral, rinse-off)
   - Existing tests for single-entry case still pass (no regression)

Estimated test count: ~8-10 new unit tests + 2-3 integration tests.

---

## Implementation sequence (if all decisions confirm my recommendations)

1. **Migration** (~10 min): Drop UNIQUE constraint, add `oral` to ProductType
2. **Entity layer** (~15 min): Add `get_regulatory_entries_for` (plural, returns list); keep singular as deprecated wrapper that returns first
3. **Scoring layer** (~30 min): Update `assess_regulatory_consensus` to group by jurisdiction; add `most_restrictive_status` helper
4. **Web layer** (~15 min): Verify `getVerdictTier` already iterates entries; add multi-entry handling for cosing if needed
5. **Tests** (~45 min): Write the 8-10 unit tests + 2-3 integration tests
6. **Backfill** (~30 min): Re-encode benzyl + benzoic packets with multi-entry; re-import; verify gates pass
7. **Smoke** (~10 min): Web build, full pytest, manual ingredient page check

**Total estimate: ~2.5 hours**, more honest than the original "30 min" claim.

---

## Decisions summary table (Jin to mark)

| # | Decision | My recommendation | Jin's call |
|---|---|---|---|
| 1 | get_regulatory_entry(s)_for shape | D1-a (return list) | ☐ |
| 2 | Within-jurisdiction status aggregation | most-restrictive | ☐ |
| 3 | Backfill scope | D3-a (re-encode benzyl + benzoic) | ☐ |
| 4 | Add `oral` to ProductType | ADD | ☐ |
| 5 | Migration downgrade() | KEEP standard | ☐ |

Once you mark these, the implementation is mechanical.

---

## What this doc does NOT cover

- The wider Option B (discriminated union) path — out of scope for this fix; revisit if multi-regime cases multiply
- Backfilling other existing packets (only benzyl + benzoic are affected today)
- A formal `research/templates/amino-acid.json` (separate Tranche-3 housekeeping)
- The post-QRT CIR pattern (separate runbook audit)
