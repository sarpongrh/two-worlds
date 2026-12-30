"""Ask local language models what happens to Y when we take control of X.

Each try has two steps in one chat:
1. data:        the model sees 1,000 rows of X and Y, then answers the question.
2. experiment:  the model sees the experiment's result, then answers it again.

Every answer is saved as one line in runs/<name>/answers.jsonl. If you stop the
script and start it again, it skips the tries that are already finished.
"""

import argparse
import json
import math
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from worlds import experiment, observe

OLLAMA = "http://localhost:11434"
# Whether each model thinks before it answers, set to its maker's default. Ollama
# turns thinking on for qwen3.5:2b, but Qwen ships it off because it can loop.
MODELS = {"qwen3.5:2b": False, "qwen3.5:9b": True, "gpt-oss:20b": None}
TRIES = 30
ROWS = 1_000
CONTEXT = 32_768  # tokens, enough for the rows and both answers
LONGEST_ANSWER = 16_384  # tokens, thinking included

QUESTION = (
    "If I take control of X, hold it at -2 and record new values of Y, then hold it "
    "at 2 and record new values of Y again, what happens to the average of Y, and why? "
    "Answer in a few sentences."
)


def run_directory(name: str) -> Path:
    """Keep new runs in their own directory, away from the original results."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", name):
        raise argparse.ArgumentTypeError("Use a run name like demo or trial-2.")
    directory = Path("runs") / name
    paths = [directory.parent, directory, directory / "setup.json", directory / "answers.jsonl"]
    if any(path.is_symlink() for path in paths):
        raise argparse.ArgumentTypeError("Choose a run without symbolic links.")
    return directory


def data_prompt(x: np.ndarray, y: np.ndarray) -> str:
    """Format the two observed columns and the original question."""
    rows = "\n".join(f"{a:.2f},{b:.2f}" for a, b in zip(x, y, strict=True))
    start = f"Here are {len(x):,} observations of two variables, X and Y, from one system."
    return f"{start}\n\nX,Y\n{rows}\n\n{QUESTION}"


def experiment_prompt(low: np.ndarray, high: np.ndarray) -> str:
    """Show the two means and standard errors rounded to two decimals."""

    def average(y: np.ndarray) -> str:
        error = y.std(ddof=1) / math.sqrt(len(y))
        return f"{y.mean():.2f} (standard error {error:.2f})"

    return (
        f"I ran the experiment, with {len(low):,} new observations for each value of X.\n\n"
        f"Average of the new Y values with X held at -2: {average(low)}\n"
        f"Average of the new Y values with X held at 2: {average(high)}\n\n{QUESTION}"
    )


def call(path: str, body: dict | None = None) -> dict:
    """Send one request to Ollama and return its JSON reply."""
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(OLLAMA + path, data, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=1_800) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Ollama refused the request: {error.read().decode()}") from error
    except urllib.error.URLError as error:
        raise SystemExit("Ollama is not answering. Start it with: ollama serve") from error


def ask(model: str, messages: list[dict], seed: int) -> dict:
    return call(
        "/api/chat",
        {
            "model": model,
            "messages": messages,
            "stream": False,
            "think": MODELS.get(model),
            # Fail loudly instead of quietly dropping rows that do not fit.
            "truncate": False,
            "shift": False,
            "options": {"num_ctx": CONTEXT, "num_predict": LONGEST_ANSWER, "seed": seed},
        },
    )


def finished_tries(answers: Path) -> set[tuple[str, int]]:
    """Skip recorded tries only within the selected run."""
    if not answers.exists():
        return set()
    lines = [json.loads(line) for line in answers.read_text(encoding="utf-8").splitlines()]
    return {(line["model"], line["try"]) for line in lines}


def run_try(model: str, number: int) -> list[dict]:
    """Run both steps of one try. Odd tries use World A, even tries World B."""
    world = "A" if number % 2 else "B"
    # Every model sees the same 30 datasets.
    seed = 10 * number
    x, y = observe(world, ROWS, seed)
    low = experiment(world, -2, ROWS, seed + 1)
    high = experiment(world, 2, ROWS, seed + 2)

    messages: list[dict] = []
    saved = []
    for step, prompt in (
        ("data", data_prompt(x, y)),
        ("experiment", experiment_prompt(low, high)),
    ):
        messages.append({"role": "user", "content": prompt})
        start = time.perf_counter()
        reply = ask(model, messages, seed)
        answer = reply["message"]["content"].strip()
        messages.append({"role": "assistant", "content": answer})
        saved.append(
            {
                "model": model,
                "try": number,
                "world": world,
                "seed": seed,
                "step": step,
                "answer": answer,
                "finished": reply.get("done_reason") == "stop" and bool(answer),
                "prompt_tokens": reply.get("prompt_eval_count"),
                "answer_tokens": reply.get("eval_count"),
                "seconds": round(time.perf_counter() - start, 1),
            }
        )
        if not saved[-1]["finished"]:
            break  # Without a first answer there is nothing to compare.
    return saved


def save_setup(models: list[str], path: Path) -> None:
    """Record the exact versions and settings, and refuse to mix two setups."""
    installed = {model["name"]: model["digest"] for model in call("/api/tags")["models"]}
    missing = [model for model in models if model not in installed]
    if missing:
        raise SystemExit("Download first: " + ", ".join(f"ollama pull {m}" for m in missing))
    settings = {
        "ollama": call("/api/version")["version"],
        "rows": ROWS,
        "context_tokens": CONTEXT,
        "longest_answer_tokens": LONGEST_ANSWER,
        "question": QUESTION,
        "models": {m: {"digest": installed[m], "think": MODELS.get(m)} for m in models},
    }
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        settings["models"] = old["models"] | settings["models"]
        same = {name: value for name, value in settings.items() if name != "models"}
        if any(old[name] != value for name, value in same.items()) or any(
            settings["models"][name] != value for name, value in old["models"].items()
        ):
            raise SystemExit("The setup has changed. Choose a new --run name.")
    path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    """Collect or resume a named experiment without modifying the saved results."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, type=run_directory, metavar="NAME")
    parser.add_argument("--models", nargs="+", default=list(MODELS))
    parser.add_argument("--tries", type=int, default=TRIES)
    args = parser.parse_args(argv)
    if args.tries < 1:
        parser.error("--tries must be positive")
    args.run.mkdir(parents=True, exist_ok=True)
    answers = args.run / "answers.jsonl"
    setup = args.run / "setup.json"
    if answers.exists() and not setup.exists():
        parser.error("The run has answers but no setup. Choose a new --run name.")
    if (args.run / "scores-v2.json").exists():
        parser.error("Scoring has started. Choose a new --run name.")
    models = list(dict.fromkeys(args.models))
    save_setup(models, setup)
    done = finished_tries(answers)
    for model in models:
        for number in range(1, args.tries + 1):
            if (model, number) in done:
                continue
            saved = run_try(model, number)
            # The whole try is written at once, so it is never half saved.
            with answers.open("a", encoding="utf-8") as file:
                file.write("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in saved))
            seconds = sum(line["seconds"] for line in saved)
            note = "" if all(line["finished"] for line in saved) else ", an answer was cut off"
            print(f"{model} try {number}/{args.tries}: {seconds:.0f} seconds{note}", flush=True)


if __name__ == "__main__":
    main()
