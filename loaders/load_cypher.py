"""
Loads the wiki-Vote dataset into any Cypher-speaking platform (CognoDB,
Neo4j AuraDB, Memgraph, FalkorDB) using driver-side batching with UNWIND —
documented in the README as our load method for these four platforms.

Usage:
    python loaders/load_cypher.py cognodb
    python loaders/load_cypher.py neo4j
    python loaders/load_cypher.py memgraph
    python loaders/load_cypher.py falkordb
"""
import sys
import os
import time
import json
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bench.config import PLATFORMS, DATASET_PATH, RESULTS_DIR
from bench.connections import connect
from workloads.cypher_queries import (
    INDEX_STATEMENTS, CREATE_NODES_BATCH, CREATE_EDGES_BATCH, CLEAR_ALL,
)

BATCH_SIZE = 1000


def read_edges(dataset_path):
    edges = []
    in_degree = defaultdict(int)
    with open(dataset_path) as f:
        for line in f:
            if line.startswith("#"):
                continue
            a, b = line.strip().split("\t")
            a, b = int(a), int(b)
            edges.append((a, b))
            in_degree[b] += 1
    return edges, in_degree


def batched(iterable, n):
    batch = []
    for item in iterable:
        batch.append(item)
        if len(batch) == n:
            yield batch
            batch = []
    if batch:
        yield batch


def load(platform_key):
    platform = PLATFORMS[platform_key]
    print(f"=== Loading {platform['display_name']} ===")
    conn = connect(platform)

    print("Clearing any existing data ...")
    try:
        conn.run_write(CLEAR_ALL)
    except Exception as e:
        print(f"  (clear step warning, continuing: {e})")

    print("Creating indexes/constraints ...")
    for stmt in INDEX_STATEMENTS[platform_key]:
        try:
            conn.run_write(stmt)
        except Exception as e:
            print(f"  index statement failed (may already exist): {e}")

    edges, in_degree = read_edges(DATASET_PATH)
    node_ids = sorted(set([a for a, _ in edges] + [b for _, b in edges]))

    t0 = time.perf_counter()

    print(f"Loading {len(node_ids)} nodes in batches of {BATCH_SIZE} ...")
    for batch in batched(node_ids, BATCH_SIZE):
        rows = [{"id": nid, "in_degree": in_degree.get(nid, 0)} for nid in batch]
        conn.run_write(CREATE_NODES_BATCH, {"rows": rows})
    t_nodes_done = time.perf_counter()

    print(f"Loading {len(edges)} relationships in batches of {BATCH_SIZE} ...")
    for batch in batched(edges, BATCH_SIZE):
        rows = [{"from": a, "to": b} for a, b in batch]
        conn.run_write(CREATE_EDGES_BATCH, {"rows": rows})
    t_edges_done = time.perf_counter()

    node_load_s = t_nodes_done - t0
    edge_load_s = t_edges_done - t_nodes_done
    total_s = t_edges_done - t0

    stats = {
        "platform": platform_key,
        "node_count": len(node_ids),
        "edge_count": len(edges),
        "node_load_seconds": node_load_s,
        "edge_load_seconds": edge_load_s,
        "total_load_seconds": total_s,
        "nodes_per_second": len(node_ids) / node_load_s if node_load_s > 0 else None,
        "relationships_per_second": len(edges) / edge_load_s if edge_load_s > 0 else None,
    }

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, f"load_{platform_key}.json")
    with open(out_path, "w") as f:
        json.dump(stats, f, indent=2)

    print(json.dumps(stats, indent=2))
    print(f"Saved to {out_path}")
    conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("cognodb", "neo4j", "memgraph", "falkordb"):
        print("Usage: python loaders/load_cypher.py [cognodb|neo4j|memgraph|falkordb]")
        sys.exit(1)
    load(sys.argv[1])
