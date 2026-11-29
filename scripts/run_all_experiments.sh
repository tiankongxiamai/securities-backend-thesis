#!/usr/bin/env bash
# Run the complete experiment plan once. Takes a while (mostly the blockchain).
# Every block restarts the backends with FRESH=1 so experiments do not influence each other.
#
#   scripts/run_all_experiments.sh            # default sizes
#   QUICK=1 scripts/run_all_experiments.sh    # small sizes, to check that everything runs
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${QUICK:-0}" == "1" ]]; then RUNS=20; SIZES="50 200"; REP=2; TRIALS=30; SEC=15
else RUNS=300; SIZES="100 500 1000 2000"; REP=5; TRIALS=200; SEC=30; fi

fresh() { FRESH=1 "$@" scripts/start_all.sh >/dev/null; }

# ---- Part 1: functional matrix (A, B, D) for every configuration
for cfg in "none none" "none log" "none hashchain" "signature log" "signature hashchain"; do
  set -- $cfg
  echo "== matrix AUTH_MODE=$1 AUDIT_MODE=$2"
  fresh env AUTH_MODE=$1 AUDIT_MODE=$2
  python experiments/v2/functional_matrix.py > /dev/null
done

# ---- Part 2a: cost of each guarantee on the plain workflow (sequential)
for cfg in "none none" "none log" "none hashchain" "signature hashchain"; do
  set -- $cfg
  echo "== baseline AUTH_MODE=$1 AUDIT_MODE=$2"
  fresh env AUTH_MODE=$1 AUDIT_MODE=$2
  python experiments/v2/baseline.py --runs "$RUNS"
done

# ---- Part 2b: concurrency (correct locking, then deliberately unsafe PostgreSQL)
for cfg in "none none for_update" "signature hashchain for_update" "signature hashchain none"; do
  set -- $cfg
  echo "== concurrency AUTH_MODE=$1 AUDIT_MODE=$2 PG_LOCKING=$3"
  fresh env AUTH_MODE=$1 AUDIT_MODE=$2 PG_LOCKING=$3
  python experiments/v2/concurrency.py --workers 1 4 16 --group 1 2 4 8 --securities "$SEC" --repeats "$REP"
done

# ---- Part 2c: audit cost vs history length
echo "== audit scaling"
fresh env AUTH_MODE=signature AUDIT_MODE=hashchain
python experiments/v2/audit_scaling.py --sizes $SIZES --repeats 10

# ---- Part 2d: DvP under crashes and races
echo "== dvp"
fresh env AUTH_MODE=signature AUDIT_MODE=hashchain ENABLE_FAULTS=1
python experiments/v2/dvp.py --trials "$TRIALS" --crash 0.1 --race 0.3

echo "All results are in results/v2/<experiment>/<timestamp>/"
