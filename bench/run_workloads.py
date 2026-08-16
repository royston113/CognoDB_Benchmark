"""
Runs the full required workload suite (section 5.2 of the assignment)
against ONE platform and writes results/workloads_<platform>.json.

Metrics covered:
  - Traversals: 1-hop, 2-hop, 3-hop  (p50/p95)
  - Point lookup + indexed/filtered lookup  (p50/p95)
  - Aggregation (group-by over relationship type)  (p50/p95)
  - Mixed read/write throughput at each configured concurrency level

Usage:
    python bench/run_workloads.py cognodb
    python bench/run_workloads.py neo4j
    python bench/run_workloads.py memgraph
    python bench/run_workloads.py falkordb
    python bench/run_workloads.py arangodb
"""
import sys
import os
import json
import itertools

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bench.config import PLATFORMS, DATASET_PATH, RESULTS_DIR, BenchParams
from bench.connections import connect
from bench.harness import run_timed, percentiles, concurrent_throughput
from workloads.query_sample import build_samples
from workloads import cypher_queries as cq
from workloads import aql_queries as aq

CYPHER_PLATFORMS = {"cognodb", "neo4j", "memgraph", "falkordb"}


def get_queries(platform_key):
    """Returns a dict of query strings for this platform's query language."""
    if platform_key in CYPHER_PLATFORMS:
        return {
            "traversal_1hop": cq.traversal_query(1),
            "traversal_2hop": cq.traversal_query(2),
            "traversal_3hop": cq.traversal_query(3),
            "point_lookup": cq.POINT_LOOKUP,
            "filtered_lookup": cq.FILTERED_LOOKUP,
            "aggregation": cq.AGGREGATION,
            "mixed_read": cq.MIXED_READ,
            "mixed_write": cq.MIXED_WRITE,
        }
    else:  # arangodb
        return {
            "traversal_1hop": aq.traversal_query(1),
            "traversal_2hop": aq.traversal_query(2),
            "traversal_3hop": aq.traversal_query(3),
            "point_lookup": aq.POINT_LOOKUP,
            "filtered_lookup": aq.FILTERED_LOOKUP,
            "aggregation": aq.AGGREGATION,
            "mixed_read": aq.MIXED_READ,
            "mixed_write": aq.MIXED_WRITE,
        }


def start_id_param(platform_key, node_id):
    """Arango's graph traversal needs a full document handle, Cypher just needs the raw id."""
    if platform_key == "arangodb":
        return {"start_id": f"users/{node_id}"}
    return {"start_id": node_id}


def run(platform_key):
    platform = PLATFORMS[platform_key]
    params_cfg = BenchParams()
    print(f"=== Benchmarking {platform['display_name']} ===")
    print(f"iterations={params_cfg.iterations} warmup={params_cfg.warmup_iterations} "
          f"concurrency_levels={params_cfg.concurrency_levels}")

    import time
    print("Pausing 10s before workloads to let the instance settle after loading ...")
    time.sleep(10)

    conn = connect(platform)
    queries = get_queries(platform_key)
    samples = build_samples(
        DATASET_PATH,
        seed=params_cfg.random_seed,
        n_traversal=params_cfg.iterations + params_cfg.warmup_iterations,
        n_lookup=params_cfg.iterations + params_cfg.warmup_iterations,
        n_write=2000,
    )

    results = {"platform": platform_key, "display_name": platform["display_name"]}

    # --- Traversals ---
    for hops, key in [(1, "traversal_1hop"), (2, "traversal_2hop"), (3, "traversal_3hop")]:
        param_list = [start_id_param(platform_key, nid) for nid in samples.traversal_start_ids]
        fn = lambda p, q=queries[key]: conn.run_read(q, p)
        latencies = run_timed(fn, param_list, params_cfg.warmup_iterations)
        results[key] = percentiles(latencies)
        print(f"  {key}: p50={results[key]['p50']:.2f}ms p95={results[key]['p95']:.2f}ms (n={results[key]['n']})")

    # --- Point lookup ---
    id_key = "id" if platform_key != "arangodb" else "id"
    param_list = [{id_key: nid} for nid in samples.point_lookup_ids]
    fn = lambda p: conn.run_read(queries["point_lookup"], p)
    latencies = run_timed(fn, param_list, params_cfg.warmup_iterations)
    results["point_lookup"] = percentiles(latencies)
    print(f"  point_lookup: p50={results['point_lookup']['p50']:.2f}ms p95={results['point_lookup']['p95']:.2f}ms")

    # --- Filtered / indexed lookup ---
    param_list = [{"threshold": samples.filtered_threshold} for _ in range(params_cfg.iterations + params_cfg.warmup_iterations)]
    fn = lambda p: conn.run_read(queries["filtered_lookup"], p)
    latencies = run_timed(fn, param_list, params_cfg.warmup_iterations)
    results["filtered_lookup"] = percentiles(latencies)
    results["filtered_lookup_indexed_property"] = "in_degree"
    print(f"  filtered_lookup: p50={results['filtered_lookup']['p50']:.2f}ms p95={results['filtered_lookup']['p95']:.2f}ms")

    # --- Aggregation ---
    param_list = [{} for _ in range(params_cfg.iterations + params_cfg.warmup_iterations)]
    fn = lambda p: conn.run_read(queries["aggregation"], p)
    latencies = run_timed(fn, param_list, params_cfg.warmup_iterations)
    results["aggregation"] = percentiles(latencies)
    print(f"  aggregation: p50={results['aggregation']['p50']:.2f}ms p95={results['aggregation']['p95']:.2f}ms")

    # --- Mixed read/write throughput, swept across concurrency levels ---
    results["mixed_workload"] = {}
    write_ids_cycle_source = itertools.cycle(samples.write_target_ids)
    read_ids_cycle_source = itertools.cycle(samples.point_lookup_ids)
    import time as _time

    def mixed_op(is_write):
        if is_write:
            nid = next(write_ids_cycle_source)
            key_field = "id"
            return conn.run_write(queries["mixed_write"], {key_field: nid, "ts": str(_time.time())})
        else:
            nid = next(read_ids_cycle_source)
            key_field = "id"
            return conn.run_read(queries["mixed_read"], {key_field: nid})

    def mixed_param_stream():
        rng_ratio = params_cfg.mixed_read_write_ratio
        import random as _random
        r = _random.Random(params_cfg.random_seed)
        while True:
            yield (r.random() >= rng_ratio)  # True == write

    for concurrency in params_cfg.concurrency_levels:
        print(f"  mixed workload @ concurrency={concurrency} for {params_cfg.mixed_duration_seconds}s ...")
        is_write_iter = mixed_param_stream()
        stat = concurrent_throughput(
            mixed_op, is_write_iter, concurrency, params_cfg.mixed_duration_seconds
        )
        stat["read_write_ratio"] = params_cfg.mixed_read_write_ratio
        results["mixed_workload"][str(concurrency)] = stat
        print(f"    qps={stat['qps']:.1f} p50={stat['p50']:.2f}ms p95={stat['p95']:.2f}ms")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, f"workloads_{platform_key}.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved to {out_path}")

    conn.close()


if __name__ == "__main__":
    valid = list(PLATFORMS.keys())
    if len(sys.argv) != 2 or sys.argv[1] not in valid:
        print(f"Usage: python bench/run_workloads.py [{'|'.join(valid)}]")
        sys.exit(1)
    run(sys.argv[1])