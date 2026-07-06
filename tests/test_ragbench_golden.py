import json

import pytest

from ragbench.golden import gen_golden, write_golden, _is_substantive


class FakeGen:
    def generate(self, body):
        return {"en": "q-en", "zh": "q-zh"}


def _chunks(tmp_path, chunks):
    p = tmp_path / "c.jsonl"
    with open(p, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    return str(p)


def _c(cid, body):
    return {"id": cid, "text": body, "body": body, "doc_title": "d", "source": "d.md",
            "heading_path": ["A"], "page": 1, "parent_id": None, "order": 0}


def test_substantive_filter():
    assert _is_substantive("a" * 100, 80) is True
    assert _is_substantive("short", 80) is False
    assert _is_substantive(". . . . . . . . . . . . . . . . . . . . . . . . . . . . . .", 80) is False


def test_gen_golden_two_langs_and_filter(tmp_path):
    chunks = [
        _c("d-0", "This is a substantive paragraph about ordinary differential equations and their order. " * 2),
        _c("d-1", "Another substantive passage discussing vectors, matrices and linear superposition in detail. " * 2),
        _c("d-2", "short"),
    ]
    jl = _chunks(tmp_path, chunks)
    rows = gen_golden(jl, n=10, gen=FakeGen(), seed=0)
    ids = {r["gold_id"] for r in rows}
    assert "d-2" not in ids
    assert len(rows) == 4
    langs = {r["lang"] for r in rows}
    assert langs == {"en", "zh"}
    assert all("query" in r and "gold_id" in r for r in rows)


def test_gen_golden_seed_reproducible(tmp_path):
    chunks = [_c(f"d-{i}", f"substantive passage number {i} with enough words to pass the length filter here. " * 2) for i in range(6)]
    jl = _chunks(tmp_path, chunks)
    a = gen_golden(jl, n=3, gen=FakeGen(), seed=42)
    b = gen_golden(jl, n=3, gen=FakeGen(), seed=42)
    assert [r["gold_id"] for r in a] == [r["gold_id"] for r in b]


def test_write_golden(tmp_path):
    rows = [{"gold_id": "d-0", "lang": "en", "query": "q"}]
    out = str(tmp_path / "g.jsonl")
    write_golden(rows, out)
    lines = [l for l in open(out, encoding="utf-8").read().splitlines() if l]
    assert json.loads(lines[0])["gold_id"] == "d-0"


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        gen_golden("nope.jsonl", gen=FakeGen())
