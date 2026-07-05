from chunker.model import Chunk


def test_chunk_fields():
    c = Chunk(id="d-0", text="hdr\n\nbody", body="body", doc_title="d",
              source="d.md", heading_path=["A"], page=3, parent_id=None, order=0)
    assert c.id == "d-0"
    assert c.body == "body"
    assert c.heading_path == ["A"]
    assert c.page == 3
    assert c.parent_id is None
    assert c.order == 0
