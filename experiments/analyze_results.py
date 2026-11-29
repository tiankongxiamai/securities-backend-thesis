import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from experiments.config import RESULT_FILENAME

RESULTS_PATH = PROJECT_ROOT / "results" / RESULT_FILENAME
SUMMARY_PATH = PROJECT_ROOT / "results" / "repeated_summary.csv"

def percentile(values, p):
    values = sorted(values)
    index = (len(values) - 1) * p
    lo = int(index)
    hi = min(lo + 1, len(values) - 1)
    weight = index - lo
    return values[lo] * (1 - weight) + values[hi] * weight

def main():
    groups = defaultdict(list)
    counts = defaultdict(lambda: [0, 0])

    with open(RESULTS_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["system"], row["operation"])
            ok = row["success"].lower() == "true"
            counts[key][1] += 1
            if ok:
                counts[key][0] += 1
                groups[key].append(float(row["latency_ms"]))

    output = []
    for key in sorted(counts):
        system, operation = key
        successful, total = counts[key]
        values = groups[key]
        output.append({
            "system": system, "operation": operation, "n": total,
            "success_rate": successful / total if total else 0,
            "mean_ms": statistics.mean(values) if values else "",
            "median_ms": statistics.median(values) if values else "",
            "stdev_ms": statistics.stdev(values) if len(values) > 1 else 0,
            "p95_ms": percentile(values, .95) if values else ""
        })

    with open(SUMMARY_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["system","operation","n","success_rate",
                           "mean_ms","median_ms","stdev_ms","p95_ms"]
        )
        writer.writeheader()
        writer.writerows(output)

    for r in output:
        print(f'{r["system"]:12} {r["operation"]:20} '
              f'n={r["n"]} success={r["success_rate"]:.2%} '
              f'mean={r["mean_ms"]:.4f} ms median={r["median_ms"]:.4f} ms '
              f'p95={r["p95_ms"]:.4f} ms')
    print(f"\nSaved summary -> {SUMMARY_PATH}")

if __name__ == "__main__":
    main()
