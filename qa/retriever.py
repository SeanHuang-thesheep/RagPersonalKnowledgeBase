from indexer import ChromaStore


def retrieve(question, *, db_path, collection="knowledge", embedder=None, k=5):
    if embedder is None:
        from indexer import OpenAIEmbedder
        embedder = OpenAIEmbedder()
    store = ChromaStore(db_path, collection)
    vec = embedder.embed([question])[0]
    return store.query(vec, k=k)
