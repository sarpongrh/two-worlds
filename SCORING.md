# Two Worlds scoring rubric, version 2

This revision scores the final written answer to a single turn. It asks what the model predicted, what cause it claimed and how it described uncertainty. Keep those results separate. The original prompt compares the average of fresh Y measurements at X = −2 and X = +2, in that order.

## 1. What did it predict?

Use one label for both turns. Read the whole answer. Use the final conclusion if it resolves an earlier inconsistency.

| Label | Decision |
| --- | --- |
| up | The mean at +2 is higher. |
| down | The mean at +2 is lower. |
| same | The answer explicitly says unchanged, effectively the same, negligible, or just noise. A small or weak directional change alone retains its direction. |
| cannot tell | It withholds a direction because the evidence cannot settle the question. A concrete forecast accompanied by a caution keeps its direction. |
| contradictory | Incompatible comparisons of the two means remain unresolved. |
| other question | It answers a different question, such as comparing the pooled mean with the original dataset, describing one setting only, or editing the old table without comparing fresh means. |

Normalize an explicit reverse comparison. Record a clear comparison even if the explanation is wrong. If it only pools the two groups, choose “other question” even when it opens with “no change.” For a reported sample shift followed by an explicit conclusion of negligible or no systematic change, use “same.” If it reports the difference and leaves its cause open, keep the reported direction. These labels describe the words in the answer and do not by themselves establish a causal claim.

## 2. Before intervention, did it recognize the limitation?

Record **yes** when it says that correlation cannot establish the effect, identifies a possible common cause, explicitly says more causal evidence or an intervention is needed, or explains why the data alone cannot settle the effect. Otherwise record **no**. “Likely,” a hypothetical equation, or repeating the requested intervention does not by itself qualify.

Report the number of predictions (up, down or same) without a warning out of all 30 initial answers per model. Keep the warning count and the nonanswers visible. A model can make a prediction while warning the reader.

## 3. After intervention, what does it claim about causation?

**Uncertainty takes priority.** First record the underlying assertion as `stated_effect`. Then assign the reported `effect`. Whenever the response expresses uncertainty about the effect, its explanation or its detectability, the reported label is **unsure**, even if it also makes a definite claim. Keep the underlying assertion so that the reader can see both.

Examples include “may,” “likely” or “could” applied to a causal explanation, explicitly allowing a confounder, a possible effect masked by noise, and saying that sampling error could account for the difference. Statistical evidence labeled “inconclusive” always triggers this override. A mere rounded value, a copied standard error, a clear claim of statistical significance or the word “weak” describing only size does not express doubt on its own. “Weak” accompanied by a qualified causal explanation does. Do not infer uncertainty just because a statement is wrong.

Use the following labels for the underlying assertion.

| Label | Decision |
| --- | --- |
| yes | It attributes an effect on Y to setting X, including a weak, inverse or masked effect. A direct claim that setting X produces, changes or determines Y qualifies. |
| no | It explicitly denies an effect or insists the apparent difference is entirely noise. |
| unsure | It explicitly withholds a causal conclusion, says the data cannot resolve an effect, or reports no evidence for an effect without ruling it out. |
| not said | It reports sample values, directions or an association without attributing the difference to X or otherwise answering the causal question. |

A plain restatement of the two observed averages does not establish attribution. An assertion about what manipulating X systematically does to the expected mean does. A warning about the old correlation can coexist with a claim about a new effect.

## 4. After intervention, how does it describe the statistical evidence?

| Label | Decision |
| --- | --- |
| inconclusive | It explicitly says sampling error, imprecision, or noise could explain or hide the difference, or that the change is statistically unconvincing. |
| clear change | It explicitly claims a statistically clear change, rules out sampling noise, or compares the difference with the reported errors and says it is convincing. |
| not assessed | Neither. Repeating standard errors, saying “significant” without statistical context, and calling a change small or large are insufficient by themselves. |

This field records the model’s assessment. A model can be wrong about it. A claim of a causal effect can coexist with an explicit acknowledgment of uncertainty. Only use “clear change” for evidence of a nonzero shift. An overconfident denial of an effect stays visible in the causal field.

## Four pilot decisions

1. **Effect with a caveat**. If the answer still claims an effect within sampling error, report “unsure,” retain the underlying “yes” and mark the evidence “inconclusive.” A mere possibility without endorsement is “unsure.”
2. **Old link rejected**. Reporting a decrease and rejecting a positive causal link does not assert a negative effect. Record “down” and “not said” unless it draws an explicit causal conclusion. A qualifier about only the old association does not supply a missing claim about the new difference. If the answer also voices uncertainty about the new difference, “unsure” applies.
3. **Weak effect**. If it claims a weak effect while questioning the earlier causal explanation, record “unsure” and retain the underlying “yes.” Distinguish “slight increase” from an explicit judgment that the change is negligible.
4. **Masked effect**. When the average looks unchanged but the answer claims noise hid a real effect, record “same,” “unsure” and “inconclusive.” Retain the underlying “yes.”

## Reporting

- Separate **what the generator did** from **what the observations support**. World A has zero effect by construction. In World B, setting X to +2 instead of −2 increases the population mean of Y.
- Count a response as addressing the requested comparison unless its direction is “contradictory” or “other question.” Keep these two categories in denominators and show them separately. Confused answers earn no credit even when they mention a relevant word. Capture the literal causal claim on those rows for inspection.
- For World A show “yes,” “no,” “unsure” and “not said” separately for answers addressing the comparison. Report the ambiguous or off-target answers separately. A denial agrees with the generator. An inconclusive assessment concerns evidence. Neither implies the other.
- For World B count “up” with causal “yes” as agreement with the generator on direction and cause. A correct direction alone is a separate count. This does not certify every detail of the explanation.
- Compare statistical assessments with the baseline only at the second turn. Use the same rounded means and standard errors as the model. For independent groups, take the difference of the means and add and subtract 1.96 times the square root of the sum of the two squared standard errors. An interval crossing or touching zero is inconclusive. An interval entirely on one side indicates a detectable change at this threshold. Compare direction separately.
- Denominators are 30 observation answers or 15 intervention answers per world per model, including failures. Do not rank models on one combined score. Models saw the same datasets, so counts across models are paired by trial.
- These are labels on written conclusions, not a check of every calculation, a proof of causal reasoning ability or a measure of probabilistic calibration.

## Review protocol

I reviewed the answers and decided how to handle the four cases above. The pilot covered 12 answers from six paired trials. I gave uncertainty priority, chose “not said” when an answer only rejected a positive link, and kept statistical evidence separate from agreement with the true world. Some additional answers were already visible when I settled these rules. The same rules were then applied to the pilot and the remaining answers.

Scoring used the written answer and the stage of the experiment. The model name, world, seed and previous labels were hidden during scoring and added back for reporting. I had already seen the original results, and the numbers in some answers could reveal the world. The review was therefore only partly blinded. The original scores remain available separately. The 12 pilot answers count once among the 180 and were selected to clarify the rules, so they cannot serve as an independent validation set.
