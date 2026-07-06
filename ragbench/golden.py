import json
import os
import random
import re
from typing import Protocol


class QuestionGen(Protocol):
    def generate(self, body: str) -> dict: ...


_PROMPT = (
    "Below is a passage from a document. Write ONE question that can be answered "
    "ONLY by this passage — provide it in both English and Chinese. Return STRICT "
    'JSON and nothing else: {{"en": "...", "zh": "..."}}\n\nPassage:\n{body}'
)


class OpenAIQuestionGen:
    def __init__(self, model: str = "gpt-4o-mini", api_key: str | None = None, _client=None):
        self._model = model
        if _client is not None:
            self._client = _client
        else:
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)

    def generate(self, body: str) -> dict:
        resp = self._client.chat.completions.create(
            model=self._model,
            max_tokens=300,
            messages=[{"role": "user", "content": _PROMPT.format(body=body[:2000])}],
        )
        text = (resp.choices[0].message.content or "").strip()
        t = text.strip("`").strip()
        if t.lower().startswith("json"):
            t = t[4:].strip()
        try:
            data = json.loads(t)
            return {"en": str(data.get("en", "")).strip(), "zh": str(data.get("zh", "")).strip()}
        except Exception:
            return {"en": body[:50], "zh": ""}


def _is_substantive(body: str, min_body_len: int) -> bool:
    if len(body) < min_body_len:
        return False
    cleaned = re.sub(r"[\s.·•\-–—|/()]+", "", body)
    return len(cleaned) >= max(20, min_body_len // 2)


def gen_golden(chunks_jsonl, *, n: int = 50, gen=None, min_body_len: int = 80, seed: int = 0) -> list:
    if not os.path.isfile(chunks_jsonl):
        raise FileNotFoundError(f"JSONL not found: {chunks_jsonl}")
    chunks = []
    with open(chunks_jsonl, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    eligible = [c for c in chunks if _is_substantive(c.get("body", ""), min_body_len)]
    if not eligible:
        return []
    rng = random.Random(seed)
    sampled = rng.sample(eligible, min(n, len(eligible)))
    if gen is None:
        gen = OpenAIQuestionGen()
    rows = []
    for c in sampled:
        qs = gen.generate(c["body"])
        for lang in ("en", "zh"):
            q = (qs.get(lang) or "").strip()
            if q:
                rows.append({"gold_id": c["id"], "lang": lang, "query": q})
    return rows


def write_golden(rows, path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
