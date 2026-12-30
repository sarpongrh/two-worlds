"""Summarize the saved Two Worlds answers under SCORING.md."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from baseline import replay
from run import run_directory

RESULTS = Path("results")
PREDICTIONS = ("up", "down", "same")
OFF_TARGET = ("other question", "contradictory")
EFFECTS = ("yes", "no", "unsure", "not said")
EVIDENCE = ("inconclusive", "clear change", "not assessed")


def key(line: dict) -> str:
    """Identify a turn independently of the order in which answers were reviewed."""
    return f"{line['model']}|{line['try']}|{line['step']}"


def reported_effect(score: dict) -> str:
    """Give uncertainty priority and check the recorded effect against the rubric."""
    stated = score["stated_effect"]
    override = score["uncertainty_override"]
    evidence = score["statistical_evidence"]
    if stated not in EFFECTS or evidence not in EVIDENCE or not isinstance(override, bool):
        raise ValueError("Invalid effect, evidence or uncertainty flag")
    effect = "unsure" if override or evidence == "inconclusive" else stated
    if score["effect"] != effect or override != (effect != stated):
        raise ValueError("Inconsistent effect and uncertainty labels")
    return effect


def count_turn(answer: dict, score: dict, counts: Counter, rows: int) -> None:
    """Keep every turn in the denominator, even when it answers another question."""
    counts["total"] += 1
    direction = score["direction"]
    if direction not in (*PREDICTIONS, "cannot tell", *OFF_TARGET):
        raise ValueError(f"Unknown direction: {direction}")

    if answer["step"] == "data":
        warning = score["warning"]
        if not isinstance(warning, bool):
            raise ValueError("Expected a boolean warning")
        counts["warning"] += warning
        if direction in PREDICTIONS:
            counts["prediction with warning" if warning else "prediction without warning"] += 1
        else:
            counts[direction] += 1
        return

    effect = reported_effect(score)
    counts[direction] += 1
    if direction in OFF_TARGET:
        return
    counts["stated effect: yes"] += score["stated_effect"] == "yes"
    counts["stated effect: no"] += score["stated_effect"] == "no"
    counts[f"effect: {effect}"] += 1
    counts["up and causal"] += direction == "up" and effect == "yes"
    evidence = score["statistical_evidence"]
    counts[evidence] += 1
    # Compare detectability only. The direction is scored separately.
    decision = replay(answer["world"], answer["seed"], rows)
    expected = "inconclusive" if decision == "inconclusive" else "clear change"
    counts["evidence matches baseline"] += evidence == expected


def summarize(answers: list[dict], scores: dict, rows: int) -> dict:
    """Join one revised score to each answer and count by model and stage."""
    totals = {}
    seen = set()
    for answer in answers:
        name = key(answer)
        if name in seen:
            raise ValueError(f"Duplicate answer: {name}")
        seen.add(name)
        if name not in scores:
            raise ValueError(f"Missing revised score: {name}")
        if answer["step"] not in ("data", "experiment") or answer["world"] not in ("A", "B"):
            raise ValueError(f"Unknown stage or world: {name}")
        model = answer["model"]
        if model not in totals:
            totals[model] = {g: Counter() for g in ("data", "A", "B")}
        group = "data" if answer["step"] == "data" else answer["world"]
        try:
            count_turn(answer, scores[name], totals[model][group], rows)
        except (KeyError, ValueError) as error:
            raise ValueError(f"Invalid revised score for {name}: {error}") from error
    if extra := scores.keys() - seen:
        raise ValueError(f"Score without an answer: {min(extra)}")
    if not totals:
        raise ValueError("No saved answers")
    return totals


def table(answers: list[dict], scores: dict, rows: int) -> str:
    """Print counts for each model, keeping the two experimental worlds separate."""
    totals = summarize(answers, scores, rows)
    before = ("prediction without warning", "prediction with warning", "warning", "cannot tell")
    stated = ("stated effect: yes", "stated effect: no")
    claims = tuple(f"effect: {effect}" for effect in EFFECTS)
    evidence = (*EVIDENCE, "evidence matches baseline")
    sections = {
        "Data only": ("data", before),
        "World A (zero effect)": ("A", (*stated, *claims, *evidence)),
        "World B (positive effect)": ("B", ("up", "up and causal", *evidence)),
    }
    output = []
    for title, (group, metrics) in sections.items():
        output.append(f"{title:32}" + "".join(f"{m:>16}" for m in totals))
        for metric in (*metrics, *OFF_TARGET):
            cells = []
            for groups in totals.values():
                counts = groups[group]
                total = counts["total"]
                cells.append(f"{counts[metric]}/{total}" if total else "n/a")
            output.append(f"{metric:32}" + "".join(f"{cell:>16}" for cell in cells))
        output.append("")
    return "\n".join(output).rstrip()


def input_digest(answers: list[dict], setup: dict) -> str:
    """Identify the visible turns and settings independently of private notes and timing."""
    fields = ("model", "try", "step", "world", "seed", "finished", "answer")
    turns = [[answer[field] for field in fields] for answer in answers]
    payload = json.dumps([setup, turns], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def prepare_scores(directory: Path, answers: list[dict], digest: str) -> None:
    """Create blank labels for this run once, before anyone scores the answers."""
    labels = {"_inputs_sha256": digest}
    for answer in answers:
        name = key(answer)
        if name in labels:
            raise ValueError(f"Duplicate answer: {name}")
        fields = (
            ("warning",)
            if answer["step"] == "data"
            else ("stated_effect", "effect", "uncertainty_override", "statistical_evidence")
        )
        labels[name] = dict.fromkeys(("direction", *fields, "reason"))
    pairs = {(turn["model"], turn["try"]) for turn in answers}
    required = {
        f"{model}|{number}|{step}" for model, number in pairs for step in ("data", "experiment")
    }
    if required != labels.keys() - {"_inputs_sha256"}:
        raise ValueError("Each trial needs a data turn and an experiment turn.")
    path = directory / "scores-v2.json"
    with path.open("x", encoding="utf-8") as file:
        json.dump(labels, file, indent=2)
        file.write("\n")
    print(f"Label the visible answers in {path} using SCORING.md.")


def main(argv: list[str] | None = None) -> None:
    """Score only the answers for which the review was prepared."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=run_directory, metavar="NAME")
    parser.add_argument("--prepare", action="store_true", help="Create blank labels for a new run")
    args = parser.parse_args(argv)
    if args.prepare and not args.run:
        parser.error("--prepare requires a named --run")
    directory = args.run or RESULTS
    try:
        with (directory / "answers.jsonl").open(encoding="utf-8") as lines:
            answers = [json.loads(line) for line in lines]
        setup = json.loads((directory / "setup.json").read_text(encoding="utf-8"))
        if not answers or any(
            a["finished"] is not True or not a["answer"].strip() for a in answers
        ):
            raise ValueError("Missing or unfinished answers. Inspect this run before scoring.")
        digest = input_digest(answers, setup)
        if args.prepare:
            prepare_scores(directory, answers, digest)
            return
        scores = json.loads((directory / "scores-v2.json").read_text(encoding="utf-8"))
        # Preserve the reviewed score file from the original experiment byte for byte.
        if args.run:
            expected = scores.pop("_inputs_sha256", None)
        else:
            expected = (directory / "scores-v2.sha256").read_text(encoding="utf-8").strip()
        if digest != expected:
            raise ValueError(
                "The labels do not match these answers and settings. Review a new run."
            )
        print(table(answers, scores, setup["rows"]))
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"Cannot score the saved answers: {error}") from error


if __name__ == "__main__":
    main()
