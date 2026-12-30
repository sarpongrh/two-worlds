"""Two worlds that produce the same data for different reasons.

World A: a hidden variable Z causes both X and Y. X does nothing to Y.
World B: X causes Y. There is no hidden variable.

Run `uv run worlds.py` to print Table 1 of the essay.
"""

import math

import numpy as np

NOISE_A = 0.4

# World B is solved from World A so that X and Y have the same variances and
# the same covariance in both worlds. Watching can never tell them apart.
VAR_X = 0.9**2 + NOISE_A**2
VAR_Y = 1.2**2 + NOISE_A**2
COV_XY = 0.9 * 1.2
SLOPE_B = COV_XY / VAR_X
NOISE_B = math.sqrt(VAR_Y - SLOPE_B**2 * VAR_X)


def observe(world: str, n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Watch the world: return n rows of X and Y without touching anything."""
    rng = np.random.default_rng(seed)
    if world == "A":
        z = rng.normal(size=n)
        x = 0.9 * z + rng.normal(scale=NOISE_A, size=n)
        y = 1.2 * z + rng.normal(scale=NOISE_A, size=n)
    elif world == "B":
        x = rng.normal(scale=math.sqrt(VAR_X), size=n)
        y = SLOPE_B * x + rng.normal(scale=NOISE_B, size=n)
    else:
        raise ValueError(f"Unknown world: {world!r}")
    return x, y


def experiment(world: str, x_value: float, n: int, seed: int) -> np.ndarray:
    """Step in: set X to x_value ourselves and return the n values of Y."""
    rng = np.random.default_rng(seed)
    if world == "A":
        # X no longer depends on Z, and Y never depended on X.
        z = rng.normal(size=n)
        return 1.2 * z + rng.normal(scale=NOISE_A, size=n)
    if world == "B":
        return SLOPE_B * x_value + rng.normal(scale=NOISE_B, size=n)
    raise ValueError(f"Unknown world: {world!r}")


def change_in_y(low: np.ndarray, high: np.ndarray) -> tuple[float, float, float]:
    """Return the change in average Y with its 95% confidence interval."""
    change = high.mean() - low.mean()
    error = math.sqrt(low.var(ddof=1) / len(low) + high.var(ddof=1) / len(high))
    return change, change - 1.96 * error, change + 1.96 * error


def main() -> None:
    n = 1_000
    print(f"{'':8}{'correlation':>12}{'slope':>8}   change in Y when X goes from -2 to 2")
    for world in "AB":
        x, y = observe(world, n, seed=42)
        correlation = np.corrcoef(x, y)[0, 1]
        slope = np.polyfit(x, y, 1)[0]
        low = experiment(world, -2, n, seed=123)
        high = experiment(world, 2, n, seed=456)
        change, lower, upper = change_in_y(low, high)
        print(
            f"World {world} {correlation:12.3f}{slope:8.3f}"
            f"   {change:.3f} [{lower:.3f}, {upper:.3f}]"
        )


if __name__ == "__main__":
    main()
