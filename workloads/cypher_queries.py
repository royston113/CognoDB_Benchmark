"""
Schema and query definitions for every Cypher-speaking platform:
CognoDB, Neo4j AuraDB, Memgraph Cloud, FalkorDB.

Data model
----------
(:User {id: INT, in_degree: INT, last_seen: STRING})
(:User)-[:VOTES_FOR]->(:User)

`in_degree` is precomputed at load time from the raw edge list and stored
as a node property, purely so we have something realistic to filter/index/
aggregate on (the raw SNAP dataset itself only carries an edge list).

Index syntax differs across these four platforms even though the query
language is otherwise ~compatible openCypher — this file documents each
platform's index statement explicitly, and the README calls this out as a
methodology caveat.
"""

# --- Index creation per platform (syntax differs; document, don't hide it) ---
INDEX_STATEMENTS = {
    "cognodb": [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (n:User) REQUIRE n.id IS UNIQUE",
        "CREATE INDEX IF NOT EXISTS FOR (n:User) ON (n.in_degree)",
    ],
    "neo4j": [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (n:User) REQUIRE n.id IS UNIQUE",
        "CREATE INDEX IF NOT EXISTS FOR (n:User) ON (n.in_degree)",
    ],
    "memgraph": [
        "CREATE INDEX ON :User(id)",
        "CREATE INDEX ON :User(in_degree)",
    ],
    "falkordb": [
        "CREATE INDEX FOR (n:User) ON (n.id)",
        "CREATE INDEX FOR (n:User) ON (n.in_degree)",
    ],
}

# --- Loading ---
CREATE_NODES_BATCH = """
UNWIND $rows AS row
MERGE (n:User {id: row.id})
SET n.in_degree = row.in_degree
"""

CREATE_EDGES_BATCH = """
UNWIND $rows AS row
MATCH (a:User {id: row.from}), (b:User {id: row.to})
MERGE (a)-[:VOTES_FOR]->(b)
"""

CLEAR_ALL = "MATCH (n) DETACH DELETE n"


# --- Workload queries ---
def traversal_query(hops: int):
    """1/2/3-hop traversal from a start node. Fixed hop depth via *hops..hops."""
    return f"""
        MATCH (start:User {{id: $start_id}})-[:VOTES_FOR*{hops}..{hops}]->(reached:User)
        RETURN count(DISTINCT reached) AS reached_count
    """


POINT_LOOKUP = "MATCH (n:User {id: $id}) RETURN n.id AS id, n.in_degree AS in_degree"

FILTERED_LOOKUP = """
    MATCH (n:User)
    WHERE n.in_degree > $threshold
    RETURN n.id AS id
    LIMIT 50
"""

AGGREGATION = """
    MATCH (:User)-[r:VOTES_FOR]->(target:User)
    RETURN target.id AS target_id, count(r) AS votes
    ORDER BY votes DESC
    LIMIT 20
"""

# Mixed workload: read = point lookup, write = bounded property update
# (never inserts new nodes/edges, so repeated runs don't grow storage
#  past the free-tier disk limits).
MIXED_READ = POINT_LOOKUP
MIXED_WRITE = """
    MATCH (n:User {id: $id})
    SET n.last_seen = $ts
"""
