from common import connect, load_artifact, save_deployment

w3 = connect()
artifact = load_artifact("Counter")

deployer = w3.eth.accounts[0]
Counter = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bytecode"])

tx_hash = Counter.constructor().transact({"from": deployer})
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

path = save_deployment("Counter", receipt.contractAddress)

print("Connected:", w3.is_connected())
print("Deployer:", deployer)
print("Counter deployed at:", receipt.contractAddress)
print("Deployment saved to:", path)
