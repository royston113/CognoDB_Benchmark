"""
Downloads the SNAP wiki-Vote dataset (Wikipedia who-votes-on-whom network).

Source: https://snap.stanford.edu/data/wiki-Vote.html
Size:   7,115 nodes, 103,689 directed edges
License: SNAP datasets are free to use for research/educational purposes,
         with attribution (see citation in README).

Why this dataset:
  - >100,000 relationships (assignment requires >= 100k)
  - Small enough to fit every free tier we're benchmarking against,
    including the tightest one (FalkorDB Free: 100MB RAM) and
    Neo4j AuraDB Free's hard cap of 175,000 relationships.
  - Well-known, independently verifiable, single clean edge-list file.

Output: data/wiki-Vote.txt (tab-separated "FromNodeId\tToNodeId", directed edges)
"""
import gzip
import os
import shutil
import urllib.request

URL = "https://snap.stanford.edu/data/wiki-Vote.txt.gz"
GZ_PATH = os.path.join(os.path.dirname(__file__), "wiki-Vote.txt.gz")
OUT_PATH = os.path.join(os.path.dirname(__file__), "wiki-Vote.txt")


def main():
    if os.path.exists(OUT_PATH):
        print(f"Already downloaded: {OUT_PATH}")
        return

    print(f"Downloading {URL} ...")
    urllib.request.urlretrieve(URL, GZ_PATH)

    print("Decompressing ...")
    with gzip.open(GZ_PATH, "rb") as f_in, open(OUT_PATH, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)
    os.remove(GZ_PATH)

    # Quick sanity check on size, so a corrupted/partial download fails loudly.
    edge_count = 0
    node_ids = set()
    with open(OUT_PATH) as f:
        for line in f:
            if line.startswith("#"):
                continue
            a, b = line.strip().split("\t")
            node_ids.add(a)
            node_ids.add(b)
            edge_count += 1

    print(f"Done. {OUT_PATH}")
    print(f"Nodes: {len(node_ids)}  Edges: {edge_count}")
    assert edge_count > 100_000, "Edge count is below the assignment's 100k minimum!"


if __name__ == "__main__":
    main()
