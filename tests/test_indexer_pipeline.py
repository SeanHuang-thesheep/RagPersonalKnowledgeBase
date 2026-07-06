import json

import pytest

from indexer.pipeline import index_jsonl
from indexer.store import ChromaStore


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


def _chunk(cid, text, body, hp, page, parent, order):
    return {"id": cid, "text": text, "body": body, "doc_title": "d", "source": "d.md",
            "heading_path": hp, "page": page, "parent_id": parent, "order": order}


def _jsonl(tmp_path, chunks):
    p = tmp_path / "c.jsonl"
    with open(p, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    return str(p)


def test_index_count_and_query(tmp_path):
    chunks = [
        _chunk("d-0", "alpha text", "alpha body", ["A"], 1, None, 0),
        _chunk("d-1", "beta text", "beta body", ["A"], 2, "d-0", 1),
        _chunk("d-2", "gamma text", "gamma body", ["B"], None, None, 2),
    ]
    jl = _jsonl(tmp_path, chunks)
    store = ChromaStore(str(tmp_path / "db"), "knowledge")
    n = index_jsonl(jl, db_path=str(tmp_path / "db"), embedder=FakeEmbedder(), store=store)
    assert n == 3
    assert store.count() == 3
    res = store.query([1.0, 0.0, 0.0], k=1)
    assert res[0]["id"] == "d-0"
    assert res[0]["document"] == "alpha body"


def test_metadata_roundtrip_and_none(tmp_path):
    chunks = [_chunk("d-2", "gamma text", "gamma body", ["B", "B.1"], None, None, 2)]
    jl = _jsonl(tmp_path, chunks)
    store = ChromaStore(str(tmp_path / "db"), "knowledge")
    index_jsonl(jl, db_path=str(tmp_path / "db"), embedder=FakeEmbedder(), store=store)
    m = store.query([0.0, 0.0, 1.0], k=1)[0]["metadata"]
    assert m["heading_path"] == "B › B.1"
    assert m["page"] == -1
    assert m["parent_id"] == ""


def test_missing_jsonl_raises():
    with pytest.raises(FileNotFoundError):
        index_jsonl("nope.jsonl", db_path="x", embedder=FakeEmbedder())
