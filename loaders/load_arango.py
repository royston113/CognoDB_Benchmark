"""
Loads the wiki-Vote dataset into ArangoDB Oasis.

Load method: python-arango's bulk `insert_many` (ArangoDB's driver-level
batch import) — documented separately from the UNWIND-batching method used
for the four Cypher platforms, since ArangoDB's idiomatic bulk-load path is
different. This is exactly the kind of load-method difference the README's
methodology section should spell out.

Usage: python loaders/load_arango.py
"""
import sys
import os
import time
import json
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bench.config import PLATFORMS, DATASET_PATH, RESULTS_DIR
from workloads.aql_queries import GRAPH_NAME, VERTEX_COLLECTION, EDGE_COLLECTION
from arango import ArangoClient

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


def load():
    platform = PLATFORMS["arangodb"]
    print(f"=== Loading {platform['display_name']} ===")

    client = ArangoClient(hosts=platform["url"])
    sys_db = client.db("_system", username=platform["user"], password=platform["password"])
    db_name = platform["db_name"]
    if not sys_db.has_database(db_name):
        sys_db.create_database(db_name)
    db = client.db(db_name, username=platform["user"], password=platform["password"])

    print("Clearing/creating collections ...")
    if db.has_graph(GRAPH_NAME):
        db.delete_graph(GRAPH_NAME, drop_collections=True)

    graph = db.create_graph(GRAPH_NAME)
    vertex_col = graph.create_vertex_collection(VERTEX_COLLECTION)
    edge_col = graph.create_edge_definition(
        edge_collection=EDGE_COLLECTION,
        from_vertex_collections=[VERTEX_COLLECTION],
        to_vertex_collections=[VERTEX_COLLECTION],
    )

    print("Creating persistent indexes ...")
    vertex_col.add_index({"type": "persistent", "fields": ["id"], "unique": True})
    vertex_col.add_index({"type": "persistent", "fields": ["in_degree"]})

    edges, in_degree = read_edges(DATASET_PATH)
    node_ids = sorted(set([a for a, _ in edges] + [b for _, b in edges]))

    t0 = time.perf_counter()

    print(f"Loading {len(node_ids)} nodes in batches of {BATCH_SIZE} ...")
    for batch in batched(node_ids, BATCH_SIZE):
        docs = [{"_key": str(nid), "id": nid, "in_degree": in_degree.get(nid, 0)} for nid in batch]
        vertex_col.insert_many(docs, overwrite=True)
    t_nodes_done = time.perf_counter()

    print(f"Loading {len(edges)} edges in batches of {BATCH_SIZE} ...")
    for batch in batched(edges, BATCH_SIZE):
        docs = [
            {"_from": f"{VERTEX_COLLECTION}/{a}", "_to": f"{VERTEX_COLLECTION}/{b}"}
            for a, b in batch
        ]
        edge_col.insert_many(docs, overwrite=True)
    t_edges_done = time.perf_counter()

    node_load_s = t_nodes_done - t0
    edge_load_s = t_edges_done - t_nodes_done
    total_s = t_edges_done - t0

    stats = {
        "platform": "arangodb",
        "node_count": len(node_ids),
        "edge_count": len(edges),
        "node_load_seconds": node_load_s,
        "edge_load_seconds": edge_load_s,
        "total_load_seconds": total_s,
        "nodes_per_second": len(node_ids) / node_load_s if node_load_s > 0 else None,
        "relationships_per_second": len(edges) / edge_load_s if edge_load_s > 0 else None,
    }

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, "load_arangodb.json")
    with open(out_path, "w") as f:
        json.dump(stats, f, indent=2)

    print(json.dumps(stats, indent=2))
    print(f"Saved to {out_path}")


if __name__ == "__main__":
    load()
