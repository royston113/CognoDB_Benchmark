"""
Reusable measurement primitives used by every workload runner:
  - time_query(): times a single query call in milliseconds
  - run_timed(): warm-up + N timed iterations -> raw latency list
  - percentiles(): p50/p95/p99 from a raw latency list
  - concurrent_throughput(): sustained QPS at a given client concurrency
"""
import time
import statistics
import concurrent.futures as cf


def time_query(fn, *args, **kwargs):
    """Times one call. Returns (latency_ms, result)."""
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return elapsed_ms, result


def percentiles(latencies_ms):
    if not latencies_ms:
        return {"p50": None, "p95": None, "p99": None, "mean": None, "n": 0}
    s = sorted(latencies_ms)
    return {
        "p50": _percentile(s, 50),
        "p95": _percentile(s, 95),
        "p99": _percentile(s, 99),
        "mean": statistics.mean(s),
        "n": len(s),
    }


def _percentile(sorted_vals, pct):
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (pct / 100)
    f, c = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def run_timed(query_fn, param_list, warmup_iterations):
    """
    query_fn: callable(params) -> result
    param_list: list of param dicts, one per iteration. Its length is both
                the warm-up budget consumer and the number of measured
                iterations (warmup_iterations are run first and discarded,
                the rest are timed).
    Returns: list of latencies in ms for the measured (non-warmup) calls.
    """
    warmup = param_list[:warmup_iterations]
    measured = param_list[warmup_iterations:]

    for params in warmup:
        query_fn(params)

    latencies = []
    for params in measured:
        ms, _ = time_query(query_fn, params)
        latencies.append(ms)
    return latencies


def concurrent_throughput(op_fn, ops_iter, concurrency, duration_seconds):
    """
    Runs op_fn(next(ops_iter)) repeatedly across `concurrency` worker
    threads for `duration_seconds`. Returns dict with sustained QPS and
    latency percentiles observed during the run.

    ops_iter must be an (infinite or long-enough) iterator yielding the
    args for op_fn — build it as itertools.cycle(param_list) upstream.
    """
    stop_at = time.perf_counter() + duration_seconds
    latencies = []
    completed = 0
    lock_latencies = []

    def worker():
        local_latencies = []
        local_completed = 0
        while time.perf_counter() < stop_at:
            params = next(ops_iter)
            ms, _ = time_query(op_fn, params)
            local_latencies.append(ms)
            local_completed += 1
        return local_latencies, local_completed

    with cf.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(worker) for _ in range(concurrency)]
        for fut in cf.as_completed(futures):
            local_latencies, local_completed = fut.result()
            latencies.extend(local_latencies)
            completed += local_completed

    actual_duration = duration_seconds  # wall clock target; workers stop at stop_at
    qps = completed / actual_duration
    result = percentiles(latencies)
    result["qps"] = qps
    result["completed"] = completed
    result["concurrency"] = concurrency
    return result
