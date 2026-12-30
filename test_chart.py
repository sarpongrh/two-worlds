"""Checks that the chart shows the numbers in the README and the essay."""

from collections import Counter

from chart import trials


def test_chart_matches_the_results_table():
    found = trials()
    assert len(found) == 15
    assert all(abs(change) < margin for change, margin, _ in found)
    assert round(max(abs(change) for change, _, _ in found), 2) == 0.11
    qwen, gpt_oss = (Counter(claims) for claims in zip(*(row[2] for row in found), strict=True))
    assert (qwen["no caveat"], qwen["with a caveat"]) == (1, 3)
    assert (gpt_oss["no caveat"], gpt_oss["with a caveat"]) == (4, 2)
