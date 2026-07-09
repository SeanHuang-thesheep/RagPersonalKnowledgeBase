from qa.generator import generate_answer, _NOT_FOUND


class FakeChat:
    def __init__(self):
        self.calls = []

    def complete(self, system, user):
        self.calls.append({"system": system, "user": user})
        return "FIXED ANSWER [1]"


def _hit(cid, doc):
    return {"id": cid, "document": doc,
            "metadata": {"doc_title": "engsci", "heading_path": "1.1 ODE", "page": 9},
            "distance": 0.1}


def test_generate_builds_prompt_and_answers():
    chat = FakeChat()
    hits = [_hit("d-0", "The ODE order is 1.")]
    out = generate_answer("What is the order?", hits, chat=chat)
    assert out == "FIXED ANSWER [1]"
    call = chat.calls[0]
    assert "[1]" in call["user"] and "The ODE order is 1." in call["user"]
    assert "context" in call["system"].lower()
    assert "[(" in call["system"]


def test_generate_empty_hits_not_found_no_llm():
    chat = FakeChat()
    out = generate_answer("q", [], chat=chat)
    assert out == _NOT_FOUND
    assert chat.calls == []
