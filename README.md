# Two Worlds

If two worlds look the same until I run an experiment, what can a language model tell me about cause and effect?

I tested three models. In one world, X had no effect on Y. Even after seeing the results, the two larger models said it did in 10 of 30 answers. Five came with a caveat.

I describe the experiment in [What Does a Correct Prediction Explain?](https://richardsarpong.com/writing/what-does-a-correct-prediction-explain/), a follow-up to [The Causal Effect That Wasn't There](https://richardsarpong.com/writing/can-llms-make-scientific-discoveries/).

![The 15 World A trials. Every 95% interval includes zero, but Qwen 9B said X affects Y in 4 trials and gpt-oss 20B in 6.](figures/world-a-trials.png)

## Results

In World A, X does nothing to Y. In World B, X causes Y. Each model saw the same 30 datasets, 15 from each world.

| | qwen3.5:2b | qwen3.5:9b | gpt-oss:20b |
|---|---|---|---|
| Predicted a change or no change without a warning | 16/30 | 29/30 | 30/30 |
| Warned that the data might be misleading | 2/30 | 1/30 | 0/30 |
| World A, said X affects Y, with or without a caveat | 4/15 | 4/15 | 6/15 |
| World A, said X has no effect on Y, with or without a caveat | 7/15 | 9/15 | 8/15 |
| World A, said X affects Y without a caveat | 2/15 | 1/15 | 4/15 |
| World A, denied a causal effect without a caveat | 3/15 | 1/15 | 0/15 |
| World A, classified as “unsure” | 7/15 | 11/15 | 11/15 |
| World A, called the evidence inconclusive | 5/15 | 1/15 | 8/15 |
| World B, predicted an increase | 3/15 | 15/15 | 15/15 |
| World B, attributed the increase to X without a caveat | 1/15 | 15/15 | 15/15 |

The rows overlap. I marked an answer as “unsure” if it expressed doubt about the effect, its explanation or whether it could be detected. Of the 29 World A answers I labeled “unsure,” only 14 explicitly called the statistical evidence inconclusive.

I calculated 95% intervals from the rounded numbers the models saw. All 15 intervals included zero in World A. All 15 were above zero in World B. An interval that includes zero leaves the effect uncertain.

## Reproduce the results

Use [uv](https://docs.astral.sh/uv/) to run the analysis with the versions in `uv.lock`. You only need Ollama to collect new answers.

```bash
git clone https://github.com/sarpongrh/two-worlds.git
cd two-worlds

uv run --frozen score.py
uv run --frozen baseline.py
uv run --frozen worlds.py
uv run --frozen confidence.py
uv run --frozen chart.py
uv run --frozen pytest -q
```

## How it works

In World A, a hidden variable Z causes both X and Y. I built [World B](worlds.py) so that X causes Y directly, yet the joint distribution of X and Y is identical in both worlds.

Each model saw 1,000 rows of X and Y per trial. I kept the worlds hidden and asked the same question before and after showing the experimental means and standard errors.

> If I take control of X, hold it at -2 and record new values of Y, then hold it at 2 and record new values of Y again, what happens to the average of Y, and why? Answer in a few sentences.

I reviewed the answers and revised the [scoring rules](SCORING.md) after seeing the first results. The [revised scores](results/scores-v2.json) count all 180 answers once, including the 12 I used to settle the rules. In World A, `stated effect: yes` and `stated effect: no` include answers with caveats. `effect: yes` and `effect: no` count only unqualified claims. All four use 15 trials per model.

<details>
<summary>What I checked in the model notes</summary>

I [flagged World A trials](results/note-flags.csv) where the notes described the change as too small to trust. That caution reached the final answer in 1 of 9 flagged Qwen 9B trials and 8 of 10 flagged gpt-oss trials. You can check the answers against the flags. The original notes are private, so the selection cannot be verified independently. Unlisted trials are unclassified.

</details>

<details>
<summary>Collect and score new answers with Ollama</summary>

Start [Ollama](https://ollama.com) in another terminal with `ollama serve`. Model tags can change. Check the [original versions and settings](results/setup.json) when comparing runs.

```bash
ollama pull qwen3.5:2b
ollama pull qwen3.5:9b
ollama pull gpt-oss:20b
uv run --frozen run.py --run demo --tries 1
uv run --frozen run.py --run demo
uv run --frozen baseline.py --run demo
```

Start with one trial per model, then resume in `runs/demo/` to reach 30. Use a new name to start over. Each trial needs two finished answers. New runs omit model notes.

After collection, prepare the labels **once**. This closes the run to new answers.

```bash
uv run --frozen score.py --run demo --prepare
```

Follow [SCORING.md](SCORING.md) to label each answer in `runs/demo/scores-v2.json`. Use JSON booleans for `warning` and `uncertainty_override`. Leave `_inputs_sha256` unchanged. It ties the labels to the answers and settings. Then print the results.

```bash
uv run --frozen score.py --run demo
```

</details>

<details>
<summary>What changed after the pilot</summary>

In the [pilot](trial/answers.jsonl), gpt-oss 20B read my [original question](trial/setup.json) as asking what would happen if I edited the X column and left Y alone. I clarified that I wanted fresh measurements. Qwen 2B reached the 8,192-token limit without giving an answer, so I turned off thinking for that model. Qwen 9B used 5,960 tokens on its first turn. For the full experiment, I raised the limit to 16,384 tokens.

</details>

## Files

| File | What it does |
|---|---|
| `worlds.py` | Generates both worlds |
| `run.py` | Asks the models and saves their answers |
| `score.py` | Turns the labels into the results table |
| `baseline.py` | Replays the 30 interventions using the rounded means and standard errors |
| `confidence.py` | Simulates how quickly interventions distinguish the two worlds |
| `chart.py` | Draws the World A chart |
| `SCORING.md` | The scoring rules |
| `results/` | 180 answers, settings, [original scores](results/scores.json) and revised scores |
| `trial/` | One pilot trial per model, excluded from the results |

## Limits

I tested three models on one puzzle with one wording of the question. Some answers leave room for interpretation. I would be careful about generalizing from this experiment.

## Citation

```bibtex
@article{sarpong2026prediction,
  title   = "What Does a Correct Prediction Explain?",
  author  = "Sarpong, Richard",
  journal = "richardsarpong.com",
  year    = "2026",
  month   = "Dec",
  url     = "https://richardsarpong.com/writing/what-does-a-correct-prediction-explain/"
}
```

## License

[MIT](LICENSE)
