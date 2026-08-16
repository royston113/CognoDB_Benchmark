"""
Single entry point: loads the dataset and runs the full workload suite
against every configured platform, one after another. A failure on one
platform (e.g. a free-tier timeout) is caught, logged, and recorded —
it does not abort the run for the remaining platforms. This matters
because free-tier flakiness is itself something the assignment asks us
to report honestly rather than hide.

Usage:
    python bench/run_all.py                # all 5 platforms
    python bench/run_all.py neo4j falkordb  # just these two
"""
import sys
import os
import json
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bench.config import PLATFORMS, RESULTS_DIR
from loaders.load_cypher import load as load_cypher_platform
from loaders.load_arango import load as load_arango_platform
from bench.run_workloads import run as run_workload_suite

CYPHER_PLATFORMS = {"cognodb", "neo4j", "memgraph", "falkordb"}


def run_platform(platform_key, run_log):
    try:
        print(f"\n{'='*60}\n{platform_key.upper()} — LOAD\n{'='*60}")
        if platform_key in CYPHER_PLATFORMS:
            load_cypher_platform(platform_key)
        else:
            load_arango_platform()
        run_log[platform_key] = {"load": "ok"}
    except Exception as e:
        print(f"!! LOAD FAILED for {platform_key}: {e}")
        traceback.print_exc()
        run_log[platform_key] = {"load": f"FAILED: {e}"}
        return  # don't attempt workloads if load failed

    try:
        print(f"\n{'='*60}\n{platform_key.upper()} — WORKLOADS\n{'='*60}")
        run_workload_suite(platform_key)
        run_log[platform_key]["workloads"] = "ok"
    except Exception as e:
        print(f"!! WORKLOADS FAILED for {platform_key}: {e}")
        traceback.print_exc()
        run_log[platform_key]["workloads"] = f"FAILED: {e}"


def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else list(PLATFORMS.keys())
    invalid = [t for t in targets if t not in PLATFORMS]
    if invalid:
        print(f"Unknown platform(s): {invalid}. Valid: {list(PLATFORMS.keys())}")
        sys.exit(1)

    run_log = {}
    for platform_key in targets:
        run_platform(platform_key, run_log)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "run_log.json"), "w") as f:
        json.dump(run_log, f, indent=2)

    print(f"\n{'='*60}\nRUN SUMMARY\n{'='*60}")
    for platform_key, status in run_log.items():
        print(f"  {platform_key}: {status}")
    print(f"\nFull results in {RESULTS_DIR}/. Run bench/build_report.py to generate README tables + charts.")


if __name__ == "__main__":
    main()
