#!/usr/bin/env bash
# Second batch of extra experiments (run after scripts/run_extra.sh; nothing that exists is overwritten):
#   A) P1 v2 = latency-compensated, noise-matched EKF with a noise-aware stance label (see bilateral_ekf.py).
#      A C3 is trained on its estimates for training seeds 0..4, and C1/C2/C3 are evaluated in all 5 conditions.
#   B) C3 training seeds 3 and 4 for P1, P2 and P3 (seeds 0, 1, 2 already exist), so every perception has 5 seeds.
#
#   S=/path/to/walking_policy_session bash scripts/run_extra2.sh
#
# Environment variables: P (project folder), PY (python), NENVS (envs per training, default 12, as in run_extra.sh),
# MAXPAR (trainings at the same time, default 6), PEAK (0.3), V2SEEDS ("0 1 2 3 4"), NEWSEEDS ("3 4").
# Resumable: finished weight files and finished matrix rows are skipped.
# Writes ONLY new files: weights/c3_*_s3|s4|v2*.zip, results/full_run1_v2s*, results/full_run1_c3seed3|4, results/c3_seeds5,
# results/logs_extra2. The existing folders (also their videos) are not touched.
set -euo pipefail
P=${P:-/work/ai4_test_train/openexo-project-ai4}
S=${S:?set S to the walking policy session folder (the --session of the main run)}
PY=${PY:-/tmp/venv/bin/python}
PEAK=${PEAK:-0.3}
NENVS=${NENVS:-12}
MAXPAR=${MAXPAR:-6}
V2SEEDS=${V2SEEDS:-"0 1 2 3 4"}
NEWSEEDS=${NEWSEEDS:-"3 4"}
RES=$P/results
W=$RES/full_run1/weights
LOGS=$RES/logs_extra2
mkdir -p "$LOGS"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH=.:$P
cd "$P/myoassist"
for f in "$W/p2_tcn.pt" "$W/p3_c3_ppo.pt" "$W/c3_ppo.zip"; do
  [ -f "$f" ] || { echo "missing $f"; exit 1; }
done

train() {  # name perception seed extra-args...
  local name=$1 perc=$2 seed=$3; shift 3
  local out=$W/$name.zip
  if [ -f "$out" ]; then echo "skip $name (exists)"; return 0; fi
  while [ "$(jobs -rp | wc -l)" -ge "$MAXPAR" ]; do wait -n || true; done
  echo "train $name"
  ( $PY -u "$P/scripts/train_c3.py" --session "$S" --perception "$perc" --peak "$PEAK" --timesteps 2000000 \
      --n-envs "$NENVS" --vec subproc --n-steps 512 --episode-steps 300 --reward mix --smooth-penalty 0.0 \
      --seed "$seed" --out "$out" "$@" < /dev/null > "$LOGS/$name.log" 2>&1 ) &
}

for s in $V2SEEDS; do train "c3_p1_ekf_v2_s$s" p1_ekf_v2 "$s"; done
for s in $NEWSEEDS; do
  train "c3_p1_ekf_s$s" p1_ekf "$s"
  train "c3_p2_tcn_s$s" p2_tcn "$s" --p2-weights "$W/p2_tcn.pt"
  train "c3_p3_aware_s$s" p3_aware "$s" --p2-weights "$W/p3_c3_ppo.pt"
done
wait
echo "trainings done"

need() {  # every weight file must exist, otherwise the matrix would silently fall back to the oracle-trained C3
  for f in "$@"; do [ -f "$f" ] || { echo "missing $f (training failed? see $LOGS)"; exit 1; }; done
}

matrix() {  # out-folder, extra args...
  local out=$1; shift
  $PY -u "$P/scripts/run_matrix.py" --env sim --session "$S" --out "$out" --seeds 10 --steps 600 --peak "$PEAK" \
      --c3-weights "$W/c3_ppo.zip" "$@" < /dev/null
}

pids=()
for s in $V2SEEDS; do
  need "$W/c3_p1_ekf_v2_s$s.zip"
  ctrl=c3_ppo; [ "$s" = "0" ] && ctrl=c1_gait,c2_impedance,c3_ppo   # C1 and C2 have no training seed
  matrix "$RES/full_run1_v2s$s" --conditions nominal,noisy,dropout,delay,harsh --perceptions p1_ekf_v2 \
      --controllers "$ctrl" --c3-weights-pattern "$W/c3_{perception}_s$s.zip" > "$LOGS/matrix_v2s$s.log" 2>&1 &
  pids+=($!)
done
for s in $NEWSEEDS; do
  need "$W/c3_p1_ekf_s$s.zip" "$W/c3_p2_tcn_s$s.zip" "$W/c3_p3_aware_s$s.zip"
  matrix "$RES/full_run1_c3seed$s" --conditions nominal,noisy,dropout,delay,harsh \
      --perceptions p1_ekf,p2_tcn,p3_aware --controllers c3_ppo --p2-weights "$W/p2_tcn.pt" --p3-dir "$W" \
      --c3-weights-pattern "$W/c3_{perception}_s$s.zip" > "$LOGS/matrix_c3seed$s.log" 2>&1 &
  pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
echo "matrices done"

# analysis over training seeds 0..4 (P1/P2/P3 and P1 v2 of the same training seed are pooled under one label)
runs=("s0=$RES/full_run1_c3per2" "s1=$RES/full_run1_c3seed1" "s2=$RES/full_run1_c3seed2")
for s in $NEWSEEDS; do runs+=("s$s=$RES/full_run1_c3seed$s"); done
for s in $V2SEEDS; do runs+=("s$s=$RES/full_run1_v2s$s"); done
$PY "$P/scripts/analyze_c3_seeds.py" --runs "${runs[@]}" --out "$RES/c3_seeds5" | tee "$LOGS/c3_seeds5.txt"
tuned=(); [ -d "$RES/full_run1_ekftuned" ] && tuned=(--tuned "$RES/full_run1_ekftuned")
$PY "$P/scripts/compare_ekf_v2.py" --fixed "$RES/full_run1_c3per2" --v2 "$RES/full_run1_v2s0" "${tuned[@]}" | tee "$LOGS/ekf_v2.txt"
echo "all done: see $LOGS/c3_seeds5.txt and $LOGS/ekf_v2.txt"
