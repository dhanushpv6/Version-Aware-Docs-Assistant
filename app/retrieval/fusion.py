"""Reciprocal rank fusion."""


def reciprocal_rank_fusion(rankings: list[list], k: int = 60) -> list[tuple]:
    """Merge ranked id lists. Returns (id, score) pairs, best first.

    Ties keep the order in which ids were first seen, so results are deterministic.
    """
    scores: dict = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: -pair[1])
