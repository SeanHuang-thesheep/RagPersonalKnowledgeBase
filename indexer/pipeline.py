import json
import os

from .store import ChromaStore


def _metadata(ch: dict) -> dict:
    return {
        "doc_title": ch["doc_title"],
        "source": ch["source"],
        "heading_path": " › ".join(ch.get("heading_path") or []),
        "page": ch["page"] if ch.get("page") is not None else -1,
        "parent_id": ch.get("parent_id") or "",
        "order": ch["order"],
    }


def index_jsonl(jsonl_path, *, db_path, collection="knowledge", embedder=None, batch_size=64, store=None) -> int:
    if not os.path.isfile(jsonl_path):
        raise FileNotFoundError(f"JSONL not found: {jsonl_path}")
    chunks = []
    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    if not chunks:
        return 0
    if embedder is None:
        from .embedder import OpenAIEmbedder
        embedder = OpenAIEmbedder()
    if store is None:
        store = ChromaStore(db_path, collection)

    total = 0
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        embeddings = embedder.embed([c["text"] for c in batch])
        store.add(
            ids=[c["id"] for c in batch],
            embeddings=embeddings,
            documents=[c["body"] for c in batch],
            metadatas=[_metadata(c) for c in batch],
        )
        total += len(batch)
    return total
