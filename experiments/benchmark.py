import csv
import sys
import uuid
from pathlib import Path

# Allow this file to be executed directly:
# python experiments/benchmark.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from experiments.centralized_adapter import CentralizedAdapter
from experiments.blockchain_adapter import BlockchainAdapter
from experiments.metrics import measure


RESULTS_DIR = PROJECT_ROOT / "results"
RESULTS_PATH = RESULTS_DIR / "baseline_results.csv"


def record(rows, system, operation, latency_ms, success, error=""):
    rows.append({
        "system": system,
        "operation": operation,
        "latency_ms": round(latency_ms, 4),
        "success": success,
        "error": error,
    })


def run_system(system, security_id, nominal_value, alice, bob):
    rows = []

    _, latency, success, error = measure(
        system.issue, security_id, nominal_value, alice
    )
    record(rows, system.name, "issue", latency, success, error)
    if not success:
        return rows

    state, latency, success, error = measure(system.get, security_id)
    record(rows, system.name, "read_after_issue", latency, success, error)
    if success:
        print(f"[{system.name}] after issue: {state}")

    _, latency, success, error = measure(system.transfer, security_id, bob)
    record(rows, system.name, "transfer", latency, success, error)
    if not success:
        return rows

    state, latency, success, error = measure(system.get, security_id)
    record(rows, system.name, "read_after_transfer", latency, success, error)
    if success:
        print(f"[{system.name}] after transfer: {state}")

    return rows


def main():
    RESULTS_DIR.mkdir(exist_ok=True)

    # Unique ID avoids the duplicate PRIMARY KEY problem on repeated benchmark runs.
    run_id = uuid.uuid4().hex[:8]
    security_id = f"EXP_{run_id}"
    nominal_value = 1000

    w3 = None
    # Use Anvil accounts for the blockchain path. Centralized can store the same
    # address strings, keeping the workload semantically aligned.
    blockchain = BlockchainAdapter()
    alice = blockchain.w3.eth.accounts[0]
    bob = blockchain.w3.eth.accounts[1]

    centralized = CentralizedAdapter()

    print(f"Experiment security_id: {security_id}")
    print("\n1) Centralized baseline")
    rows = run_system(centralized, security_id, nominal_value, alice, bob)

    print("\n2) Blockchain baseline")
    rows += run_system(blockchain, security_id, nominal_value, alice, bob)

    with open(RESULTS_PATH, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["system", "operation", "latency_ms", "success", "error"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved results -> {RESULTS_PATH}")


if __name__ == "__main__":
    main()
