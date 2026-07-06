def recall_at_k(ranked_ids: list, gold_id, k: int) -> float:
    return 1.0 if gold_id in ranked_ids[:k] else 0.0


def reciprocal_rank(ranked_ids: list, gold_id) -> float:
    for i, rid in enumerate(ranked_ids):
        if rid == gold_id:
            return 1.0 / (i + 1)
    return 0.0
