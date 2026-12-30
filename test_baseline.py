"""Checks for the intervention baseline using examples and the original seeds."""

import json
from collections import Counter

import pytest

from baseline import decision, prompt_summary, replay, saved_trials
from run import experiment_prompt
from worlds import change_in_y, experiment


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        (0.0, 0.50, "increase"),
        (0.50, 0.0, "decrease"),
        (0.0, 0.49, "inconclusive"),
        (0.49, 0.0, "inconclusive"),
        (0.0, 0.0, "inconclusive"),
    ],
)
def test_decision_at_and_around_zero(low, high, expected):
    """The margin is 0.49 and either endpoint touching zero is inconclusive."""
    assert decision(low, high, 0.15, 0.20) == expected


def test_trial_15_is_inconclusive():
    """A difference of 0.11 falls just inside the combined margin of error."""
    assert decision(-0.06, 0.05, 0.04, 0.04) == "inconclusive"


def test_replay_matches_the_rounded_prompt():
    """The baseline sees the means and standard errors shown to the models."""
    low = experiment("A", -2, 1000, 151)
    high = experiment("A", 2, 1000, 152)
    prompt = experiment_prompt(low, high)
    for x, values in [(-2, low), (2, high)]:
        mean, error = prompt_summary(values)
        assert f"at {x}: {mean:.2f} (standard error {error:.2f})" in prompt
    assert prompt_summary(low) == (-0.06, 0.04)
    assert prompt_summary(high) == (0.05, 0.04)


def test_replay_uses_rounded_inputs_when_precision_changes_the_decision():
    """A separate seed exposes accidental use of the raw samples in the decision."""
    low = experiment("A", -2, 1000, 1451)
    high = experiment("A", 2, 1000, 1452)
    _, _, upper = change_in_y(low, high)
    assert upper < 0
    assert replay("A", 1450, 1000) == "inconclusive"


def test_saved_trials_count_each_completed_intervention_once(tmp_path):
    """Duplicate model rows, observations and incomplete turns do not inflate counts."""
    records = [
        {"model": "a", "world": "A", "seed": 10, "step": "experiment", "finished": True},
        {"model": "b", "world": "A", "seed": 10, "step": "experiment", "finished": True},
        {"model": "b", "world": "B", "seed": 20, "step": "data", "finished": True},
        {"model": "a", "world": "B", "seed": 20, "step": "experiment", "finished": False},
    ]
    answers = tmp_path / "answers.jsonl"
    answers.write_text("\n".join(map(json.dumps, records)), encoding="utf-8")
    assert saved_trials(answers) == {("A", 10)}


def test_original_30_trials_reproduce_the_baseline():
    """These counts describe the original seeds only."""
    counts = Counter()
    for number in range(1, 31):
        world = "A" if number % 2 else "B"
        counts[world, replay(world, 10 * number, 1000)] += 1
    assert counts == {("A", "inconclusive"): 15, ("B", "increase"): 15}
