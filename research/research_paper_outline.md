# Personalized and Explainable Financial Expense Anomaly Detection Using Machine Learning and SHAP

## Abstract draft

We investigate whether user-specific histories and calibrated thresholds reduce unnecessary spending alerts. Our application computes chronological features, scores expenses with Isolation Forest, and explains flagged events through signed Tree SHAP contributions. Experiments compare six configurations on 994 later simulated purchases from eight users. A personal forest with individual calibration produced a false-positive rate of 9.61% and recall of 33.85%. A personal forest with a shared threshold produced 22.92% and 52.31%, respectively. The leading absolute attribution agreed across two forest seeds for 73.23% of the first forest's alerts. A separate public retail sample illustrates transfer without providing anomaly labels. The results motivate further evaluation under temporal drift and independent user review.

## Introduction and problem

A ₹3,000 purchase can be routine in one category and exceptional in another. A user might welcome a warning about a small repeated debit while recognizing a larger planned purchase immediately. A useful monitor must identify deviations, manage review burden and communicate its evidence without assigning criminal intent.

## Objectives and research questions

1. How do generic inputs, causal personal features and user-specific fits affect precision and recall?
2. At a common calibration quantile, which detector produces the fewest false alerts and how many injected events does it miss?
3. Does one threshold transfer across heterogeneous score distributions?
4. How stable are the leading SHAP factors, and can reviewers interpret them?

## Literature review and gap hypotheses

Organize the review around contextual anomaly detection, novelty versus outlier detection, temporal validation, unsupervised calibration and interpretability. Record each work's unit of analysis, dataset source, label provenance, split, baselines and treatment of user feedback. Investigate whether benchmarks conflate fraud labels with subjective unusualness and whether pooled results hide customers receiving most false alerts. These are hypotheses to check through a literature search, not claims of novelty.

## Proposed system and methodology

React collects purchases through forms or CSV. FastAPI validates the account and records. SQLAlchemy stores user-scoped history and outputs. Chronological feature engineering supplies a 100-tree isolation model. Short isolation paths indicate unusual observations. LOF uses local density ratios and One-Class SVM learns a support boundary. A separate offline evaluation repeats the comparison on identical future rows. Signed Tree SHAP effects feed a waterfall. Feedback records are excluded from training.

See dataset_description.md for construction and licensing. See methodology.md for equations, the split, leakage controls, observations, design revisions and the proposed reviewer experiment. Use the measured table there for this exploratory run. Keep any new cohort results separate.

## Results template for an independent replication

| Cohort and seed | Model | Threshold policy | N | Precision | Recall | F1 | FPR | TN / FP / FN / TP | ms per row | Top-factor agreement |
|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| New cohort | | | | | | | | | | |

## Discussion, limitations and future work

Discuss whether fewer interruptions justify the additional missed events. Separate input changes from changes in fit population. Stratify results by scenario, income band, activity and user. Explore why seasonal features were influential. Simulated labels, short clean baselines, correlated bursts, unequal cohort composition, one retailer, repeated exploratory testing and no comprehension study constrain interpretation. Next, freeze the protocol, collect a fresh cohort, run multiple simulation seeds, compute user-clustered bootstrap intervals, compare a rolling baseline and assess consented ratings against a blinded review. Treat expected purchases and incorrect alerts as different judgments. Review feedback quality before considering any model update.

## Reference suggestions

Start with the UCI citation in dataset_description.md. Locate and verify the original papers titled *Isolation Forest*, *LOF: Identifying Density-Based Local Outliers*, *Estimating the Support of a High-Dimensional Distribution*, and *A Unified Approach to Interpreting Model Predictions*. Check the scikit-learn novelty detection guide and SHAP TreeExplainer documentation for implementation details. Verify final bibliographic metadata against publisher records before submission.
