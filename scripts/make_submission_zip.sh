#!/usr/bin/env bash
# Build submission.zip: report PDF + code + trained weights + result tables (+ optional videos).
#   REPORT=path/to/report.pdf [VIDEOS=path/to/mp4_folder] bash scripts/make_submission_zip.sh
# Run from the repository root. Packs the tracked files of the last commit (git archive), so commit first.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
: "${REPORT:?set REPORT=path/to/report.pdf}"
[ -f "$REPORT" ] || { echo "report not found: $REPORT" >&2; exit 1; }
OUT=submission; rm -rf "$OUT" "$OUT.zip"; mkdir -p "$OUT/code"
cp "$REPORT" "$OUT/report.pdf"
git archive --format=tar HEAD | tar -x -C "$OUT/code"      # tracked files of the last commit; works on macOS and Linux
if [ -n "${VIDEOS:-}" ] && [ -d "$VIDEOS" ]; then mkdir -p "$OUT/videos"; cp "$VIDEOS"/*.mp4 "$OUT/videos/" 2>/dev/null || true; fi
cat > "$OUT/README_SUBMISSION.txt" <<TXT
Project in AI - ankle exoskeleton state estimation (M. Sinka, G. Iliopoulos)

report.pdf    the report
code/         source code, trained weights (weights/), result tables (results_summary/), documentation
              start with code/HOW_TO_RUN.md (short) and code/docs/USAGE.md (full guide); code/README.md is the overview
videos/       (if present) the three 3x3 videos linked in the report

Not included: the frozen human walking policy (not our work; see HOW_TO_RUN.md section 1).
Public repository: https://github.com/smartin9111/openexo-ankle-state-estimation
TXT
( cd "$OUT" && zip -qr "../$OUT.zip" . )
rm -rf "$OUT"
du -h "$OUT.zip"
unzip -l "$OUT.zip" | tail -1
