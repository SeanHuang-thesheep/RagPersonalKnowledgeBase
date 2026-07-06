from indexer.embedder import OpenAIEmbedder


class _Data:
    def __init__(self, emb):
        self.embedding = emb


class _Resp:
    def __init__(self):
        self.data = [_Data([0.1, 0.2]), _Data([0.3, 0.4])]


class _Emb:
    def __init__(self):
        self.last = None

    def create(self, **kw):
        self.last = kw
        return _Resp()


class _Client:
    def __init__(self):
        self.embeddings = _Emb()


def test_embed_builds_request_and_returns_vectors():
    c = _Client()
    e = OpenAIEmbedder(_client=c)
    out = e.embed(["a", "b"])
    assert out == [[0.1, 0.2], [0.3, 0.4]]
    assert c.embeddings.last["model"] == "text-embedding-3-small"
    assert c.embeddings.last["input"] == ["a", "b"]
