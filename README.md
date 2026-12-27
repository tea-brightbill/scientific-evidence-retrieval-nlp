# Scientific evidence retrieval and automated claim verification

**Study 07 · SciFact · Research portfolio v1.0**

The hybrid search returned an annotated paper for **173 of 188** eligible claims. The full system returned the correct paper, a complete rationale and the correct relationship for **67 of 188**. **106 of the 121 failures (87.6%)** occurred after retrieval of at least one annotated paper.

[Scientific report · PDF](report/Study.pdf) · [Offline HTML](report/Study.html) · [Interactive evidence atlas](explorer/index.html) · [Reproduce the study](docs/Reproduce.md)

![First failures among the 188 claims with evidence. Retrieval missed 15, sentence selection lost 20, candidate choice lost 24, an NEI decision lost 28 and the wrong sign lost 34. The remaining 67 succeeded.](figures/04_losses.png)

## Registered findings

| Outcome | Observed result |
|---|---|
| Mean annotated-document recall at five | BM25 86.3%, MiniLM 86.9%, hybrid 89.6% |
| Primary paired difference | Hybrid minus BM25 +3.30 percentage points. The grouped 95% interval from −0.43 to +7.20 **includes zero**. |
| Full rationale within three sentences per paper | 162/188 with supplied documents and 153/188 in the hybrid top five |
| Sign accuracy given annotated evidence | 68.4% across 209 signed pairs, compared with 66.0% for the majority sign |
| Official abstract label plus rationale | Precision 0.411, recall 0.321, F1 0.360 |
| Claim decision across 300 development claims | 58.7% accuracy and 0.487 macro F1. Requiring evidence for signed answers reduces agreement to 50.7%. |
| Confidence-based review | The nominal half-coverage rule retained 163/300 with 71.8% accuracy and withheld 137. Seven retained positives lacked an annotated paper in the five. |

At depth five, the hybrid improved recall relative to BM25 for 11 claims, tied for 174 and reduced it for three. The paired interval above remains the primary inference.

## Exploratory supplement · Recalibration

[Supplement PDF](exploratory/Recalibration.pdf) · [Offline HTML](exploratory/Recalibration.html) · [Tables and definitions](exploratory/README.md)

Independent review raised this question after the original results were available. With the same chosen papers and sentences, recalibration improved the Brier score and log loss. It changed 78 decisions but added only one correct label overall. **Correct contradictions fell from 22 to 6 of 64.** The calibrated rule remains primary.

![Transitions by reference class. In the contradiction panel, 13 of 22 previously correct contradictions became support, six stayed correct and three became NEI.](exploratory/01_transitions.png)

Complete signed matches fell from 79 to 67. The official F1 difference was −0.0169 (paired 95% interval −0.0667 to +0.0312). Strict accuracy rose from 48.7% to 50.7% because the rule correctly assigned 18 more NEI labels. The half-coverage rule kept 25 contradictions but recognized just one. These retrospective contrasts apply to this fixed system and annotation set.

## Reading the evidence

The [analysis plan](docs/Protocol.md) was hashed [locally](evidence/registration.json) after intake and before comparative fitting. The original training claims supply grouped internal predictions and thresholds. The 300 labeled development claims are the final retrospective benchmark. The original 300 test claims have no public reference annotations here. We left them unscored.

- **Retrieval** uses the fraction of annotated papers recovered for each eligible claim. A hit needs only one. Empty-evidence claims do not enter either denominator.
- **Localization** accepts any entire alternative within a paper. Selecting one piece of a multi-sentence rationale is insufficient.
- **Verification** separates annotated sign, cited-pair status, a three-state claim decision and signed document return. The single-paper pipeline can miss evidence even with the right sign.
- **Abstention** withholds a decision below a training-derived threshold. NEI is a benchmark label for a claim with no signed annotation. These actions have different meanings.
- **Uncertainty** comes from 2,000 paired component draws conditional on the fitted systems. The 104 claims without observed training links form a sensitivity analysis. No external validation is claimed.

## Audit locally

Download the repository and open the HTML files directly. GitHub file preview does not run the explorer. The release contains ranks for all 5,183 papers for every development claim and method, top-20 scores, alternative rationale sets, candidate sentence orderings, model decisions, training calibration inputs and bootstrap weights.

Run this command from the extracted repository root with NumPy available.

```console
python -B verify.py
```

The offline audit checks the release manifest, pins the original evidence and recomputes the exploratory results. Add `--full` to replay the original numerical audit. A separate full rerun requires the original SciFact archive and pinned MiniLM files. No account, API key, network service or GPU is needed for scoring after acquisition.

| Review path | Materials |
|---|---|
| Design and data | [Protocol](docs/Protocol.md) · [Sources and permissions](docs/Sources.md) · [SQLite schema](code/schema.sql) |
| Methods | [Model cards](docs/Model_cards.md) · [Code](code/) · [Reproduction steps](docs/Reproduce.md) |
| Results | [Table guide](docs/Results.md) · [Retrieval](results/retrieval.csv) · [Classification](results/classification.json) · [Stage attribution](results/decomposition.csv) · [Intervals](results/intervals.csv) |
| Review | [Validation](evidence/validation.txt) · [Original scorer](evidence/upstream_scoring.csv) · [Visual checklist](docs/Inspection.md) |

## Boundaries and attribution

This study measures agreement with an incomplete reference set. Unmarked papers can still be relevant. Citation overlap connects 196 evaluation claims to training, and general pretraining may include overlapping publications. Claim text can be false. This work offers no medical advice, policy recommendation or assessment of scientific truth.

[Wadden et al. (2020)](https://aclanthology.org/2020.emnlp-main.609/) and the [Allen Institute for AI](https://github.com/allenai/scifact) created SciFact. Claim text and adapted annotations are used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This work contains information derived from the SciFact S2ORC database, available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The upstream repository code is Apache 2.0. [Source notes](docs/Sources.md) describe changes and attribution. Article text, original data files, local databases, environment files, cached embeddings and encoder weights are excluded.

The portfolio owner directed the research and retains responsibility for interpretation and release. Codex assisted with implementation, computation, documentation and validation. ChatGPT assisted with scientific planning and independently reconstructed numerical results from the exported empirical evidence. This included retrieval contrasts, label probabilities, confusion matrices, evidence-backed outcomes and selected grouped intervals. ChatGPT did not regenerate embeddings or retrain classifiers from source text. These checks do not constitute external peer review, prospective validation or clinical validation.
