"""Draw what the two larger models said about World A, where X does nothing to Y.

Run `uv run chart.py` to save figures/world-a-trials.png from the saved results.
"""

import json
import logging
import math
from pathlib import Path

import matplotlib.pyplot as plt

from baseline import prompt_summary
from worlds import experiment

MODELS = {"qwen3.5:9b": "Qwen 9B", "gpt-oss:20b": "gpt-oss 20B"}
INK, GRAY, RULE = "#1a1a1a", "#6e6e6e", "#e6e6e6"
BLUE = "#0155bf"  # the model said X affects Y
GREEN = "#0e9972"  # what happened when I set X myself
# The essay uses IBM Plex Sans. Without it, Matplotlib falls back to DejaVu Sans.
FONTS = ["IBM Plex Sans", "DejaVu Sans"]
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def trials(results: Path = Path("results")) -> list[tuple[float, float, list[str]]]:
    """Return the change, its margin and each model's claim for every World A trial."""
    scores = json.loads((results / "scores-v2.json").read_text(encoding="utf-8"))
    rows = json.loads((results / "setup.json").read_text(encoding="utf-8"))["rows"]
    found = []
    for number in range(29, 0, -2):  # odd tries use World A, as in run.run_try
        seed = 10 * number
        low, low_error = prompt_summary(experiment("A", -2, rows, seed + 1))
        high, high_error = prompt_summary(experiment("A", 2, rows, seed + 2))
        claims = []
        for model in MODELS:
            score = scores[f"{model}|{number}|experiment"]
            if score["stated_effect"] != "yes":
                claims.append("no claim")
            else:
                claims.append("no caveat" if score["effect"] == "yes" else "with a caveat")
        found.append((high - low, 1.96 * math.hypot(low_error, high_error), claims))
    # Rounding removes floating-point noise, so ties keep the order of the essay.
    return sorted(found, key=lambda trial: round(trial[0], 2))


def draw(path: Path = Path("figures/world-a-trials.png")) -> None:
    """Put the 15 intervals beside the claims the models made after seeing them."""
    plt.rcParams.update({"font.family": FONTS, "font.size": 12.5, "text.color": INK})
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(9.6, 5.6), gridspec_kw={"width_ratios": [2.05, 1], "wspace": 0.03}
    )
    for axis in (left, right):
        axis.spines[:].set_visible(False)
        axis.set(ylim=(-0.8, 14.8), yticks=[])
    left.spines["bottom"].set(visible=True, color="#c4c4c4")
    left.set_axisbelow(True)
    left.grid(axis="x", color=RULE)
    left.axvline(0, color=INK, lw=1.4, zorder=1)
    for row, (change, margin, claims) in enumerate(trials()):
        ends = [change - margin, change + margin]
        left.plot(ends, [row, row], color=GREEN, alpha=0.36, lw=3, solid_capstyle="round")
        left.plot(change, row, "o", ms=8, color=GREEN, mec="white", mew=1.2)
        for column, claim in enumerate(claims):
            if claim == "no claim":
                right.plot(column, row, "o", ms=4, color="#c4c4c4")
            else:
                fill = BLUE if claim == "no caveat" else "white"
                right.plot(column, row, "o", ms=10, mfc=fill, mec=BLUE, mew=2)
    left.set_xlim(-0.25, 0.25)
    left.set_xticks([-0.2, -0.1, 0, 0.1, 0.2], ["−0.2", "−0.1", "0", "0.1", "0.2"])
    left.tick_params(length=0, labelcolor=GRAY)
    left.set_xlabel("Change in average Y when X goes from −2 to 2", color=GRAY)
    left.text(-0.25, 15.1, "What the experiment showed", fontweight=600)
    right.set(xlim=(-0.6, 1.6), xticks=[])
    for column, name in enumerate(MODELS.values()):
        right.text(column, 15.1, name, ha="center", fontweight=600)
    right.text(0.5, -1.45, "Said X affects Y", ha="center", va="center", fontsize=11.5)
    for x, label, fill in ((-0.52, "no caveat", BLUE), (0.52, "with a caveat", "white")):
        right.plot(x, -2.55, "o", ms=9, mfc=fill, mec=BLUE, mew=2, clip_on=False)
        right.text(x + 0.13, -2.55, label, va="center", color=GRAY, fontsize=11.5)
    path.parent.mkdir(exist_ok=True)
    figure.savefig(path, dpi=190, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(figure)


if __name__ == "__main__":
    draw()
