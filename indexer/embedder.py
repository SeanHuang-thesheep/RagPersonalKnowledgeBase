from typing import Protocol


class Embedder(Protocol):
    def embed(self, texts: list) -> list: ...


class OpenAIEmbedder:
    def __init__(self, model: str = "text-embedding-3-small", api_key: str | None = None, _client=None):
        self._model = model
        if _client is not None:
            self._client = _client
        else:
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)

    def embed(self, texts: list) -> list:
        resp = self._client.embeddings.create(model=self._model, input=list(texts))
        return [d.embedding for d in resp.data]
