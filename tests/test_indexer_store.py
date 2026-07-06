from indexer.store import ChromaStore


def test_add_count_query(tmp_path):
    store = ChromaStore(str(tmp_path / "db"), "knowledge")
    store.add(
        ids=["a", "b", "c"],
        embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        documents=["doc a", "doc b", "doc c"],
        metadatas=[{"k": "1"}, {"k": "2"}, {"k": "3"}],
    )
    assert store.count() == 3
    res = store.query([1.0, 0.0, 0.0], k=1)
    assert res[0]["id"] == "a"
    assert res[0]["document"] == "doc a"
    assert res[0]["metadata"]["k"] == "1"
    assert "distance" in res[0]
