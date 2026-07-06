class ChromaStore:
    def __init__(self, path: str, collection: str = "kb"):
        import chromadb

        # chromadb 1.5.9 requires collection names to be 3-512 characters
        # long. Pad short names (e.g. the default "kb") so callers can keep
        # using short, human-friendly identifiers.
        name = collection
        if len(name) < 3:
            name = (name + "col")[: max(3, len(name))]

        self._client = chromadb.PersistentClient(path=path)
        self._col = self._client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )

    def add(self, ids, embeddings, documents, metadatas) -> None:
        self._col.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    def query(self, embedding, k: int = 5, where=None) -> list:
        r = self._col.query(query_embeddings=[embedding], n_results=k, where=where)
        ids = r["ids"][0]
        docs = r["documents"][0]
        metas = r["metadatas"][0]
        dists = r["distances"][0]
        return [
            {"id": ids[i], "document": docs[i], "metadata": metas[i], "distance": dists[i]}
            for i in range(len(ids))
        ]

    def count(self) -> int:
        return self._col.count()
