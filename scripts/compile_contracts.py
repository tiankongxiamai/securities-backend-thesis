import json
from pathlib import Path
from solcx import compile_standard, install_solc, get_installed_solc_versions

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_DIR = ROOT / "contracts"
BUILD_DIR = ROOT / "build"
SOLC_VERSION = "0.8.20"

# Only download solc if it is not installed yet (works offline after the first run).
if SOLC_VERSION not in [str(v) for v in get_installed_solc_versions()]:
    install_solc(SOLC_VERSION)

sources = {}
for path in CONTRACT_DIR.glob("*.sol"):
    sources[path.name] = {"content": path.read_text()}

compiled = compile_standard(
    {
        "language": "Solidity",
        "sources": sources,
        "settings": {
            "outputSelection": {
                "*": {
                    "*": ["abi", "evm.bytecode.object"]
                }
            }
        },
    },
    solc_version=SOLC_VERSION,
)

BUILD_DIR.mkdir(exist_ok=True)

for source_name, contracts in compiled["contracts"].items():
    for contract_name, data in contracts.items():
        artifact = {
            "abi": data["abi"],
            "bytecode": data["evm"]["bytecode"]["object"],
        }
        output = BUILD_DIR / f"{contract_name}.json"
        output.write_text(json.dumps(artifact, indent=2))
        print(f"Compiled {contract_name} -> {output.relative_to(ROOT)}")
