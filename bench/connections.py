"""
One connection interface, three wire protocols underneath.

CognoDB, Neo4j AuraDB and Memgraph Cloud all speak Bolt + Cypher, so they
share a single Neo4jConnection class. FalkorDB speaks Cypher over the Redis
protocol. ArangoDB speaks AQL over HTTP. Every connection exposes the same
two methods so the benchmark harness never has to know which platform it's
talking to:

    conn.run_write(query, params)  -> None (for loading)
    conn.run_read(query, params)   -> list[dict] (for workloads)
"""
import time
from neo4j import GraphDatabase
from falkordb import FalkorDB
from arango import ArangoClient


class Neo4jFamilyConnection:
    """Covers CognoDB, Neo4j AuraDB, and Memgraph — all Bolt + Cypher."""

    def __init__(self, uri, user, password):
        if not uri or not password:
            raise ValueError(
                "Missing URI/password. Check your .env — this platform's "
                "credentials are not set."
            )
        self._uri = uri
        self._auth = (user, password)
        self.driver = GraphDatabase.driver(uri, auth=self._auth)
        self.driver.verify_connectivity()

    def _reconnect(self, backoff_seconds):
        """Free-tier instances sometimes silently drop idle/long-lived
        connections, or briefly refuse new ones right after a burst of
        load. Waiting a moment before rebuilding the driver gives the
        server time to recover instead of hammering it immediately."""
        try:
            self.driver.close()
        except Exception:
            pass
        time.sleep(backoff_seconds)
        self.driver = GraphDatabase.driver(self._uri, auth=self._auth)

    def run_write(self, query, params=None, _retries=4):
        for attempt in range(_retries + 1):
            try:
                with self.driver.session() as session:
                    session.run(query, params or {}).consume()
                return
            except Exception as e:
                if attempt == _retries:
                    raise
                backoff = min(2 ** attempt, 15)  # 1s, 2s, 4s, 8s, capped at 15s
                print(f"  (write retry {attempt + 1}/{_retries} after: {e} — waiting {backoff}s)")
                self._reconnect(backoff)

    def run_read(self, query, params=None, _retries=4):
        for attempt in range(_retries + 1):
            try:
                with self.driver.session() as session:
                    return [record.data() for record in session.run(query, params or {})]
            except Exception as e:
                if attempt == _retries:
                    raise
                backoff = min(2 ** attempt, 15)
                print(f"  (read retry {attempt + 1}/{_retries} after: {e} — waiting {backoff}s)")
                self._reconnect(backoff)

    def close(self):
        self.driver.close()


class FalkorDBConnection:
    """FalkorDB — Cypher over the Redis protocol."""

    def __init__(self, host, port, password, graph_name):
        if not host:
            raise ValueError("Missing FALKORDB_HOST. Check your .env.")
        self.client = FalkorDB(host=host, port=port, password=password)
        self.graph = self.client.select_graph(graph_name)

    def run_write(self, query, params=None):
        self.graph.query(query, params or {})

    def run_read(self, query, params=None):
        result = self.graph.query(query, params or {})
        cols = result.header  # list of (type, name) or name-only depending on client version
        rows = []
        for record in result.result_set:
            row = {}
            for i, val in enumerate(record):
                try:
                    col_name = cols[i][1] if isinstance(cols[i], (list, tuple)) else cols[i]
                except (IndexError, TypeError):
                    col_name = f"col{i}"
                row[col_name] = val
            rows.append(row)
        return rows

    def close(self):
        pass  # FalkorDB python client has no persistent handle to close


class ArangoConnection:
    """ArangoDB — AQL over HTTP."""

    def __init__(self, url, user, password, db_name):
        if not url or not password:
            raise ValueError("Missing ARANGODB_URL/password. Check your .env.")
        client = ArangoClient(hosts=url)
        sys_db = client.db("_system", username=user, password=password)
        if not sys_db.has_database(db_name):
            sys_db.create_database(db_name)
        self.db = client.db(db_name, username=user, password=password)

    def run_write(self, query, params=None):
        cursor = self.db.aql.execute(query, bind_vars=params or {})
        list(cursor)  # drain to force execution

    def run_read(self, query, params=None):
        cursor = self.db.aql.execute(query, bind_vars=params or {})
        return list(cursor)

    def close(self):
        pass


def connect(platform_config):
    kind = platform_config["kind"]
    if kind == "bolt":
        return Neo4jFamilyConnection(
            platform_config["uri"], platform_config["user"], platform_config["password"]
        )
    if kind == "redis":
        return FalkorDBConnection(
            platform_config["host"], platform_config["port"],
            platform_config["password"], platform_config["graph_name"],
        )
    if kind == "arango":
        return ArangoConnection(
            platform_config["url"], platform_config["user"],
            platform_config["password"], platform_config["db_name"],
        )
    raise ValueError(f"Unknown platform kind: {kind}")