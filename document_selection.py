MIN_RELEVANCE_SCORE = 0.08


def select_best_source(scored_hits, max_results):
    relevant_hits = [
        (score, hit)
        for score, hit in scored_hits
        if score >= MIN_RELEVANCE_SCORE
    ]
    if not relevant_hits:
        return []

    source_scores = {}
    for score, hit in relevant_hits:
        source_scores.setdefault(hit[1], []).append(score)

    best_source = max(
        source_scores,
        key=lambda source: (
            max(source_scores[source]),
            sum(sorted(source_scores[source], reverse=True)[:3]),
        ),
    )
    return [
        hit
        for _, hit in relevant_hits
        if hit[1] == best_source
    ][:max_results]
