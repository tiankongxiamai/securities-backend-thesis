from common import connect, load_artifact, save_deployment

w3 = connect()
artifact = load_artifact("SecurityRegistry")

deployer = w3.eth.accounts[0]
Registry = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bytecode"])

tx_hash = Registry.constructor().transact({"from": deployer})
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

path = save_deployment("SecurityRegistry", receipt.contractAddress, receipt.blockNumber)

print("Deployer:", deployer)
print("SecurityRegistry deployed at:", receipt.contractAddress)
print("Deployment saved to:", path)
