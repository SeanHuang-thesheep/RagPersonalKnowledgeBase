from ragbench.metrics import recall_at_k, reciprocal_rank


def test_recall_at_k_hit():
    assert recall_at_k(["a", "b", "c"], "b", 2) == 1.0


def test_recall_at_k_miss_out_of_k():
    assert recall_at_k(["a", "b", "c"], "c", 2) == 0.0


def test_recall_at_k_absent():
    assert recall_at_k(["a", "b"], "z", 5) == 0.0


def test_reciprocal_rank_first():
    assert reciprocal_rank(["a", "b", "c"], "a") == 1.0


def test_reciprocal_rank_third():
    assert reciprocal_rank(["a", "b", "c"], "c") == 1.0 / 3


def test_reciprocal_rank_absent():
    assert reciprocal_rank(["a", "b"], "z") == 0.0
