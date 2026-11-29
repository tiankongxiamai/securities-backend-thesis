import csv
import sys
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from experiments.blockchain_adapter import BlockchainAdapter
from experiments.centralized_adapter import CentralizedAdapter
from experiments.metrics import measure
from experiments.config import NUM_RUNS, NOMINAL_VALUE, RESULT_FILENAME
from experiments.workloads import basic_transfer_workload

RESULTS_DIR = PROJECT_ROOT / "results"
RESULTS_PATH = RESULTS_DIR / RESULT_FILENAME

def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    blockchain = BlockchainAdapter()
    centralized = CentralizedAdapter()
    alice = blockchain.w3.eth.accounts[0]
    bob = blockchain.w3.eth.accounts[1]
    rows = []

    for run_id in range(1, NUM_RUNS + 1):
        token = uuid.uuid4().hex[:8]
        systems = [
            (centralized, f"EXP_C_{run_id}_{token}"),
            (blockchain, f"EXP_B_{run_id}_{token}"),
        ]
        print(f"Run {run_id}/{NUM_RUNS}")
        for system, security_id in systems:
            records = basic_transfer_workload(
                system, security_id, NOMINAL_VALUE, alice, bob, measure
            )
            for record in records:
                rows.append({
                    "run_id": run_id,
                    "system": system.name,
                    "security_id": security_id,
                    **record
                })

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["run_id","system","security_id","operation",
                        "latency_ms","success","error"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nCompleted {NUM_RUNS} repeated runs.")
    print(f"Saved results -> {RESULTS_PATH}")
    print(f"Rows written: {len(rows)}")

if __name__ == "__main__":
    main()
