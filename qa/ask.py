from .generator import generate_answer
from .model import RagAnswer
from .retriever import retrieve


def ask(question, *, db_path, collection="knowledge", k=5, embedder=None, chat=None) -> RagAnswer:
    hits = retrieve(question, db_path=db_path, collection=collection, embedder=embedder, k=k)
    if chat is None and hits:
        from .generator import OpenAIChat
        chat = OpenAIChat()
    answer = generate_answer(question, hits, chat=chat)
    sources = [
        {
            "id": h["id"],
            "doc_title": h.get("metadata", {}).get("doc_title", ""),
            "heading_path": h.get("metadata", {}).get("heading_path", ""),
            "page": h.get("metadata", {}).get("page"),
            "distance": h.get("distance"),
            "document": h.get("document", ""),
        }
        for h in hits
    ]
    return RagAnswer(answer=answer, sources=sources)
