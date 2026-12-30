"""How fast experiments tell the two worlds apart. These are the numbers behind Figure 2.

We start 50/50 between the worlds and know the rules of both. Each experiment
sets X to 2 or -2, reads one value of Y and updates our confidence.
Only watching never helps: both worlds give any row of X and Y the same probability.

    uv run confidence.py
"""

import numpy as np

from worlds import NOISE_B, SLOPE_B, VAR_Y


def log_density(y: np.ndarray, mean: np.ndarray | float, variance: float) -> np.ndarray:
    return -0.5 * np.log(2 * np.pi * variance) - (y - mean) ** 2 / (2 * variance)


def confidence(experiments: int = 10, runs: int = 4_000, seed: int = 2026) -> np.ndarray:
    """Return our confidence in the true world: one row per run, one column per experiment."""
    rng = np.random.default_rng(seed)
    x = np.where(np.arange(experiments) % 2 == 0, 2.0, -2.0)
    results = []
    for truth in "AB":
        noise = rng.normal(size=(runs, experiments))
        y = np.sqrt(VAR_Y) * noise if truth == "A" else SLOPE_B * x + NOISE_B * noise
        evidence_a = log_density(y, 0, VAR_Y) - log_density(y, SLOPE_B * x, NOISE_B**2)
        evidence = np.cumsum(evidence_a if truth == "A" else -evidence_a, axis=1)
        results.append(1 / (1 + np.exp(-np.clip(evidence, -700, 700))))
    return np.vstack(results)


def main() -> None:
    result = confidence()
    print("Experiments   5%    median   95%    runs more than 99% sure")
    for number, column in enumerate(result.T, start=1):
        low, middle, high = np.percentile(column, [5, 50, 95])
        print(f"{number:11}{low:7.1%}{middle:8.1%}{high:8.1%}{(column > 0.99).mean():12.0%}")


if __name__ == "__main__":
    main()
