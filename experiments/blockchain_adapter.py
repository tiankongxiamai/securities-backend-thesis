import json
from pathlib import Path
from web3 import Web3


PROJECT_ROOT = Path(__file__).resolve().parent.parent
BUILD_PATH = PROJECT_ROOT / "build" / "SecurityRegistry.json"
DEPLOYMENT_PATH = PROJECT_ROOT / "deployments" / "SecurityRegistry.json"
RPC_URL = "http://127.0.0.1:8545"


class BlockchainAdapter:
    """Adapter exposing the existing SecurityRegistry deployment through the same interface."""

    name = "blockchain"

    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(RPC_URL))
        if not self.w3.is_connected():
            raise RuntimeError(
                "Cannot connect to Anvil at 127.0.0.1:8545. Start `anvil` in another terminal first."
            )

        with open(BUILD_PATH, "r") as f:
            artifact = json.load(f)

        with open(DEPLOYMENT_PATH, "r") as f:
            deployment = json.load(f)

        # Support the common artifact shapes produced by Solidity compilers.
        abi = artifact.get("abi")
        if abi is None and "contracts" in artifact:
            raise RuntimeError("Could not find ABI in build/SecurityRegistry.json.")

        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(deployment["address"]),
            abi=abi,
        )
        self.sender = self.w3.eth.accounts[0]

    def issue(self, security_id, nominal_value, owner):
        tx_hash = self.contract.functions.issueSecurity(
            security_id, nominal_value, owner
        ).transact({"from": self.sender})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return receipt.status == 1

    def get(self, security_id):
        return self.contract.functions.getSecurity(security_id).call()

    def transfer(self, security_id, new_owner):
        tx_hash = self.contract.functions.transferSecurity(
            security_id, new_owner
        ).transact({"from": self.sender})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return receipt.status == 1
