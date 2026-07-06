import json

from indexer import ChromaStore, index_jsonl
from ragbench.cli import main


class FakeGen:
    def generate(self, body):
        return {"en": "q-en", "zh": "q-zh"}


class FakeEmbedder:
    def embed(self, texts):
        return [[1.0 if "alpha" in t else 0.0, 0.0, 0.0] for t in texts]


def _c(cid, kw):
    body = f"substantive passage about {kw} with plenty of words to pass the length filter here. " * 2
    return {"id": cid, "text": body, "body": body, "doc_title": "d", "source": "d.md",
            "heading_path": ["A"], "page": 1, "parent_id": None, "order": 0}


def _jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def test_cli_gen(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("ragbench.golden.OpenAIQuestionGen", FakeGen)
    cjl = str(tmp_path / "c.jsonl")
    _jsonl(cjl, [_c("d-0", "alpha"), _c("d-1", "beta")])
    out = str(tmp_path / "g.jsonl")
    rc = main(["gen", cjl, "-o", out, "--n", "10"])
    assert rc == 0
    lines = [l for l in open(out, encoding="utf-8").read().splitlines() if l]
    assert len(lines) == 4
    assert "golden:" in capsys.readouterr().err


def test_cli_run(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("indexer.OpenAIEmbedder", FakeEmbedder)
    cjl = str(tmp_path / "c.jsonl")
    _jsonl(cjl, [_c("d-0", "alpha")])
    db = str(tmp_path / "db")
    store = ChromaStore(db, "knowledge")
    index_jsonl(cjl, db_path=db, embedder=FakeEmbedder(), store=store)
    golden = str(tmp_path / "g.jsonl")
    _jsonl(golden, [{"gold_id": "d-0", "lang": "en", "query": "find alpha"}])
    rc = main(["run", golden, "--db", db])
    assert rc == 0
    assert "recall@1" in capsys.readouterr().out


def test_cli_missing_file_returns_error(capsys):
    rc = main(["run", "nope.jsonl"])
    assert rc == 1
    assert "Error" in capsys.readouterr().err
