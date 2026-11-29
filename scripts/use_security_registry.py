from common import connect, load_artifact, load_deployment

w3 = connect()
artifact = load_artifact("SecurityRegistry")
address = load_deployment("SecurityRegistry")

registry = w3.eth.contract(address=address, abi=artifact["abi"])

alice = w3.eth.accounts[0]
bob = w3.eth.accounts[1]
isin = "TEST001"
nominal_value = 1000

print("Alice:", alice)
print("Bob:", bob)

print("\n1) Issue synthetic security")
tx_hash = registry.functions.issueSecurity(
    isin, nominal_value, alice
).transact({"from": alice})
w3.eth.wait_for_transaction_receipt(tx_hash)

security = registry.functions.getSecurity(isin).call()
print("Stored state:", security)

print("\n2) Transfer Alice -> Bob")
tx_hash = registry.functions.transferSecurity(
    isin, bob
).transact({"from": alice})
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

security = registry.functions.getSecurity(isin).call()
print("Transaction status:", receipt.status)
print("New stored state:", security)
