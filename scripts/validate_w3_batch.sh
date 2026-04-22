#!/usr/bin/env bash
# Validation helper for [W3.2] template batch — runs when all 10 template
# agents have returned. Verifies every expected file exists and every
# validation packet passes packet-info, then previews a dry-run batch
# import without touching the DB.
#
# Usage:
#   bash scripts/validate_w3_batch.sh

set -eu

EXPECTED_TEMPLATES=(
  glycols
  fatty-alcohols
  polysaccharide-thickeners
  organic-acids
  chelators
  preservatives
  silicones
  emollient-esters
  humectants
  antioxidants
)

EXPECTED_PACKETS=(
  hexylene-glycol
  myristyl-alcohol
  hydroxyethylcellulose
  lactic-acid
  tetrasodium-edta
  methylparaben
  cyclopentasiloxane
  isopropyl-myristate
  sorbitol
  ascorbic-acid
)

echo "=== 1. Template files exist ==="
missing_templates=0
for t in "${EXPECTED_TEMPLATES[@]}"; do
  if [ -f "research/templates/${t}.md" ]; then
    lines=$(wc -l < "research/templates/${t}.md")
    echo "  [+] research/templates/${t}.md  (${lines} lines)"
  else
    echo "  [X] MISSING: research/templates/${t}.md"
    missing_templates=$((missing_templates + 1))
  fi
done

echo
echo "=== 2. Validation packets exist ==="
missing_packets=0
for p in "${EXPECTED_PACKETS[@]}"; do
  if [ -f "research/${p}.json" ]; then
    size=$(wc -c < "research/${p}.json")
    echo "  [+] research/${p}.json  (${size} bytes)"
  else
    echo "  [X] MISSING: research/${p}.json"
    missing_packets=$((missing_packets + 1))
  fi
done

if [ $missing_templates -gt 0 ] || [ $missing_packets -gt 0 ]; then
  echo
  echo "Missing artifacts; cannot proceed to validation."
  exit 1
fi

echo
echo "=== 3. packet-info predictions ==="
any_fail=0
for p in "${EXPECTED_PACKETS[@]}"; do
  predicted=$(uv run thedose packet-info "research/${p}.json" --json-output 2>/dev/null \
    | python3 -c "import json,sys; print(json.load(sys.stdin)['predicted_outcome'])")
  marker="[+]"
  if [ "$predicted" != "active" ]; then
    marker="[X]"
    any_fail=1
  fi
  echo "  ${marker} ${p}: ${predicted}"
done

if [ $any_fail -gt 0 ]; then
  echo
  echo "At least one packet is not ACTIVE; investigate before importing."
  exit 2
fi

echo
echo "=== 4. Batch dry-run (no DB writes) ==="
# Use a temp directory with just the 10 new packets to preview
tmpdir=$(mktemp -d)
trap "rm -rf $tmpdir" EXIT
for p in "${EXPECTED_PACKETS[@]}"; do
  cp "research/${p}.json" "${tmpdir}/"
done
uv run thedose dry-run "${tmpdir}" \
  --artifact-path /tmp/w3-batch-dryrun.json \
  --max-rejection-rate 0.05 2>&1 | tail -10

echo
echo "=== Batch validation PASSED ==="
echo "Next: uv run thedose batch-import-research ${tmpdir}  # to actually import"
echo "Or:   use the real research/ dir after reviewing templates"
