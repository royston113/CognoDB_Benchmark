## Results matrix

### Data loading

| Platform | Nodes/sec | Relationships/sec | Total load time (s) |
|---|---|---|---|
| CognoDB Cloud | 2,159.52 | 3,105.93 | 36.68 |
| Neo4j AuraDB Free | 6,530.60 | 7,261.73 | 15.37 |
| Memgraph Cloud | not run | not run | not run |
| FalkorDB Cloud | not run | not run | not run |
| ArangoDB Oasis | not run | not run | not run |

### Traversals

**1-hop traversal**

| Platform | p50 (ms) | p95 (ms) | n |
|---|---|---|---|
| CognoDB Cloud | not run | not run | - |
| Neo4j AuraDB Free | 69.74 | 76.16 | 100 |
| Memgraph Cloud | not run | not run | - |
| FalkorDB Cloud | not run | not run | - |
| ArangoDB Oasis | not run | not run | - |

**2-hop traversal**

| Platform | p50 (ms) | p95 (ms) | n |
|---|---|---|---|
| CognoDB Cloud | not run | not run | - |
| Neo4j AuraDB Free | 69.66 | 76.08 | 100 |
| Memgraph Cloud | not run | not run | - |
| FalkorDB Cloud | not run | not run | - |
| ArangoDB Oasis | not run | not run | - |

**3-hop traversal**

| Platform | p50 (ms) | p95 (ms) | n |
|---|---|---|---|
| CognoDB Cloud | not run | not run | - |
| Neo4j AuraDB Free | 72.46 | 87.68 | 100 |
| Memgraph Cloud | not run | not run | - |
| FalkorDB Cloud | not run | not run | - |
| ArangoDB Oasis | not run | not run | - |

### Lookups

**Point lookup**

| Platform | p50 (ms) | p95 (ms) | n |
|---|---|---|---|
| CognoDB Cloud | not run | not run | - |
| Neo4j AuraDB Free | 71.49 | 97.73 | 100 |
| Memgraph Cloud | not run | not run | - |
| FalkorDB Cloud | not run | not run | - |
| ArangoDB Oasis | not run | not run | - |

**Indexed/filtered lookup (in_degree)**

| Platform | p50 (ms) | p95 (ms) | n |
|---|---|---|---|
| CognoDB Cloud | not run | not run | - |
| Neo4j AuraDB Free | 73.48 | 90.57 | 100 |
| Memgraph Cloud | not run | not run | - |
| FalkorDB Cloud | not run | not run | - |
| ArangoDB Oasis | not run | not run | - |

### Aggregation

**Group-by aggregation over VOTES_FOR**

| Platform | p50 (ms) | p95 (ms) | n |
|---|---|---|---|
| CognoDB Cloud | not run | not run | - |
| Neo4j AuraDB Free | 120.11 | 146.33 | 100 |
| Memgraph Cloud | not run | not run | - |
| FalkorDB Cloud | not run | not run | - |
| ArangoDB Oasis | not run | not run | - |

### Mixed workload

**Mixed read/write throughput**

| Platform | Concurrency | QPS | p50 (ms) | p95 (ms) |
|---|---|---|---|---|
| CognoDB Cloud | - | not run | - | - |
| Neo4j AuraDB Free | 1 | 12.07 | 70.38 | 101.96 |
| Neo4j AuraDB Free | 10 | 120.50 | 73.98 | 99.23 |
| Neo4j AuraDB Free | 40 | 456.93 | 78.38 | 118.15 |
| Memgraph Cloud | - | not run | - | - |
| FalkorDB Cloud | - | not run | - | - |
| ArangoDB Oasis | - | not run | - | - |
