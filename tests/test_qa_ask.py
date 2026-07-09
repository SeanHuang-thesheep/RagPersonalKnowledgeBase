import json

from indexer import ChromaStore, index_jsonl
from qa.ask import ask
from qa.model import RagAnswer


class FakeEmbedder:
    def embed(self, texts):
        return [[1.0 if "alpha" in t else 0.0, 0.0, 0.0] for t in texts]


class FakeChat:
    def complete(self, system, user):
        return "answer text [1]"


def _c(cid, kw):
    body = f"passage about {kw} topic"
    return {"id": cid, "text": body, "body": body, "doc_title": "engsci", "source": "d.md",
            "heading_path": ["A"], "page": 3, "parent_id": None, "order": 0}


def _build(tmp_path):
    cjl = str(tmp_path / "c.jsonl")
    with open(cjl, "w", encoding="utf-8") as f:
        f.write(json.dumps(_c("d-0", "alpha")) + "\n")
    db = str(tmp_path / "db")
    store = ChromaStore(db, "knowledge")
    index_jsonl(cjl, db_path=db, embedder=FakeEmbedder(), store=store)
    return db


def test_ask_returns_answer_and_sources(tmp_path):
    db = _build(tmp_path)
    res = ask("find alpha", db_path=db, embedder=FakeEmbedder(), chat=FakeChat(), k=3)
    assert isinstance(res, RagAnswer)
    assert res.answer == "answer text [1]"
    assert res.sources and res.sources[0]["id"] == "d-0"
    assert res.sources[0]["doc_title"] == "engsci"
    assert res.sources[0]["page"] == 3
