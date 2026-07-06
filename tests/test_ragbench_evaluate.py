import json

import pytest

from indexer import ChromaStore, index_jsonl
from ragbench.evaluate import evaluate_retrieval


class FakeEmbedder:
    def embed(self, texts):
        out = []
        for t in texts:
            out.append([
                1.0 if "alpha" in t else 0.0,
                1.0 if "beta" in t else 0.0,
                1.0 if "gamma" in t else 0.0,
            ])
        return out


def _c(cid, kw):
    body = f"passage about {kw} topic"
    return {"id": cid, "text": body, "body": body, "doc_title": "d", "source": "d.md",
            "heading_path": ["A"], "page": 1, "parent_id": None, "order": 0}


def _jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _build_index(tmp_path):
    chunks = [_c("d-0", "alpha"), _c("d-1", "beta"), _c("d-2", "gamma")]
    cjl = str(tmp_path / "c.jsonl")
    _jsonl(cjl, chunks)
    db = str(tmp_path / "db")
    store = ChromaStore(db, "knowledge")
    index_jsonl(cjl, db_path=db, embedder=FakeEmbedder(), store=store)
    return db


def test_evaluate_recall_and_structure(tmp_path):
    db = _build_index(tmp_path)
    golden = str(tmp_path / "g.jsonl")
    _jsonl(golden, [
        {"gold_id": "d-0", "lang": "en", "query": "find alpha"},
        {"gold_id": "d-1", "lang": "zh", "query": "找 beta"},
    ])
    report = evaluate_retrieval(golden, db_path=db, collection="knowledge",
                                embedder=FakeEmbedder(), ks=(1, 3))
    assert report["en"]["recall@1"] == 1.0
    assert report["en"]["mrr"] == 1.0
    assert report["zh"]["recall@1"] == 1.0
    assert report["overall"]["n"] == 2


def test_evaluate_missing_golden_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        evaluate_retrieval("nope.jsonl", db_path=str(tmp_path / "db"), embedder=FakeEmbedder())
