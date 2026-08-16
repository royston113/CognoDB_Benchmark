"""
AQL schema and query definitions for ArangoDB Oasis — the one non-Cypher
platform in the comparison. Every query here is the AQL equivalent of the
matching query in cypher_queries.py: same logical question, different
query language (this is exactly the kind of query-language difference the
assignment asks us to document rather than paper over).

Data model
----------
Document collection `users`:  { _key: "<id>", id: INT, in_degree: INT, last_seen: STRING }
Edge collection      `votes_for`: { _from: "users/<id>", _to: "users/<id>" }
Named graph          `wiki_vote_graph` over that vertex/edge pair.
"""

GRAPH_NAME = "wiki_vote_graph"
VERTEX_COLLECTION = "users"
EDGE_COLLECTION = "votes_for"


def traversal_query(hops: int):
    return f"""
        FOR v IN {hops}..{hops} OUTBOUND @start_id GRAPH "{GRAPH_NAME}"
            COLLECT WITH COUNT INTO reached_count
            RETURN reached_count
    """


POINT_LOOKUP = f"""
    FOR u IN {VERTEX_COLLECTION}
        FILTER u.id == @id
        RETURN {{ id: u.id, in_degree: u.in_degree }}
"""

FILTERED_LOOKUP = f"""
    FOR u IN {VERTEX_COLLECTION}
        FILTER u.in_degree > @threshold
        LIMIT 50
        RETURN {{ id: u.id }}
"""

AGGREGATION = f"""
    FOR e IN {EDGE_COLLECTION}
        COLLECT target = e._to WITH COUNT INTO votes
        SORT votes DESC
        LIMIT 20
        RETURN {{ target_id: target, votes: votes }}
"""

MIXED_READ = POINT_LOOKUP
MIXED_WRITE = f"""
    FOR u IN {VERTEX_COLLECTION}
        FILTER u.id == @id
        UPDATE u WITH {{ last_seen: @ts }} IN {VERTEX_COLLECTION}
"""

# Index creation is done via python-arango's collection API, not AQL strings
# — see loaders/load_arango.py.
