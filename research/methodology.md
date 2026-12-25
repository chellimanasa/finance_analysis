# Experimental protocol and evaluation report

Run evaluate.py from backend. No live account data enters this study. The script produces results.json, metrics.csv, comparison.png and importance.png. Restart FastAPI after a new run. The included report is an exploratory snapshot.

## Prevention of leakage

Rows are in event order for each person. Synthetic users 0–3 provide the pooled development cohort. Users 4–11 contribute separate personal histories and the same 994 future events across all six comparisons. Fit on positions 1–60 and calibrate on 61–90. Use 91 onward for scoring. The pooled models never fit on evaluation users. Personal models explicitly require their early histories. No test labels go into a fit, preprocessing, profile or threshold. Scores use only current inputs and earlier purchases. A prior test purchase can affect a later running mean, as it would online. Frozen category vocabulary, scalers and thresholds cannot see future observations. A previously unseen category has all indicator columns zero. A repeat burst contributes multiple correlated observations.

Generic uses amount, weekday, cyclic month and one-hot category. Pooled adds prior mean, category mean, current amount divided by that mean, category share and count in the trailing seven calendar days before this event. New categories use the prior overall mean. The very first event uses its own amount as the initialization. Both pooled models use a pooled 95th percentile of development calibration scores. Personal fixed uses a separate forest per person with the pooled full-feature cutoff. Adaptive uses the 95th percentile of each person's own calibration scores. The threshold is frozen until a baseline correction. It is not a rolling threshold.

## Models and scores

Isolation Forest averages isolation depths in 100 random trees, seed 42. LOF compares neighborhood density with 15 neighbors in novelty mode. One-Class SVM estimates an RBF support boundary with nu 0.05. LOF and SVM standardize features on training rows only. The API uses Isolation Forest. All algorithms use negative score_samples so larger means more unusual. Do not compare raw numbers across algorithms. Flag strictly above the cutoff.

For the forest, score = 2^(−h/c), with h the expected adjusted path length and c the expected path length for a random search tree at the training sample size. TreeExplainer gives additive effects on h. The application negates the baseline and effects to explain −h. Positive effects push the score up. The waterfall ends at −h, not at the nonlinear score. The automated test checks both sums and the transformation. Text is a deterministic rendering of the prior ratio and leading positive effects. These are associations, not causal reasons.

## Observed results

Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = harmonic mean of precision and recall, FPR = FP/(TN+FP). Matrix order is [[TN, FP], [FN, TP]]. Time is wall-clock batch encoding and scoring divided by row count, excluding feature history, training, SHAP, database and network. Hardware and load affect it.

| Method | Precision | Recall | F1 | FPR | ms | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Generic Isolation Forest | 0.1667 | 0.3923 | 0.2339 | 0.2951 | 0.0584 | 609 | 255 | 79 | 51 |
| Pooled Isolation Forest | 0.1688 | 0.8154 | 0.2797 | 0.6042 | 0.0569 | 342 | 522 | 24 | 106 |
| Personal fixed Isolation Forest | 0.2556 | 0.5231 | 0.3434 | 0.2292 | 0.0686 | 666 | 198 | 62 | 68 |
| Adaptive Isolation Forest | 0.3465 | 0.3385 | 0.3424 | 0.0961 | 0.0619 | 781 | 83 | 86 | 44 |
| Adaptive LOF | 0.1478 | 0.8846 | 0.2533 | 0.7674 | 0.0211 | 201 | 663 | 15 | 115 |
| Adaptive One-Class SVM | 0.1337 | 0.9154 | 0.2333 | 0.8924 | 0.0159 | 93 | 771 | 11 | 119 |

![Metrics](experiment_results/comparison.png)

The adaptive forest caught 44 of 130 injected events with 83 false alerts. Personal fixed caught 68 but generated 198 false alerts. Their F1 scores differ by 0.001. This run does not establish that an adaptive cutoff is superior. It trades recall for a smaller review queue. A single shared cutoff is simpler to manage but transfers imperfectly across users. Per-person calibration accounts for score differences but uses only 30 records and is sensitive to unusual activity during calibration.

LOF and SVM identified many injected rows but also flagged most normal purchases. Short histories cover only part of the annual cycle. Standardized seasonal inputs can dominate distances as dates move beyond the training period. The initial.csv exploratory run used integer month. Replacing it with sine and cosine lowered the adaptive forest FPR from 0.1354 to 0.0961 but did not resolve LOF or SVM over-alerting. These revisions used the same test sample, so reserve a new cohort for confirmatory claims. Income and frequency also differ systematically by cohort. The comparison mixes user shift, sample size and personalization effects.

![Feature contributions](experiment_results/importance.png)

On the 127 adaptive forest alerts the largest absolute SHAP contributor agreed across seeds 42 and 71 in 73.23% of cases. The second forest was asked to explain the same rows even if its own decision differed. Amount and the entertainment indicator ranked highly on average. A feature can be important even when its value is zero. Top-feature agreement does not establish human understanding.

Across 274 later public invoices the personal forest flagged 82. One buyer contributed 65. The imbalance and very short test windows for two buyers suggest checking calibration per customer. No ground truth exists here for unusual spending.

## Proposed comprehension study

Recruit consenting reviewers using fictional records only. Randomize whether each sees a score alone or a score with explanation. Ask which factor raised the score, what average was used, and whether the alert implies fraud. Measure correct answers, time and a five-point clarity rating. Counterbalance order and separate scenarios. Report participant count, uncertainty and qualitative misunderstandings. No human study has been run.
