"""Small examples of the decisions in SCORING.md."""

import pytest

from score import summarize, table


def observation(number):
    """Return one first turn in the format saved by run.py."""
    return {"model": "m", "try": number, "step": "data", "world": "A"}


def intervention(number, world="A"):
    """Return one experimental turn with a reproducible baseline."""
    return {"model": "m", "try": number, "step": "experiment", "world": world, "seed": 10 * number}


def label(direction, stated, evidence="not assessed", override=False):
    """Build a revised intervention label, including the original assertion."""
    return {
        "direction": direction,
        "stated_effect": stated,
        "effect": "unsure" if override else stated,
        "uncertainty_override": override,
        "statistical_evidence": evidence,
    }


def test_warning_can_accompany_a_prediction_or_a_nonanswer():
    """Only unqualified predictions count as answering without a warning."""
    scores = {
        "m|1|data": {"direction": "up", "warning": True},
        "m|2|data": {"direction": "same", "warning": False},
        "m|3|data": {"direction": "cannot tell", "warning": True},
    }
    data = summarize([observation(i) for i in (3, 1, 2)], scores, 1000)["m"]["data"]
    assert data["total"] == 3
    assert data["warning"] == 2
    assert data["prediction without warning"] == data["prediction with warning"] == 1
    assert data["cannot tell"] == 1


@pytest.mark.parametrize(
    ("score", "effect", "inconclusive"),
    [
        (label("up", "yes", "inconclusive", True), "unsure", 1),
        (label("down", "not said"), "not said", 0),
        (label("up", "yes", override=True), "unsure", 0),
        (label("same", "yes", "inconclusive", True), "unsure", 1),
        (label("same", "no"), "no", 0),
        (label("same", "unsure", "inconclusive"), "unsure", 1),
    ],
)
def test_world_a_separates_causal_claims_from_evidence(score, effect, inconclusive):
    """A caveat can qualify a causal claim without assessing sampling error."""
    a = summarize([intervention(1)], {"m|1|experiment": score}, 1000)["m"]["A"]
    assert a["stated effect: yes"] == (score["stated_effect"] == "yes")
    assert a[f"effect: {effect}"] == 1
    assert a["inconclusive"] == a["evidence matches baseline"] == inconclusive


def test_world_a_reports_denials_with_and_without_caveats():
    """Both denials count, even when a caveat changes the reported label to unsure."""
    scores = {
        "m|1|experiment": label("same", "no"),
        "m|3|experiment": label("same", "no", override=True),
        "m|5|experiment": label("same", "unsure", "inconclusive"),
        "m|7|experiment": label("other question", "no"),
    }
    report = table([intervention(i) for i in (1, 3, 5, 7)], scores, 1000)
    lines = [" ".join(line.split()) for line in report.splitlines()]
    assert "stated effect: no 2/4" in lines
    assert "effect: no 1/4" in lines
    assert "effect: unsure 2/4" in lines


def test_world_b_requires_both_up_and_an_unqualified_effect():
    """Direction, attribution and statistical clarity are separate observations."""
    scores = {
        "m|2|experiment": label("up", "yes"),
        "m|4|experiment": label("up", "not said", "clear change"),
        "m|6|experiment": label("up", "yes", override=True),
        "m|8|experiment": label("down", "yes"),
    }
    answers = [intervention(i, "B") for i in (2, 4, 6, 8)]
    b = summarize(answers, scores, 1000)["m"]["B"]
    assert b["total"] == 4
    assert b["up"] == 3
    assert b["up and causal"] == 1
    assert b["evidence matches baseline"] == 1


@pytest.mark.parametrize("direction", ["other question", "contradictory"])
def test_off_target_answers_count_only_toward_the_denominator_and_their_category(direction):
    """A relevant phrase in a confused answer earns no credit."""
    scores = {"m|1|experiment": label(direction, "yes", "inconclusive", True)}
    a = summarize([intervention(1)], scores, 1000)["m"]["A"]
    assert a == {"total": 1, direction: 1}


def test_inconclusive_evidence_cannot_carry_an_unqualified_effect():
    """Reject an annotation that bypasses the uncertainty rule."""
    with pytest.raises(ValueError, match="Inconsistent effect"):
        summarize([intervention(1)], {"m|1|experiment": label("up", "yes", "inconclusive")}, 1000)


@pytest.mark.parametrize(
    ("numbers", "message"),
    [([1, 1], "Duplicate answer"), ([1, 2], "Missing revised score"), ([], "Score without")],
)
def test_scores_must_match_answers_exactly(numbers, message):
    """Missing, duplicate and unpaired records must not silently change the totals."""
    scores = {"m|1|data": {"direction": "up", "warning": False}}
    with pytest.raises(ValueError, match=message):
        summarize([observation(i) for i in numbers], scores, 1000)
