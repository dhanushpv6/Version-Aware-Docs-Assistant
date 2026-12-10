from eval.metrics import mean, recall_at_k, reciprocal_rank


def test_recall_and_mrr():
    assert recall_at_k({"a", "b"}, ["a", "x", "b"], 3) == 1.0
    assert recall_at_k({"a", "b"}, ["a", "x", "b"], 2) == 0.5
    assert recall_at_k(set(), ["a"], 3) == 0.0
    assert reciprocal_rank({"b"}, ["a", "b"]) == 0.5
    assert reciprocal_rank({"z"}, ["a", "b"]) == 0.0


def test_mean_handles_empty():
    assert mean([]) == 0.0 and mean([1.0, 3.0]) == 2.0
