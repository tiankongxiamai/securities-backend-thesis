def basic_transfer_workload(system, security_id, nominal_value, alice, bob, measure):
    records = []
    operations = [
        ("issue", system.issue, (security_id, nominal_value, alice)),
        ("read_after_issue", system.get, (security_id,)),
        ("transfer", system.transfer, (security_id, bob)),
        ("read_after_transfer", system.get, (security_id,)),
    ]
    for name, operation, args in operations:
        result, latency_ms, success, error = measure(operation, *args)
        records.append({
            "operation": name, "latency_ms": latency_ms,
            "success": success, "error": error
        })
        if not success:
            break
    return records
