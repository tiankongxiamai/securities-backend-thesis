#!/usr/bin/env bash
# Start Anvil + deploy contracts + start the three FastAPI backends.
#
#   scripts/start_all.sh                       # defaults
#   AUTH_MODE=none AUDIT_MODE=none scripts/start_all.sh   # behave like the original prototype
#   FRESH=1 scripts/start_all.sh               # also wipe SQLite files, PostgreSQL tables and restart Anvil
#
# Logs go to logs/*.log. Stop everything with scripts/stop_all.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs data

export AUTH_MODE="${AUTH_MODE:-signature}"      # none | signature
export AUDIT_MODE="${AUDIT_MODE:-hashchain}"    # none | log | hashchain
export PG_LOCKING="${PG_LOCKING:-for_update}"   # for_update | none   (none = deliberately unsafe)
export ENABLE_TAMPER="${ENABLE_TAMPER:-1}"      # 1 = allow /admin/tamper (experiments only!)
export ENABLE_FAULTS="${ENABLE_FAULTS:-1}"      # 1 = allow fault injection in DvP
ANVIL_ACCOUNTS="${ANVIL_ACCOUNTS:-60}"
export PG_POOL_SIZE="${PG_POOL_SIZE:-20}"        # enough DB connections for the concurrency experiment
export PG_MAX_OVERFLOW="${PG_MAX_OVERFLOW:-20}"

if [[ "${FRESH:-0}" == "1" ]]; then
  scripts/stop_all.sh || true
  pkill -f "anvil --port 8545" || true
  rm -f data/*.db data/*.db-wal data/*.db-shm
  psql "${PG_ADMIN_URL:-postgresql://postgres@127.0.0.1:5432/postgres}" -qc "DROP DATABASE IF EXISTS thesis_securities" -c "DROP DATABASE IF EXISTS thesis_cash" || true
  sleep 1
fi

if ! curl -s -o /dev/null -X POST -H 'Content-Type: application/json' \
     --data '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}' http://127.0.0.1:8545; then
  echo "Starting anvil with $ANVIL_ACCOUNTS accounts ..."
  nohup anvil --port 8545 --accounts "$ANVIL_ACCOUNTS" > logs/anvil.log 2>&1 &
  sleep 2
fi

(cd scripts && python compile_contracts.py && python deploy_security_registry.py)

start() {  # name port module
  pkill -f "uvicorn $3" || true
  nohup python -m uvicorn "$3" --port "$2" --log-level warning > "logs/$1.log" 2>&1 &
}
start sqlite      8000 backend.centralized_api.app:app
start blockchain  8001 backend.blockchain_api.app:app
start postgresql  8002 backend.postgresql_api.app:app
for port in 8000 8001 8002; do
  for _ in $(seq 1 30); do curl -sf -o /dev/null "http://127.0.0.1:$port/health" && break; sleep 0.5; done
  echo -n "port $port: "; curl -sf "http://127.0.0.1:$port/health" || echo "NOT RUNNING (see logs/)"; echo
done
