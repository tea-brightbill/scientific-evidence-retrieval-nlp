# Exploratory supplement · The recalibration tradeoff

[Read the four-page PDF](Recalibration.pdf) · [Open the offline report](Recalibration.html) · [View paired transitions](01_transitions.png)

This question arose during independent review **after the development results were examined**. Its scope is a paired comparison of two already exported probability triplets. The registered decision continues to use the calibrated triplet. No alternative method, new cutoff, new training data or benchmark-dependent model choice was introduced.

## What is held fixed?

The 300 reference claims, hybrid top five, winning candidate, sentence order and all acceptable rationale sets are identical. Each rule chooses the largest probability, resolving ties in SUPPORT, CONTRADICT, NEI order. It emits one signed paper or none for NEI. Withholding occurs only in the separate calibrated selective analysis. Both rules were scored against the same limited benchmark annotations. An unmarked paper may still be scientifically relevant.

| File | Contents |
|---|---|
| [decisions.csv](decisions.csv) | Per-claim SciFact reference label, paired calls, candidate ID, selected zero-based indices, completeness flag, signed successes, maximum calibrated probability. A candidate exists even when the rule emits no paper. |
| [confusion.csv](confusion.csv) · [classes.csv](classes.csv) | Reference rows by predicted column, precision, recall and F1. Each class is weighted equally for macro F1. |
| [transitions.csv](transitions.csv) · [changes.csv](changes.csv) | Within each reference class, raw rows by calibrated columns. The ALL block aggregates the same claims. Wrong switch means incorrect under both with different predicted labels. The five correctness categories partition claims. Directional counts overlap them. |
| [performance.csv](performance.csv) · [upstream.csv](upstream.csv) | Overall label accuracy, macro F1, summed multiclass Brier, natural log loss, signed output counts and agreement with AllenAI's abstract label-plus-rationale scorer. |
| [paired_intervals.csv](paired_intervals.csv) · [paired_draws.csv](paired_draws.csv) | Calibrated minus raw on a fraction scale. Draw index starts at zero and matches the row in the original group weight matrix. |
| [selective_by_class.csv](selective_by_class.csv) | Fixed nominal policy × reference. S, C and NEI prediction counts among retained cases are given under their full label names. Recall among accepted equals correct / accepted. Correct per eligible equals correct / original class. Joint is blank for NEI. |
| [context.csv](context.csv) | Depth-five paired counts from stored recall fractions, losses after retrieval, and decision boundaries in original logit units. |

## Interpreting the denominators

Label accuracy credits the right state over all 300. Complete success credits the right signed paper and **any one complete acceptable set** within the first three selected indices, divided by the 188 positive claims. Official precision divides complete returns by the number of signed predictions. Official recall divides them by the 209 annotated paper pairs. Joint F1 equals twice the complete count divided by the sum of those two denominators. Strict accuracy adds correctly assigned NEI to complete successes and divides by 300. These quantities can move in different directions.

The frozen gate and sign maps are in [calibration.json](../results/calibration.json). In the supplement, G is the selected gate logit and H the support logit. The calibrated sign tie occurs at −0.69553 on the H scale. A signed return requires the transformed G to reach −ln(max(q,1−q)), where q is the conditional support probability. The lowest possible G boundary approaches 0.79291 as one sign becomes certain. When signs are equally likely it reaches 1.66362. A favorable change in a proper score does not ensure more correct maximum-probability labels within each class.

## Verification

[Python](../code/08_recalibration.py) uses the frozen probability triplets, verifies the fitted maps, and applies the original multiplicities to count vectors. [R](../code/check_recalibration.R) reads the original JSON and compressed NumPy arrays directly, reselects the winning stored candidate, reconstructs probabilities using odds and expands each draw into repeated case indices. It checks tables, individual paired differences and type-7 percentile bounds. [The original scorer wrapper](../code/check_recalibration_scorer.py) uses two hash-pinned upstream modules and the original corpus locally. See [instructions](../docs/Reproduce.md) and [verification record](../evidence/recalibration.txt).

The original 247 within-development groups are resampled together in 2,000 saved draws. No replicate had a zero denominator. All intervals condition on the fitted rules, corpus and annotations. They omit refitting and annotation uncertainty. There is no multiplicity adjustment, prospective evaluation or claim of a universal calibration effect. See [source attribution](../docs/Sources.md) and [the registered protocol](../docs/Protocol.md).
