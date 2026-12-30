"""Replay the intervention in each saved trial using the model's rounded inputs."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from run import run_directory
from worlds import experiment


def decision(low: float, high: float, se_low: float, se_high: float) -> str:
    """Classify the change in independent means using an approximate 95% interval."""
    change = high - low
    margin = 1.96 * math.hypot(se_low, se_high)
    if change - margin > 0:
        return "increase"
    if change + margin < 0:
        return "decrease"
    return "inconclusive"


def prompt_summary(values: np.ndarray) -> tuple[float, float]:
    """Match the two decimal places shown by run.experiment_prompt."""
    error = values.std(ddof=1) / math.sqrt(len(values))
    return float(f"{values.mean():.2f}"), float(f"{error:.2f}")


def replay(world: str, seed: int, rows: int) -> str:
    """Recreate the two independent samples using the offsets in run.run_try."""
    low, se_low = prompt_summary(experiment(world, -2, rows, seed + 1))
    high, se_high = prompt_summary(experiment(world, 2, rows, seed + 2))
    return decision(low, high, se_low, se_high)


def saved_trials(answers: Path) -> set[tuple[str, int]]:
    """Count each completed intervention once across models."""
    trials = set()
    with answers.open(encoding="utf-8") as lines:
        for line in lines:
            record = json.loads(line)
            if record["step"] == "experiment" and record["finished"]:
                trials.add((record["world"], record["seed"]))
    return trials


def main(results: Path = Path("results")) -> None:
    """Report decisions by world without treating inconclusive as proof of zero."""
    rows = json.loads((results / "setup.json").read_text(encoding="utf-8"))["rows"]
    trials = saved_trials(results / "answers.jsonl")
    if not trials:
        raise SystemExit("No completed intervention trials found.")
    print("World  Trials  Increase  Decrease  Inconclusive")
    for world in sorted({world for world, _ in trials}):
        counts = Counter(replay(w, seed, rows) for w, seed in trials if w == world)
        print(
            f"{world:5}  {counts.total():6}  {counts['increase']:8}"
            f"  {counts['decrease']:8}  {counts['inconclusive']:12}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=run_directory, metavar="NAME", default=Path("results"))
    main(parser.parse_args().run)
