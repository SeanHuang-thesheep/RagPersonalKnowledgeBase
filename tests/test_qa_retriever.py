import json

from indexer import ChromaStore, index_jsonl
from qa.retriever import retrieve


class FakeEmbedder:
    def embed(self, texts):
        return [[1.0 if "alpha" in t else 0.0,
                 1.0 if "beta" in t else 0.0,
                 1.0 if "gamma" in t else 0.0] for t in texts]


def _c(cid, kw):
    body = f"passage about {kw} topic"
    return {"id": cid, "text": body, "body": body, "doc_title": "d", "source": "d.md",
            "heading_path": ["A"], "page": 1, "parent_id": None, "order": 0}


def _build(tmp_path):
    cjl = str(tmp_path / "c.jsonl")
    with open(cjl, "w", encoding="utf-8") as f:
        for c in [_c("d-0", "alpha"), _c("d-1", "beta"), _c("d-2", "gamma")]:
            f.write(json.dumps(c) + "\n")
    db = str(tmp_path / "db")
    store = ChromaStore(db, "knowledge")
    index_jsonl(cjl, db_path=db, embedder=FakeEmbedder(), store=store)
    return db


def test_retrieve_top_hit_and_k(tmp_path):
    db = _build(tmp_path)
    hits = retrieve("find alpha", db_path=db, embedder=FakeEmbedder(), k=1)
    assert len(hits) == 1
    assert hits[0]["id"] == "d-0"
    assert "document" in hits[0] and "metadata" in hits[0]
