# Analytical Visual Evidence

> **SYNTHETIC DEMONSTRATION**
>
> All results on this page originate from independently
> generated synthetic observations, not the original
> SHAPE survey. They illustrate analytical methodology
> and software behavior rather than real population
> health findings.

## Overview

This demonstration illustrates a reproducible population
health analytics workflow using Python, DuckDB, R and
machine learning.

The figures originate from the validated standalone
synthetic pipeline. Existing accepted artifacts are
reused without regenerating analytical results.

The illustrative prediction target is poor self-rated
health.

The primary evaluation population contains 475
outcome-eligible synthetic test observations, including
125 positive outcomes.

The development and held-out partitions have no
overlapping primary sampling units or respondent IDs.

## 1. Predictive performance

![Synthetic model performance comparison for the prevalence baseline, logistic regression and XGBoost. Numerical results appear in the accompanying table.](figures/synthetic_model_performance.png)

**Figure 1.** Predictive performance in the synthetic
held-out evaluation population.

### Accessible numerical summary

Survey-weighted held-out results:

| Model | AUROC | Average precision | Brier score |
|---|---:|---:|---:|
| Prevalence baseline | 0.5000 | 0.2726 | 0.1985 |
| Logistic regression | 0.7018 | 0.4743 | 0.1782 |
| XGBoost | 0.6562 | 0.4094 | 0.1897 |

Higher AUROC and average precision indicate better
ranking performance for their respective measures.
Lower Brier scores indicate lower squared probability
prediction error.

Both fitted models improve upon the prevalence-only
reference in these three metrics.

Logistic regression has the more favorable observed
values across these metrics in this particular
synthetic evaluation.

This is a descriptive comparison. It does not establish
statistical superiority, justify test-set model
reselection or imply clinical applicability.

## 2. Classification threshold sensitivity

![Synthetic classification threshold sensitivity for logistic regression and XGBoost at five fixed thresholds.](figures/synthetic_threshold_sensitivity.png)

**Figure 2.** Illustrative operating-point sensitivity
for the two fitted model families.

### Accessible numerical summary

Survey-weighted classification results:

| Model | Threshold | Sensitivity | Specificity | Balanced accuracy |
|---|---:|---:|---:|---:|
| Logistic regression | 0.20 | 77.6% | 53.5% | 65.5% |
| Logistic regression | 0.35 | 44.8% | 79.9% | 62.3% |
| Logistic regression | 0.50 | 19.7% | 93.7% | 56.7% |
| Logistic regression | 0.65 | 4.4% | 99.1% | 51.7% |
| Logistic regression | 0.80 | 0.0% | 100.0% | 50.0% |
| XGBoost | 0.20 | 71.2% | 47.3% | 59.2% |
| XGBoost | 0.35 | 40.7% | 79.5% | 60.1% |
| XGBoost | 0.50 | 20.5% | 92.7% | 56.6% |
| XGBoost | 0.65 | 4.8% | 98.5% | 51.6% |
| XGBoost | 0.80 | 0.6% | 99.9% | 50.2% |

Lower classification thresholds generally increase
positive-class detection while reducing specificity.

The original synthetic demonstration retains its
prespecified threshold of 0.50.

Alternative thresholds are presented solely to
illustrate classification trade-offs. They are not
selected for deployment using test-set results.

## 3. Reproducibility and provenance

The synthetic analytical artifacts were validated
across three local executions in the tested Windows
environments.

The accepted validation included 51 pairwise
byte-identical artifact comparisons across 17
registered analytical outputs.

All six pairwise figure pixel-equivalence comparisons
passed.

The two figures presented here retain the original
accepted artifact bytes.

Their accompanying numerical tables were reconciled
against the corresponding synthetic analytical CSVs.

The tables explicitly represent survey-weighted
evaluation rather than unweighted evaluation.

## 4. Interpretation boundaries

These figures do not represent original survey
respondents, empirical health disparities or
validated clinical prediction models.

The synthetic demonstration is separate from the
original private eight-phase analysis.

No original Power BI report files, empirical
screenshots or respondent-level exports are included.

For analytical definitions, see
[Scientific Methodology](METHODOLOGY.md).

For interpretive boundaries, see
[Scientific Limitations](LIMITATIONS.md).

For execution instructions, see
[Reproducibility Guide](REPRODUCIBILITY.md).

These figures are retained from the accepted local reproducibility executions. Subsequent hosted and fresh-clone validation passed artifact-integrity and predictive benchmark checks. Byte-identical equivalence between local and hosted figures has not been established.
