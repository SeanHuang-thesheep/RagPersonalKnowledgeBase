import json

from indexer.cli import main


class FakeEmbedder:
    def embed(self, texts):
        return [[float(len(t)), 0.0, 0.0] for t in texts]


def _jsonl(tmp_path):
    p = tmp_path / "c.jsonl"
    ch = {"id": "d-0", "text": "hello", "body": "hello body", "doc_title": "d",
          "source": "d.md", "heading_path": ["A"], "page": 1, "parent_id": None, "order": 0}
    p.write_text(json.dumps(ch, ensure_ascii=False) + "\n", encoding="utf-8")
    return str(p)


def test_cli_indexes(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("indexer.embedder.OpenAIEmbedder", FakeEmbedder)
    jl = _jsonl(tmp_path)
    rc = main([jl, "--db", str(tmp_path / "db")])
    assert rc == 0
    assert "indexed:" in capsys.readouterr().err


def test_cli_missing_file_returns_error(capsys):
    rc = main(["nope.jsonl"])
    assert rc == 1
    assert "Error" in capsys.readouterr().err
