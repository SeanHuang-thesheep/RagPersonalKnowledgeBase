import json

from indexer import ChromaStore, index_jsonl
from qa.cli import main


class FakeEmbedder:
    def embed(self, texts):
        return [[1.0 if "alpha" in t else 0.0, 0.0, 0.0] for t in texts]


class FakeChat:
    def complete(self, system, user):
        return "the answer [1]"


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


def test_cli_prints_answer_and_sources(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("indexer.OpenAIEmbedder", FakeEmbedder)
    monkeypatch.setattr("qa.generator.OpenAIChat", FakeChat)
    db = _build(tmp_path)
    rc = main(["find alpha", "--db", db])
    assert rc == 0
    out = capsys.readouterr().out
    assert "the answer" in out
    assert "d-0" in out and "engsci" in out


def test_cli_empty_index_not_found(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("indexer.OpenAIEmbedder", FakeEmbedder)
    monkeypatch.setattr("qa.generator.OpenAIChat", FakeChat)
    db = str(tmp_path / "emptydb")
    ChromaStore(db, "knowledge")
    rc = main(["anything", "--db", db])
    assert rc == 0
    assert "未找到" in capsys.readouterr().out
