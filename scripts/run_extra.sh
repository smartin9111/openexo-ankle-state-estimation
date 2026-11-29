#!/usr/bin/env bash
# Extra experiments after the main matrices:
#   A) P1 (EKF) tuned to each condition's encoder noise (+ a C3 trained on that EKF), harsh/noisy only change
#   B) C3 trained with more training seeds per perception (default seeds 1 and 2; seed 0 = the existing weights)
#
#   S=/path/to/walking_policy_session bash scripts/run_extra.sh
#
# Optional environment variables: P (project folder), PY (python), SEEDS ("1 2"), NENVS (envs per training, default 12),
# PEAK (0.3). Resumable: finished weight files and finished matrix rows are skipped. Needs ~1 h on the 96-core job.
set -euo pipefail
P=${P:-/work/ai4_test_train/openexo-project-ai4}
S=${S:?set S to the walking policy session folder (the --session of the main run)}
PY=${PY:-/tmp/venv/bin/python}
PEAK=${PEAK:-0.3}
SEEDS=${SEEDS:-"1 2"}
NENVS=${NENVS:-12}
RES=$P/results
W=$RES/full_run1/weights
LOGS=$RES/logs_extra
mkdir -p "$LOGS"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH=.:$P
cd "$P/myoassist"

train() {  # name perception seed extra-args...
  local name=$1 perc=$2 seed=$3; shift 3
  local out=$W/$name.zip
  if [ -f "$out" ]; then echo "skip $name (exists)"; return 0; fi
  echo "train $name"
  $PY -u "$P/scripts/train_c3.py" --session "$S" --perception "$perc" --peak "$PEAK" --timesteps 2000000 \
      --n-envs "$NENVS" --vec subproc --n-steps 512 --episode-steps 300 --reward mix --smooth-penalty 0.0 \
      --seed "$seed" --out "$out" "$@" < /dev/null > "$LOGS/$name.log" 2>&1
}

pids=()
train c3_p1_ekf_tuned p1_ekf 0 --ekf-tuned & pids+=($!)
for s in $SEEDS; do
  train "c3_p1_ekf_s$s" p1_ekf "$s" & pids+=($!)
  train "c3_p2_tcn_s$s" p2_tcn "$s" --p2-weights "$W/p2_tcn.pt" & pids+=($!)
  train "c3_p3_aware_s$s" p3_aware "$s" --p2-weights "$W/p3_c3_ppo.pt" & pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
echo "trainings done"

matrix() {  # out-folder, extra args...
  local out=$1; shift
  $PY -u "$P/scripts/run_matrix.py" --env sim --session "$S" --out "$out" --seeds 10 --steps 600 --peak "$PEAK" \
      --c3-weights "$W/c3_ppo.zip" "$@" < /dev/null
}

# A) tuned EKF: only the noisy and harsh conditions differ from the fixed setting
matrix "$RES/full_run1_ekftuned" --conditions noisy,harsh --perceptions p1_ekf --controllers c1_gait,c2_impedance,c3_ppo \
    --ekf-tuned --c3-weights-pattern "$W/c3_{perception}_tuned.zip" > "$LOGS/matrix_ekftuned.log" 2>&1 &
pids=($!)
# B) C3 with other training seeds (only the C3 column and the exo-off baseline)
for s in $SEEDS; do
  matrix "$RES/full_run1_c3seed$s" --conditions nominal,noisy,dropout,delay,harsh \
      --perceptions p1_ekf,p2_tcn,p3_aware --controllers c3_ppo --p2-weights "$W/p2_tcn.pt" --p3-dir "$W" \
      --c3-weights-pattern "$W/c3_{perception}_s$s.zip" > "$LOGS/matrix_c3seed$s.log" 2>&1 &
  pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
echo "matrices done"

runs=("s0=$RES/full_run1_c3per2")
for s in $SEEDS; do runs+=("s$s=$RES/full_run1_c3seed$s"); done
$PY "$P/scripts/analyze_c3_seeds.py" --runs "${runs[@]}" --out "$RES/c3_seeds" | tee "$LOGS/c3_seeds.txt"
$PY "$P/scripts/compare_ekf_tuned.py" --fixed "$RES/full_run1_c3per2" --tuned "$RES/full_run1_ekftuned" | tee "$LOGS/ekf_tuned.txt"
echo "all done: see $LOGS/c3_seeds.txt and $LOGS/ekf_tuned.txt"
