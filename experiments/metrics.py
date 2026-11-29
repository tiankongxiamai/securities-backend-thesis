import time


def measure(operation, *args, **kwargs):
    """Run one operation and return (result, latency_ms, success, error)."""
    start = time.perf_counter()
    try:
        result = operation(*args, **kwargs)
        latency_ms = (time.perf_counter() - start) * 1000
        return result, latency_ms, True, ""
    except Exception as exc:
        latency_ms = (time.perf_counter() - start) * 1000
        return None, latency_ms, False, f"{type(exc).__name__}: {exc}"
