#!/usr/bin/env bash
set -euo pipefail
cd ~/fpp-utopia

STAMP="$(date +%Y-%m-%d_%H%M)"
SNAP_DIR="notes/snapshots/${STAMP}"
mkdir -p "$SNAP_DIR" logs/archive

# 1. Verify Python kernels & record checksums for key artifacts
{
  echo "# Snapshot ${STAMP}"
  for f in first_causel_coherence_raw.txt cosmic_crystal_v51.py cosmic_crystal_v51_hardened.py; do
    [ -f "$f" ] || continue
    sha="$(sha256sum "$f" | awk '{print $1}')"
    note="ok"
    if [[ "$f" == *.py ]]; then
      python3 -m py_compile "$f" && note="py_compile:OK" || note="py_compile:FAIL"
    fi
    echo "- $f | $note | sha256=$sha"
  done
} > "${SNAP_DIR}/MANIFEST.md"

# 2. Freeze latest Tab 2 log locally (outside tracked *.log pattern)
LATEST_LOG="$(ls -t logs/tab2_*.log 2>/dev/null | head -n 1 || true)"
if [ -n "$LATEST_LOG" ]; then
  cp "$LATEST_LOG" "logs/archive/$(basename "$LATEST_LOG")"
  sha256sum "$LATEST_LOG" >> "${SNAP_DIR}/MANIFEST.md"
fi

# 3. Preview without committing
git status --short
git add --dry-run .
