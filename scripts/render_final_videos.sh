#!/usr/bin/env bash
# Renders the final 3x3 videos (rows = perception P1/P2/P3, columns = controller C1/C2/C3) into ONE NEW folder.
# Uses the main matrix weights (full_run1 weights, matched C3 per perception) and scripts/render_video.py.
# Nothing existing is touched: results/full_run1/videos and results/videos_extra stay as they are.
#
#   S=$P/assets/walking_policy bash $P/scripts/render_final_videos.sh
#
# Optional environment variables:
#   P      project folder        (default /work/ai4_test_train/openexo-project-ai4)
#   PY     python with mujoco    (default: python3; use the same one you used for run_matrix.py)
#   W      weights folder        (default $P/results/full_run1/weights)
#   OUT    output folder         (default $P/results/videos_final)
#   CONDS  conditions            (default "nominal delay harsh"; all: "nominal noisy dropout delay harsh")
#   SEED   episode seed          (default 3, the seed also used for the signal figures; a chosen illustration, not a result)
#   STEPS  control steps / video (default 450 = 15 s at 30 Hz)
#   PEAK   exo peak              (default 0.3)
#   CK     walking-policy checkpoint (optional, passed as --checkpoint)
# Resumable: a video that already exists is skipped. A short README.md is written next to the videos.
set -euo pipefail
P=${P:-/work/ai4_test_train/openexo-project-ai4}
S=${S:?set S to the walking policy session folder, e.g. S=\$P/assets/walking_policy}
PY=${PY:-python3}
RES=$P/results
W=${W:-$RES/full_run1/weights}
OUT=${OUT:-$RES/videos_final}
CONDS=${CONDS:-"nominal delay harsh"}
SEED=${SEED:-3}
STEPS=${STEPS:-450}
PEAK=${PEAK:-0.3}
ck=()
[ -n "${CK:-}" ] && ck=(--checkpoint "$CK")
mkdir -p "$OUT/logs"
export PYTHONPATH=.:$P
cd "$P/myoassist"

for f in "$W/p2_tcn.pt" "$W/p3_c1_gait.pt" "$W/p3_c2_impedance.pt" "$W/p3_c3_ppo.pt" "$W/c3_ppo.zip"; do
  [ -f "$f" ] || { echo "missing $f (set W to the folder with the weights of the main run)"; exit 1; }
done
# C3 trained per perception (the matched main matrix); falls back to the single oracle C3 for a perception without a file
PATTERN="$W/c3_{perception}.zip"
ls "$W"/c3_p*.zip 2>/dev/null | head -5 || true

for cond in $CONDS; do
  out="$OUT/grid_${cond}_seed${SEED}.mp4"
  if [ -f "$out" ]; then echo "skip $out (exists)"; continue; fi
  echo "=== rendering $cond (seed $SEED, $STEPS steps) ==="
  $PY -u "$P/scripts/render_video.py" --env sim --session "$S" "${ck[@]}" \
      --grid --condition "$cond" --seed "$SEED" --steps "$STEPS" --peak "$PEAK" \
      --p2-weights "$W/p2_tcn.pt" --p3-dir "$W" --c3-weights "$W/c3_ppo.zip" --c3-weights-pattern "$PATTERN" \
      --out "$out" 2>&1 | tee "$OUT/logs/render_${cond}.log"
done

cat > "$OUT/README.md" <<EOT
# Final videos (3x3: perception x controller)

Rows: P1 (fixed EKF), P2 (TCN), P3 (control-aware TCN). Columns: C1 (gait rule), C2 (adaptive impedance), C3 (PPO).
Each tile: simulated human, stance estimate vs truth (green outline = correct) and a strip chart of the true,
estimated and measured right-ankle angle and both exoskeleton commands.

Episode seed $SEED, $STEPS control steps (30 Hz), peak $PEAK. The seed is one illustrative episode, not a result;
the results are in results_final/ (10 evaluation seeds per cell). Weights: $W.

Files: $(cd "$OUT" && ls grid_*.mp4 2>/dev/null | tr '\n' ' ')
EOT
echo; echo "Done. Videos in $OUT:"; ls -la "$OUT"/*.mp4
