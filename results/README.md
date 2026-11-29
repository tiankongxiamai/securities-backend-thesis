# Example results (QUICK=1 run, sandbox, 2026-11-29)

Produced by `QUICK=1 scripts/run_all_experiments.sh` on a single sandbox machine, after the
receipt-polling fix. Small sizes, only meant to show that every experiment runs and what the
output looks like. **Do not use these numbers in the thesis** — rerun on your own machine
without QUICK=1.

    results/v2/functional_matrix/<tag>/matrix.md   one table per AUTH/AUDIT configuration
    results/v2/baseline/<tag>/raw.csv              4 configurations
    results/v2/concurrency/<tag>/batches.csv       3 configurations (incl. PG_LOCKING=none)
    results/v2/audit_scaling/<tag>/raw.csv
    results/v2/dvp/<tag>/raw.csv

Each folder has metadata.json with the exact backend modes.
Summaries: python experiments/v2/analyze.py <folder> --by system mode operation
