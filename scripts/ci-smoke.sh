#!/usr/bin/env bash
# CI smoke test for TheDose.
#
# Runs a full synthetic readiness cycle end-to-end against a fresh DB:
#   1. fresh SQLite DB + migrations
#   2. generate a synthetic corpus
#   3. dry-run the corpus
#   4. compare against a committed baseline artifact (if present)
#
# Exits non-zero on any failure: migration error, dry-run fail, or
# regression detected in compare-artifacts.
#
# Usage:
#   scripts/ci-smoke.sh                # 100 synthetic packets
#   scripts/ci-smoke.sh 500            # custom corpus size
#   CI_BASELINE=path.json scripts/ci-smoke.sh   # use custom baseline

set -euo pipefail

CORPUS_SIZE="${1:-100}"
WORKDIR=$(mktemp -d)
trap 'rm -rf "$WORKDIR"' EXIT

export DATABASE_URL="sqlite:///$WORKDIR/smoke.db"
BASELINE="${CI_BASELINE:-docs/ops/ci-baseline.json}"
ARTIFACT="$WORKDIR/dryrun.json"

echo "== CI smoke: corpus_size=$CORPUS_SIZE =="
echo "  DB:       $DATABASE_URL"
echo "  Artifact: $ARTIFACT"
echo "  Baseline: $BASELINE"
echo

echo "[1/4] Running migrations..."
uv run alembic upgrade head >/dev/null 2>&1
echo "  OK"

echo "[2/4] Generating corpus ($CORPUS_SIZE packets)..."
uv run thedose generate-test-corpus "$WORKDIR/corpus" --count "$CORPUS_SIZE" >/dev/null
echo "  OK"

echo "[3/4] Running dry-run..."
if ! uv run thedose dry-run "$WORKDIR/corpus" --artifact-path "$ARTIFACT"; then
    echo "  [FAIL] dry-run reported failure"
    cat "$ARTIFACT"
    exit 1
fi
echo "  OK"

echo "[4/4] Comparing against baseline..."
if [ -f "$BASELINE" ]; then
    if uv run thedose compare-artifacts "$BASELINE" "$ARTIFACT"; then
        echo "  OK (no regression)"
    else
        echo "  [FAIL] regression detected"
        exit 1
    fi
else
    echo "  [SKIP] no baseline at $BASELINE"
    echo "         To create one:"
    echo "           cp $ARTIFACT $BASELINE"
    echo "           git add $BASELINE && git commit -m 'chore: baseline CI smoke artifact'"
fi

echo
echo "CI smoke: PASS"
