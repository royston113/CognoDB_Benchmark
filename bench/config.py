"""
Central place that reads every credential and benchmark parameter from
environment variables (via .env). No secrets are ever hardcoded here.
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv
from pathlib import Path
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


def _int(name, default):
    return int(os.getenv(name, default))


def _float(name, default):
    return float(os.getenv(name, default))


@dataclass
class BenchParams:
    iterations: int = field(default_factory=lambda: _int("BENCH_ITERATIONS", 100))
    warmup_iterations: int = field(default_factory=lambda: _int("BENCH_WARMUP_ITERATIONS", 20))
    concurrency_levels: list = field(default_factory=lambda: [
        int(x) for x in os.getenv("BENCH_CONCURRENCY_LEVELS", "1,10,40").split(",")
    ])
    mixed_duration_seconds: int = field(default_factory=lambda: _int("BENCH_MIXED_DURATION_SECONDS", 30))
    mixed_read_write_ratio: float = field(default_factory=lambda: _float("BENCH_MIXED_READ_WRITE_RATIO", 0.9))
    random_seed: int = field(default_factory=lambda: _int("BENCH_RANDOM_SEED", 42))


PLATFORMS = {
    "cognodb": {
        "kind": "bolt",
        "uri": os.getenv("COGNODB_URI"),
        "user": os.getenv("COGNODB_USER", "cognodb"),
        "password": os.getenv("COGNODB_PASSWORD"),
        "display_name": "CognoDB Cloud",
        "advertised_specs": "Free tier (c0): burstable 0.5 vCPU, 256 MB RAM, 1 GB disk",
    },
    "neo4j": {
        "kind": "bolt",
        "uri": os.getenv("NEO4J_URI"),
        "user": os.getenv("NEO4J_USER", "neo4j"),
        "password": os.getenv("NEO4J_PASSWORD"),
        "display_name": "Neo4j AuraDB Free",
        "advertised_specs": "AuraDB Free: shared vCPU, 1 GB RAM instance class, capped at 50k nodes / 175k relationships",
    },
    "memgraph": {
        "kind": "bolt",
        "uri": os.getenv("MEMGRAPH_URI"),
        "user": os.getenv("MEMGRAPH_USER", "memgraph"),
        "password": os.getenv("MEMGRAPH_PASSWORD"),
        "display_name": "Memgraph Cloud",
        "advertised_specs": "Cloud free trial project: up to 2 GB RAM, shared vCPU",
    },
    "falkordb": {
        "kind": "redis",
        "host": os.getenv("FALKORDB_HOST"),
        "port": _int("FALKORDB_PORT", 6379),
        "password": os.getenv("FALKORDB_PASSWORD"),
        "graph_name": os.getenv("FALKORDB_GRAPH_NAME", "wikivote"),
        "display_name": "FalkorDB Cloud",
        "advertised_specs": "Free tier: 100 MB RAM (max in-memory dataset size), shared vCPU",
    },
    "arangodb": {
        "kind": "arango",
        "url": os.getenv("ARANGODB_URL"),
        "user": os.getenv("ARANGODB_USER", "root"),
        "password": os.getenv("ARANGODB_PASSWORD"),
        "db_name": os.getenv("ARANGODB_DB", "wikivote"),
        "display_name": "ArangoDB Oasis",
        "advertised_specs": "Oasis free trial: entry-size deployment, ~2 GB RAM / 1 vCPU shared",
    },
}

DATASET_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "wiki-Vote.txt")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
