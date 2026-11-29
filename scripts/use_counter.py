from common import connect, load_artifact, load_deployment

w3 = connect()
artifact = load_artifact("Counter")
address = load_deployment("Counter")

counter = w3.eth.contract(address=address, abi=artifact["abi"])
sender = w3.eth.accounts[0]

before = counter.functions.count().call()
print("Before increment:", before)

tx_hash = counter.functions.increment().transact({"from": sender})
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

after = counter.functions.count().call()
print("Transaction hash:", tx_hash.hex())
print("Transaction status:", receipt.status)
print("After increment:", after)
