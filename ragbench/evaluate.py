import json
import os
from collections import defaultdict

from indexer import ChromaStore

from .metrics import recall_at_k, reciprocal_rank


def evaluate_retrieval(golden_path, *, db_path, collection="knowledge", embedder=None, ks=(1, 3, 5, 10)) -> dict:
    if not os.path.isfile(golden_path):
        raise FileNotFoundError(f"Golden not found: {golden_path}")
    rows = []
    with open(golden_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if not rows:
        return {"overall": {"n": 0}}
    if embedder is None:
        from indexer import OpenAIEmbedder
        embedder = OpenAIEmbedder()
    store = ChromaStore(db_path, collection)
    max_k = max(ks)

    vectors = embedder.embed([r["query"] for r in rows])
    acc = defaultdict(lambda: {"n": 0, "rr": 0.0, **{k: 0.0 for k in ks}})

    def add(bucket, ranked, gold):
        b = acc[bucket]
        b["n"] += 1
        b["rr"] += reciprocal_rank(ranked, gold)
        for k in ks:
            b[k] += recall_at_k(ranked, gold, k)

    for r, vec in zip(rows, vectors):
        ranked = [x["id"] for x in store.query(vec, k=max_k)]
        add(r.get("lang", "unknown"), ranked, r["gold_id"])
        add("overall", ranked, r["gold_id"])

    report = {}
    for bucket, b in acc.items():
        n = b["n"]
        d = {"n": n, "mrr": round(b["rr"] / n, 4) if n else 0.0}
        for k in ks:
            d[f"recall@{k}"] = round(b[k] / n, 4) if n else 0.0
        report[bucket] = d
    return report
