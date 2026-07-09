from typing import Protocol

from office import MATH_NOTATION_RULES


class Chat(Protocol):
    def complete(self, system: str, user: str) -> str: ...


_NOT_FOUND = "未找到相关内容（检索到的资料中没有可回答该问题的信息）。"

_SYSTEM = (
    "You are a retrieval-augmented assistant. Answer the user's question STRICTLY "
    "using the numbered context passages provided. If the answer is not in the "
    "context, clearly say you could not find it — do NOT invent facts. Answer in the "
    "same language as the question. Cite sources inline as [n] referring to the "
    "passage numbers.\n\n"
    "Math in the context uses a linear notation with these rules — interpret it "
    "accordingly:\n{rules}"
)


class OpenAIChat:
    def __init__(self, model: str = "gpt-4o-mini", api_key: str | None = None, _client=None):
        self._model = model
        if _client is not None:
            self._client = _client
        else:
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)

    def complete(self, system: str, user: str) -> str:
        resp = self._client.chat.completions.create(
            model=self._model,
            max_tokens=800,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (resp.choices[0].message.content or "").strip()


def _format_context(hits) -> str:
    lines = []
    for i, h in enumerate(hits, 1):
        m = h.get("metadata", {})
        loc = m.get("doc_title", "")
        hp = m.get("heading_path", "")
        if hp:
            loc += f" › {hp}"
        page = m.get("page")
        if page not in (None, -1):
            loc += f" · 第{page}页"
        lines.append(f"[{i}] ({loc}): {h.get('document', '')}")
    return "\n\n".join(lines)


def generate_answer(question, hits, *, chat=None, model: str = "gpt-4o-mini") -> str:
    if not hits:
        return _NOT_FOUND
    system = _SYSTEM.format(rules=MATH_NOTATION_RULES)
    user = f"Question: {question}\n\nContext:\n{_format_context(hits)}"
    if chat is None:
        chat = OpenAIChat(model=model)
    return chat.complete(system, user)
