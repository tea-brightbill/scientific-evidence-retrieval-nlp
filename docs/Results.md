# Results guide

All paths below are relative to results. Classification indices 0, 1 and 2 mean SUPPORT, CONTRADICT and NEI. Rank positions and cutoffs begin at one. Sentence and candidate array indices begin at zero. Proportions and probability scores are fractions. Claim IDs and document IDs are source identifiers. All result files omit abstract text.

| File | Scope and key |
|---|---|
| archive_inventory.json, intake.json | Original tar members, SHA-256 and split counts. Zero test annotations reflect unavailability. |
| design.json | 1,109 labeled claims by ID, split, component within split, training fold or null, bridge to training, label, distinct citations and gold document → list of alternative integer sets. |
| near_claims.json | First ID, second ID, split of each, cosine, inclusive .85 threshold. Pairs involving test use an all-claim audit index only. Other pairs use training IDF. |
| ranks.npz | Numeric arrays accessible with NumPy without pickle. claim and doc hold sorted IDs. Each method stores a 300 × 5,183 matrix of one-based ranks aligned to those IDs. For instance, taking argsort along columns within each row gives ordered document offsets. |
| rankings.json | Method → claim → d for first 20 IDs, s for scores in the same order, g for exact ranks of annotated documents. |
| retrieval.csv, retrieval_by_claim.csv | Method, cohort and depth or method and positive claim. All metrics are macro. rr is reciprocal rank, ap average precision and all_found is recovery of every annotated paper. |
| fit.json | Counts and ordered parameters of dense feature vectors for the four fitted scaler-based models. These are small linear coefficients. No pretrained weights are included. |
| oof.json, calibration.json | Training claim → winning gate g and signed model logit l plus fitted two-stage probabilities p. Calibration contains slopes, intercepts and frozen cutoffs. |
| predictions.json | Development claim → ordinary top five docs followed by any remaining reference-only records. best indexes the chosen candidate, g and l are its logits. p and raw are calibrated and original probability triplets. decision is argmax. text and three are claim-only polarity and state. maj, maj2, majgate are training majority baselines. |
| predictions.json per doc | doc, gate logit g, chosen sentence indices ix, selected-text SUPPORT logit l, ranks and score. ranks contains five complete sentence orderings. score has one row per source index, columns overlap, TF-IDF, BM25, MiniLM and selection logit. For annotated pairs, ref is the oracle alternative, oracle the SUPPORT logit and svm a **binary SUPPORT indicator**. |
| sentences.csv | Within annotated documents or within the top five for 188 claims. Includes union counts, complete claims, complete papers, minimum-size subgroups, present gold paper denominator and conditional mean first rank. |
| classification.json | Each task and system with class order, support, precision, recall, F1, micro and macro aggregates. Matrix rows are references. Citation classes are unmarked and annotated. |
| pipeline.csv | One row per development ID. y and pred index classes. correct scores labels. grounded requires an emitted complete, signed match or correct NEI. Blank opportunity and hit cells for unannotated claims are intentional. A–D are ungated opportunities. high uses the half-coverage rule. |
| decomposition.csv, official.json | Original split and training-link strata, then pooled official counts. any_signed means some retrieved annotated pair has the correct forced sign irrespective of completeness. emitted_correct_doc requires the chosen annotated paper and the final signed label. |
| calibration.csv, reliability.csv, risk.csv, selective.csv | raw and p identify versions. Maximum rows give total Brier, log loss and AURC. Class rows give one-vs-rest Brier. Empty bins are omitted. Targets are training nominal percentages. Actual coverage uses 300 claims. |
| taxonomy.csv | Descriptive first-outcome counts for each overlapping proxy and its complement among 188 positives. Numeric and direction disagreement and overlap use the selected passage even if the decision is NEI. |
| intervals.csv, bootstrap.npz | Percentile estimates and separate arrays named sample_metric. ids gives development column order. group_weights repeats a component multiplicity for its members. claim_weights are the claim-only sensitivity. |
| embeddings.json, retrieval_cost.json, feature_cost.json, model_cost.json | Wall seconds except explicit milliseconds. CPU seconds are process time. Arrays use bytes. RSS values are samples after work, not machine peaks. The final model record follows five internal folds. |

The local SQLite database uses the [schema](../code/schema.sql). Source ID joins are enforced with foreign keys. The composite key (claim, document, alternative, index) preserves nested evidence. The ranking table stores 48,000 top-20 results including the tokenizer sensitivity. Full numeric ranks are exported separately. Prediction rows contain full-coverage decisions and probabilities. Performance holds summaries as JSON payloads. The complete per-pair outputs are in the JSON files.
