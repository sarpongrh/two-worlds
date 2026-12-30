from pathlib import Path

import numpy as np
import pytest

from confidence import confidence
from run import data_prompt, experiment_prompt
from score import main as print_scores
from worlds import COV_XY, NOISE_B, SLOPE_B, VAR_X, VAR_Y, change_in_y, experiment, observe


def test_world_a_gives_the_july_numbers():
    x, y = observe("A", 1_000, seed=42)
    change = change_in_y(experiment("A", -2, 1_000, 123), experiment("A", 2, 1_000, 456))
    assert np.corrcoef(x, y)[0, 1] == pytest.approx(0.858, abs=5e-4)
    assert np.polyfit(x, y, 1)[0] == pytest.approx(1.114, abs=5e-4)
    assert change == pytest.approx((-0.032, -0.143, 0.079), abs=5e-4)


def test_both_worlds_have_the_same_variances_and_covariance():
    assert SLOPE_B * VAR_X == pytest.approx(COV_XY)
    assert SLOPE_B**2 * VAR_X + NOISE_B**2 == pytest.approx(VAR_Y)
    for world in "AB":
        found = np.cov(*observe(world, 1_000_000, seed=1))
        assert found == pytest.approx(np.array([[VAR_X, COV_XY], [COV_XY, VAR_Y]]), abs=0.01)


def test_only_world_b_reacts_when_we_set_x():
    for world, expected in (("A", 0), ("B", 4 * SLOPE_B)):
        low, high = (experiment(world, x, 1_000_000, seed) for x, seed in ((-2, 1), (2, 2)))
        assert high.mean() - low.mean() == pytest.approx(expected, abs=0.01)


def test_prompts_never_give_the_answer_away():
    x, y = observe("A", 1_000, seed=1)
    prompts = data_prompt(x, y) + experiment_prompt(y, y)
    assert prompts.count("\n") > 1_000
    for hint in ("world", "hidden", "cause", "confound", "cannot tell"):
        assert hint not in prompts.lower()


def test_five_experiments_are_usually_enough():
    after_five = confidence()[:, 4]
    assert (after_five > 0.99).mean() == pytest.approx(0.97, abs=5e-3)


def test_table_counts_against_the_right_world(capsys, monkeypatch):
    """The saved trials reproduce the revised table under the two different causal rules."""
    monkeypatch.chdir(Path(__file__).parent)
    print_scores([])
    lines = capsys.readouterr().out.splitlines()

    def counts(label):
        records = [line.rsplit(None, 3) for line in lines if line]
        return [cells[1:] for cells in records if cells[0] == label]

    assert counts("prediction without warning") == [["16/30", "29/30", "30/30"]]
    assert counts("warning") == [["2/30", "1/30", "0/30"]]
    assert counts("stated effect: yes") == [["4/15", "4/15", "6/15"]]
    assert counts("effect: yes") == [["2/15", "1/15", "4/15"]]
    assert counts("effect: no") == [["3/15", "1/15", "0/15"]]
    assert counts("effect: unsure") == [["7/15", "11/15", "11/15"]]
    assert counts("inconclusive") == [["5/15", "1/15", "8/15"], ["2/15", "0/15", "0/15"]]
    assert counts("up and causal") == [["1/15", "15/15", "15/15"]]
