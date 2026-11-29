#!/usr/bin/env bash
# Third batch: several training seeds of the two perception NETWORKS (P2 and P3), not only of the PPO controller.
# Question: is the advantage (or disadvantage) of the control-aware loss repeatable, or is it the result of one training run?
#
#   S=/path/to/walking_policy_session bash scripts/run_extra3.sh
#
# For every network seed n in NETSEEDS (default "1 2 3 4"; seed 0 = the existing main run, so 5 seeds in total):
#   1. P2_n (scripts/train_p2.py --seed n) and P3_n for C1, C2 and C3 (scripts/train_p3.py --seed n, same data and steps
#      as the main run; the C3 surrogate is the oracle-trained PPO of the main run, as before)
#   2. a C3 (PPO, --seed n) trained on the estimates of P2_n and another one on P3_n
#   3. the matrix P2_n, P3_n x C1, C2, C3 in all five conditions, 10 evaluation seeds  ->  results/full_run1_net<n>
#   4. analysis over the network seeds for each controller  ->  results/net_seeds_c1|c2|c3
# P1 (no network) comes from the PPO seed with the same number (run_extra.sh / run_extra2.sh), if those folders exist.
#
# Environment variables: P, PY, PEAK (0.3), NENVS (12), MAXPAR (PPO trainings at once, default 6), NETSEEDS, DATA (the
# P2 dataset of the main run, default results/full_run1/data/p2_dataset_sim.npz).
# Resumable; writes only new files (weights/p2_tcn_n*.pt, weights/net_s*/, weights/c3_*_n*.zip, results/full_run1_net*,
# results/net_seeds_*, results/logs_extra3). Existing folders and videos are not touched.
set -euo pipefail
P=${P:-/work/ai4_test_train/openexo-project-ai4}
S=${S:?set S to the walking policy session folder (the --session of the main run)}
PY=${PY:-/tmp/venv/bin/python}
PEAK=${PEAK:-0.3}
NENVS=${NENVS:-12}
MAXPAR=${MAXPAR:-6}
NETSEEDS=${NETSEEDS:-"1 2 3 4"}
RES=$P/results
W=$RES/full_run1/weights
DATA=${DATA:-$RES/full_run1/data/p2_dataset_sim.npz}
LOGS=$RES/logs_extra3
mkdir -p "$LOGS"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH=.:$P
cd "$P/myoassist"
for f in "$DATA" "$W/c3_ppo.zip" "$W/p2_tcn.pt" "$W/p3_c3_ppo.pt"; do
  [ -f "$f" ] || { echo "missing $f"; exit 1; }
done

slot() { while [ "$(jobs -rp | wc -l)" -ge "$1" ]; do wait -n || true; done; }
need() { for f in "$@"; do [ -f "$f" ] || { echo "missing $f (a training failed? see $LOGS)"; exit 1; }; done; }

# 1. the networks (CPU, small): same settings as the main run (4000 steps, min length 40)
for n in $NETSEEDS; do
  mkdir -p "$W/net_s$n"
  if [ ! -f "$W/p2_tcn_n$n.pt" ]; then
    slot 8; echo "train p2_tcn_n$n"
    ( $PY -u "$P/scripts/train_p2.py" --data "$DATA" --steps 4000 --min-length 40 --seed "$n" \
        --out "$W/p2_tcn_n$n.pt" < /dev/null > "$LOGS/p2_tcn_n$n.log" 2>&1 ) &
  fi
  for ctrl in c1_gait c2_impedance c3_ppo; do
    [ -f "$W/net_s$n/p3_$ctrl.pt" ] && continue
    extra=(); [ "$ctrl" = "c3_ppo" ] && extra=(--c3-weights "$W/c3_ppo.zip")
    slot 8; echo "train p3_${ctrl}_n$n"
    ( $PY -u "$P/scripts/train_p3.py" --controller "$ctrl" --data "$DATA" --steps 4000 --min-length 40 \
        --peak "$PEAK" --seed "$n" "${extra[@]}" --out "$W/net_s$n/p3_$ctrl.pt" \
        < /dev/null > "$LOGS/p3_${ctrl}_n$n.log" 2>&1 ) &
  done
done
wait
for n in $NETSEEDS; do need "$W/p2_tcn_n$n.pt" "$W/net_s$n/p3_c1_gait.pt" "$W/net_s$n/p3_c2_impedance.pt" "$W/net_s$n/p3_c3_ppo.pt"; done
echo "networks done"

# 2. PPO controllers trained on the estimates of these networks
train() {  # name perception seed extra-args...
  local name=$1 perc=$2 seed=$3; shift 3
  local out=$W/$name.zip
  if [ -f "$out" ]; then echo "skip $name (exists)"; return 0; fi
  slot "$MAXPAR"; echo "train $name"
  ( $PY -u "$P/scripts/train_c3.py" --session "$S" --perception "$perc" --peak "$PEAK" --timesteps 2000000 \
      --n-envs "$NENVS" --vec subproc --n-steps 512 --episode-steps 300 --reward mix --smooth-penalty 0.0 \
      --seed "$seed" --out "$out" "$@" < /dev/null > "$LOGS/$name.log" 2>&1 ) &
}
for n in $NETSEEDS; do
  train "c3_p2_tcn_n$n" p2_tcn "$n" --p2-weights "$W/p2_tcn_n$n.pt"
  train "c3_p3_aware_n$n" p3_aware "$n" --p2-weights "$W/net_s$n/p3_c3_ppo.pt"
done
wait
echo "PPO trainings done"

# 3. matrices
pids=()
for n in $NETSEEDS; do
  need "$W/c3_p2_tcn_n$n.zip" "$W/c3_p3_aware_n$n.zip"
  $PY -u "$P/scripts/run_matrix.py" --env sim --session "$S" --out "$RES/full_run1_net$n" --seeds 10 --steps 600 \
      --peak "$PEAK" --conditions nominal,noisy,dropout,delay,harsh --perceptions p2_tcn,p3_aware \
      --controllers c1_gait,c2_impedance,c3_ppo --p2-weights "$W/p2_tcn_n$n.pt" --p3-dir "$W/net_s$n" \
      --c3-weights "$W/c3_ppo.zip" --c3-weights-pattern "$W/c3_{perception}_n$n.zip" \
      < /dev/null > "$LOGS/matrix_net$n.log" 2>&1 &
  pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
echo "matrices done"

# 4. analysis over network seeds (n0 = the main run)
analyze() {  # controller out-folder
  local ctrl=$1 out=$2 runs=("n0=$RES/full_run1_c3per2")
  for n in $NETSEEDS; do
    runs+=("n$n=$RES/full_run1_net$n")
    if [ "$ctrl" = "c3_ppo" ]; then   # P1 is trained with PPO seed n; P1 v2 likewise, where available
      [ -d "$RES/full_run1_c3seed$n" ] && runs+=("n$n=$RES/full_run1_c3seed$n@p1_ekf")
      [ -d "$RES/full_run1_v2s$n" ] && runs+=("n$n=$RES/full_run1_v2s$n")
    else                               # C1/C2 have no training: P1 is the same in every seed
      runs+=("n$n=$RES/full_run1_c3per2@p1_ekf")
    fi
  done
  $PY "$P/scripts/analyze_c3_seeds.py" --controller "$ctrl" --runs "${runs[@]}" --out "$out"
}
analyze c3_ppo "$RES/net_seeds_c3" | tee "$LOGS/net_seeds_c3.txt"
analyze c1_gait "$RES/net_seeds_c1" | tee "$LOGS/net_seeds_c1.txt"
analyze c2_impedance "$RES/net_seeds_c2" | tee "$LOGS/net_seeds_c2.txt"
echo "all done: see $LOGS/net_seeds_c3.txt, net_seeds_c1.txt, net_seeds_c2.txt"
