import json
from pathlib import Path
from web3 import Web3

ROOT = Path(__file__).resolve().parents[1]
RPC_URL = "http://127.0.0.1:8545"


def connect():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    if not w3.is_connected():
        raise RuntimeError(
            f"Cannot connect to {RPC_URL}. Start Anvil in another terminal first."
        )
    return w3


def load_artifact(contract_name: str):
    path = ROOT / "build" / f"{contract_name}.json"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run: python scripts/compile_contracts.py"
        )
    return json.loads(path.read_text())


#common tools
def save_deployment(contract_name: str, address: str, block_number: int = 0):
    folder = ROOT / "deployments"
    folder.mkdir(exist_ok=True)
    path = folder / f"{contract_name}.json"
    # block_number lets the auditor know where to start scanning events.
    path.write_text(json.dumps({"address": address, "block_number": block_number}, indent=2))
    return path


def load_deployment(contract_name: str):
    path = ROOT / "deployments" / f"{contract_name}.json"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Deploy {contract_name} first."
        )
    return json.loads(path.read_text())["address"]
