"""
Reads results/*.json (produced by run_all.py) and generates:
  - results/RESULTS_TABLES.md  — markdown tables ready to paste into README.md
  - charts/*.png               — comparison bar charts per metric

Usage: python bench/build_report.py
"""
import sys
import os
import json
import glob

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bench.config import PLATFORMS, RESULTS_DIR

CHARTS_DIR = os.path.join(os.path.dirname(__file__), "..", "charts")


def load_json(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def collect_results():
    load_results = {}
    workload_results = {}
    for key in PLATFORMS:
        load_results[key] = load_json(os.path.join(RESULTS_DIR, f"load_{key}.json"))
        workload_results[key] = load_json(os.path.join(RESULTS_DIR, f"workloads_{key}.json"))
    return load_results, workload_results


def fmt(v, suffix=""):
    if v is None:
        return "N/A"
    if isinstance(v, float):
        return f"{v:,.2f}{suffix}"
    return f"{v}{suffix}"


def build_load_table(load_results):
    lines = [
        "| Platform | Nodes/sec | Relationships/sec | Total load time (s) |",
        "|---|---|---|---|",
    ]
    for key, cfg in PLATFORMS.items():
        r = load_results.get(key)
        if r is None:
            lines.append(f"| {cfg['display_name']} | not run | not run | not run |")
            continue
        lines.append(
            f"| {cfg['display_name']} | {fmt(r.get('nodes_per_second'))} | "
            f"{fmt(r.get('relationships_per_second'))} | {fmt(r.get('total_load_seconds'))} |"
        )
    return "\n".join(lines)


def build_latency_table(workload_results, metric_key, title):
    lines = [
        f"**{title}**",
        "",
        "| Platform | p50 (ms) | p95 (ms) | n |",
        "|---|---|---|---|",
    ]
    for key, cfg in PLATFORMS.items():
        r = workload_results.get(key)
        if r is None or metric_key not in r:
            lines.append(f"| {cfg['display_name']} | not run | not run | - |")
            continue
        m = r[metric_key]
        lines.append(f"| {cfg['display_name']} | {fmt(m.get('p50'))} | {fmt(m.get('p95'))} | {m.get('n', '-')} |")
    return "\n".join(lines)


def build_mixed_table(workload_results):
    lines = [
        "**Mixed read/write throughput**",
        "",
        "| Platform | Concurrency | QPS | p50 (ms) | p95 (ms) |",
        "|---|---|---|---|---|",
    ]
    for key, cfg in PLATFORMS.items():
        r = workload_results.get(key)
        if r is None or "mixed_workload" not in r:
            lines.append(f"| {cfg['display_name']} | - | not run | - | - |")
            continue
        for concurrency, stat in r["mixed_workload"].items():
            lines.append(
                f"| {cfg['display_name']} | {concurrency} | {fmt(stat.get('qps'))} | "
                f"{fmt(stat.get('p50'))} | {fmt(stat.get('p95'))} |"
            )
    return "\n".join(lines)


def build_charts(workload_results):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed — skipping charts. pip install matplotlib to enable.")
        return

    os.makedirs(CHARTS_DIR, exist_ok=True)

    metrics = [
        ("traversal_1hop", "1-hop traversal latency"),
        ("traversal_2hop", "2-hop traversal latency"),
        ("traversal_3hop", "3-hop traversal latency"),
        ("point_lookup", "Point lookup latency"),
        ("filtered_lookup", "Filtered/indexed lookup latency"),
        ("aggregation", "Aggregation latency"),
    ]

    for metric_key, title in metrics:
        labels, p50s, p95s = [], [], []
        for key, cfg in PLATFORMS.items():
            r = workload_results.get(key)
            if r is None or metric_key not in r or r[metric_key].get("p50") is None:
                continue
            labels.append(cfg["display_name"])
            p50s.append(r[metric_key]["p50"])
            p95s.append(r[metric_key]["p95"])

        if not labels:
            continue

        x = range(len(labels))
        width = 0.35
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar([i - width / 2 for i in x], p50s, width, label="p50")
        ax.bar([i + width / 2 for i in x], p95s, width, label="p95")
        ax.set_ylabel("Latency (ms)")
        ax.set_title(title)
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, rotation=30, ha="right")
        ax.legend()
        fig.tight_layout()
        out_path = os.path.join(CHARTS_DIR, f"{metric_key}.png")
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        print(f"Saved {out_path}")


def main():
    load_results, workload_results = collect_results()

    sections = [
        "## Results matrix\n",
        "### Data loading\n",
        build_load_table(load_results),
        "",
        "### Traversals\n",
        build_latency_table(workload_results, "traversal_1hop", "1-hop traversal"),
        "",
        build_latency_table(workload_results, "traversal_2hop", "2-hop traversal"),
        "",
        build_latency_table(workload_results, "traversal_3hop", "3-hop traversal"),
        "",
        "### Lookups\n",
        build_latency_table(workload_results, "point_lookup", "Point lookup"),
        "",
        build_latency_table(workload_results, "filtered_lookup", "Indexed/filtered lookup (in_degree)"),
        "",
        "### Aggregation\n",
        build_latency_table(workload_results, "aggregation", "Group-by aggregation over VOTES_FOR"),
        "",
        "### Mixed workload\n",
        build_mixed_table(workload_results),
        "",
    ]

    out_path = os.path.join(RESULTS_DIR, "RESULTS_TABLES.md")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(out_path, "w") as f:
        f.write("\n".join(sections))
    print(f"Wrote {out_path} — paste its contents into README.md's results section.")

    build_charts(workload_results)


if __name__ == "__main__":
    main()
