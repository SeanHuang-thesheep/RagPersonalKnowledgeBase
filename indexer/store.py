class ChromaStore:
    def __init__(self, path: str, collection: str = "knowledge"):
        import chromadb

        # 注意：chromadb 要求集合名 3-512 字符（[a-zA-Z0-9._-]，首尾字母数字）。
        # 我们用合法默认名，并直接透传调用方的名字——非法名由 chromadb 明确报错，
        # 不做静默改名，避免"传入名与实际名不一致"的隐蔽陷阱。
        self._client = chromadb.PersistentClient(path=path)
        self._col = self._client.get_or_create_collection(
            name=collection,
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
