from common import connect, load_artifact, save_deployment

w3 = connect()
deployer = w3.eth.accounts[0]


def deploy(name):
    artifact = load_artifact(name)
    factory = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bytecode"])
    receipt = w3.eth.wait_for_transaction_receipt(factory.constructor().transact({"from": deployer}))
    path = save_deployment(name, receipt.contractAddress, receipt.blockNumber)
    print(f"{name} deployed at: {receipt.contractAddress} (saved to {path})")
    return w3.eth.contract(address=receipt.contractAddress, abi=artifact["abi"])


registry = deploy("SecurityRegistry")
# step 5 (D): the cash token, and the links between the two contracts
cash = deploy("CashToken")
w3.eth.wait_for_transaction_receipt(registry.functions.setCashToken(cash.address).transact({"from": deployer}))
w3.eth.wait_for_transaction_receipt(cash.functions.setSettlementAgent(registry.address).transact({"from": deployer}))
print("Deployer / issuer:", deployer)
print("Registry and CashToken linked for DvP")
