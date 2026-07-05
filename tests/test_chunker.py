import json

import pytest

from chunker.chunk import chunk_markdown, write_jsonl


def _write(tmp_path, text, name="doc.md"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_section_boundary_and_heading_path(tmp_path):
    md = _write(tmp_path, "## A\n\naaa body one\n\n## B\n\nbbb body two\n")
    chunks = chunk_markdown(md, add_context_header=False)
    paths = [c.heading_path for c in chunks]
    assert ["A"] in paths and ["B"] in paths
    a = [c for c in chunks if c.heading_path == ["A"]][0]
    b = [c for c in chunks if c.heading_path == ["B"]][0]
    assert a.body == "aaa body one"
    assert b.body == "bbb body two"


def test_doc_title_is_stem(tmp_path):
    md = _write(tmp_path, "## A\n\ncontent\n", name="mydoc.md")
    chunks = chunk_markdown(md)
    assert chunks[0].doc_title == "mydoc"
    assert chunks[0].source == "mydoc.md"


def test_page_captured(tmp_path):
    md = _write(tmp_path, "<!-- page 9 -->\n\n## S\n\nsome body text\n")
    chunks = chunk_markdown(md)
    assert chunks[0].page == 9


def test_context_header(tmp_path):
    md = _write(tmp_path, "<!-- page 9 -->\n\n## S\n\nbody\n", name="engsci.md")
    chunks = chunk_markdown(md)
    t = chunks[0].text
    assert t.startswith("[文档: engsci")
    assert "S" in t and "第9页" in t
    assert t.endswith("body")


def test_no_context_header_equals_body(tmp_path):
    md = _write(tmp_path, "## S\n\nbody text here\n")
    chunks = chunk_markdown(md, add_context_header=False)
    assert chunks[0].text == chunks[0].body == "body text here"


def test_large_section_splits_with_overlap(tmp_path):
    blocks = "\n\n".join(f"block{i} alpha beta gamma delta" for i in range(6))
    md = _write(tmp_path, f"## S\n\n{blocks}\n")
    chunks = chunk_markdown(md, target_tokens=10, overlap_ratio=0.2, add_context_header=False)
    assert len(chunks) >= 2
    assert chunks[0].parent_id is None
    assert chunks[1].parent_id == chunks[0].id
    assert chunks[0].body[-4:] in chunks[1].body


def test_no_orphan_overlap_only_chunk(tmp_path):
    blocks = "\n\n".join(f"block{i} alpha beta gamma delta" for i in range(6))
    md = _write(tmp_path, f"## S\n\n{blocks}\n\n## T\n\nnext section body\n")
    chunks = chunk_markdown(md, target_tokens=10, overlap_ratio=0.3, add_context_header=False)
    s_chunks = [c for c in chunks if c.heading_path == ["S"]]
    # 每个 S 段 chunk 都含真实内容（不存在只由重叠种子构成的孤儿块）
    assert all("block" in c.body for c in s_chunks)


def test_order_increments(tmp_path):
    md = _write(tmp_path, "## A\n\nx\n\n## B\n\ny\n")
    chunks = chunk_markdown(md)
    assert [c.order for c in chunks] == list(range(len(chunks)))


def test_empty_md(tmp_path):
    md = _write(tmp_path, "")
    assert chunk_markdown(md) == []


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        chunk_markdown("nope.md")


def test_write_jsonl(tmp_path):
    md = _write(tmp_path, "## A\n\naaa\n\n## B\n\nbbb\n")
    chunks = chunk_markdown(md)
    out = str(tmp_path / "out.jsonl")
    write_jsonl(chunks, out)
    lines = [l for l in open(out, encoding="utf-8").read().splitlines() if l]
    assert len(lines) == len(chunks)
    obj = json.loads(lines[0])
    for k in ("id", "text", "body", "doc_title", "source", "heading_path", "page", "parent_id", "order"):
        assert k in obj
