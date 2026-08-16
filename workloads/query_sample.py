"""
Generates the exact same random samples (start nodes for traversals, IDs for
point lookups, thresholds for filtered lookups) for every platform, using a
fixed seed. This is what makes the comparison fair: every database answers
the identical logical questions, not just "a" random question each.

Call `build_samples()` once per benchmark run and reuse the returned object
across all five platforms.
"""
import random
from dataclasses import dataclass


@dataclass
class QuerySamples:
    node_ids: list          # all node ids loaded, for reference
    traversal_start_ids: list   # start nodes for 1/2/3-hop traversal queries
    point_lookup_ids: list      # ids for point-lookup queries
    filtered_threshold: int     # in-degree threshold for the indexed/filtered lookup
    write_target_ids: list      # ids to target with mixed-workload writes


def load_node_ids(dataset_path):
    ids = set()
    with open(dataset_path) as f:
        for line in f:
            if line.startswith("#"):
                continue
            a, b = line.strip().split("\t")
            ids.add(int(a))
            ids.add(int(b))
    return sorted(ids)


def build_samples(dataset_path, seed=42, n_traversal=100, n_lookup=100, n_write=1000):
    rng = random.Random(seed)
    node_ids = load_node_ids(dataset_path)

    return QuerySamples(
        node_ids=node_ids,
        traversal_start_ids=rng.sample(node_ids, min(n_traversal, len(node_ids))),
        point_lookup_ids=rng.sample(node_ids, min(n_lookup, len(node_ids))),
        filtered_threshold=5,  # nodes with in-degree > 5; tune after inspecting degree distribution
        write_target_ids=rng.sample(node_ids, min(n_write, len(node_ids))),
    )
