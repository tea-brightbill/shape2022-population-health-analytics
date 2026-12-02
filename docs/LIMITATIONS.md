# Scientific, Technical and Governance Limitations

## Purpose

This document summarizes the principal limitations
applicable to the original empirical project and the
standalone synthetic demonstration.

It is not a replacement for the original detailed
limitation registers or scientific qualification records.

## 1. Epidemiological limitations

| Limitation | Interpretation |
|---|---|
| Cross-sectional design | Temporal ordering and causality cannot be established |
| Self-reported health measures | Recall, reporting and classification errors may occur |
| Survey nonresponse | Weighting cannot guarantee removal of selection bias |
| Conditional populations | Healthcare-access estimates may concern only respondents with an applicable care need |
| Outcome-specific eligibility | Denominators differ across outcomes and analyses |
| Residual confounding | Adjusted associations may reflect unmeasured or imperfectly measured factors |
| Geographic specificity | Findings are not automatically generalizable to other populations |

The project does not represent an official county
statistical publication.

## 2. Complex survey limitations

The original empirical survey analysis relies on a
public-use approximation of the survey design.

Available sampling-unit identifiers, strata and weights
may not capture every feature of the original design.

Weighted estimation alone does not establish valid
variance estimation.

Kish effective sample size measures weight concentration;
it does not fully account for all sampling-design effects.

Sparse domains and limited support may lead to unstable
estimates, wide intervals or unreliable comparisons.

Nominal confidence intervals must be interpreted in
the context of the implemented variance estimator
and applicable multiplicity policy.

## 3. Health disparity limitations

Crude and adjusted associations answer different
statistical questions.

Conditional odds ratios must not be interpreted as
prevalence ratios or absolute prevalence differences.

Complete-case regression can change the target
analytical population.

Standardized estimates depend on the fitted model,
covariate distributions and available common support.

Adjustment does not establish causality.

Multiple comparisons require appropriately qualified
interpretation. The original multiplicity decisions
must remain attached to the corresponding findings.

## 4. Predictive modeling limitations

| Limitation | Implication |
|---|---|
| Internal evaluation | Held-out performance does not establish external validity |
| Model selection uncertainty | Alternative models may perform differently under new partitions |
| Outcome imbalance | Accuracy alone can conceal inadequate event detection |
| Threshold dependence | Classification measures change with the operating threshold |
| Calibration uncertainty | Good discrimination does not guarantee calibrated probabilities |
| Missing-data assumptions | Imputation and complete-case fitting can affect estimates |
| Survey weighting | Weighted fitting and weighted evaluation represent separate decisions |
| Clinical applicability | No validated clinical deployment or decision-support claim |

The original development-selected model and threshold
must not be replaced because another configuration
performs better on the held-out test population.

The synthetic demonstration uses a separate fixed
threshold and a separate illustrative prediction target.

Undefined metrics must remain undefined rather than
being replaced with misleading zero values.

## 5. Robustness and uncertainty limitations

Alternative specifications and repeated partitions
are sensitivity analyses rather than independent
confirmatory studies.

Overlapping partitions do not constitute independent
external validation.

Paired comparisons require identical evaluation
observations.

Comparisons across different missing-data populations
require explicit denominator and target-population
qualification.

An observed performance advantage is not sufficient
to establish statistical superiority.

Threshold sensitivity and calibration experiments
must not silently alter the primary model.

## 6. Synthetic demonstration limitations

The synthetic demonstration is entirely simulated.

Its health relationships, survey weights, sampling
structure and missingness mechanisms are illustrative.

The demonstration:

- Does not contain original SHAPE respondent records.
- Does not reconstruct original empirical observations.
- Does not reproduce original scientific findings.
- Does not establish actual population health burden.
- Does not establish real-world model transportability.
- Does not validate a clinical screening instrument.
- Does not support clinical or policy decisions.

Synthetic results are provided to demonstrate
analytical implementation and software behavior.

All synthetic analytical figures and tables must
retain unmistakable provenance labels.

## 7. Business intelligence limitations

The private BI report is an aggregate presentation
layer rather than an independent analytical estimator.

Nonadditive statistics require controlled evaluation
contexts and appropriate aggregation rules.

Rates, ratios, confidence intervals and effective
sample sizes cannot be freely summed.

Undefined values, unsupported estimates and
suppressed results must not be misrepresented as zero.

Visualizations require both technical validation and
scientific interpretation.

A technically functional report is not automatically
suitable for public distribution.

## 8. Reproducibility limitations

The standalone demonstration has been reproduced
within tested Windows Python environments using
a shared validated R installation.

Byte-identical artifacts establish deterministic
behavior under those tested conditions.

Subsequent GitHub-hosted Windows CI independently restored the specified Python and R environments and passed all regression tests, analytical QA and predictive benchmark checks. Fresh-clone validation also passed.

The results do not establish:

- Byte-identical equivalence between local and hosted artifacts.
- Cross-platform numerical or figure equivalence.
- Reproduction of the original restricted analysis
  from a public source distribution.
- Equivalence under arbitrary dependency upgrades.

The public demonstration and restricted historical
replay are separate execution pathways.

## 9. Disclosure and licensing limitations

De-identification and public-use access do not
automatically establish redistribution rights.

The original dataset, derived respondent-level
records, prediction files, split assignments,
private report artifacts and historical baselines
remain outside the demonstration distribution.

Aggregate results may also require disclosure review.

Small-cell thresholds alone are insufficient because
filters, totals, overlapping groups and combinations
can reveal information through differencing.

Source licensing, data-use terms, third-party
attribution and publication rights require separate
review.

No public release is authorized by this document.

## 10. Responsible interpretation

The project demonstrates population health analytics,
statistical inference, predictive modeling, data
engineering and reproducible software development.

Its methodological and engineering strengths must
be presented without exaggerating scientific,
clinical or external validity.

The full original scientific qualification records
remain preserved within the private research project.

See [Methodology](METHODOLOGY.md) and
[Reproducibility Guide](REPRODUCIBILITY.md).
