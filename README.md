# Securities ownership & transfer: SQLite vs PostgreSQL vs EVM (Anvil)

Thesis prototype. Three backends behind the same FastAPI interface, plus experiments that
compare their **functional guarantees** (authorization, auditability, concurrency correctness,
atomic settlement) and the **cost** of those guarantees.

```
client/       HTTP client (sdk.py) + shared test accounts — used by experiments, tests and UI
backend/      centralized_api (SQLite, :8000) · blockchain_api (Anvil, :8001) · postgresql_api (:8002)
              auth.py, audit.py, dvp_flow.py, config.py are shared by the database backends
contracts/    SecurityRegistry.sol (+ DvP), CashToken.sol
experiments/  v2/ = current experiments; the files directly in experiments/ are the original ones
ui/app.py     Streamlit UI
docs/LEARNING.md   step-by-step explanation of every change (Chinese), exercises, thesis mapping
```

Quick start:

```bash
pip install -r requirements.txt      # plus: Anvil (foundry) and a local PostgreSQL
FRESH=1 scripts/start_all.sh
streamlit run ui/app.py
QUICK=1 scripts/run_all_experiments.sh
```

The git history has one commit per step (Step 0 = original upload). See `docs/LEARNING.md`.
