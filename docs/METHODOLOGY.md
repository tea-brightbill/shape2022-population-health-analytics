# Scientific and Technical Methodology

## 1. Analytical scope

This project demonstrates an end-to-end population health
analytics workflow developed around the 2022 SHAPE survey.

Two analytical tracks must be distinguished:

| Track | Purpose |
|---|---|
| Original empirical research | Analysis of the original health survey within a controlled local environment |
| Synthetic demonstration | Independently executable demonstration of analytical and software engineering methods |

The synthetic demonstration does not reconstruct original
respondents, reproduce empirical population estimates or
establish the external validity of the original research.

## 2. Data engineering and provenance

The original workflow uses Python, SQL and DuckDB to establish
a structured analytical environment.

The architecture separates raw, metadata, curated and
analytical relations.

Data engineering activities include:

- Source schema and data-type inspection.
- Source-field preservation and reconciliation.
- Explicit handling of special response codes.
- Metadata integration and variable documentation.
- Outcome-specific eligibility and denominator construction.
- Relational views supporting reproducible analysis.
- Automated data-integrity and numerical-parity checks.

Missing responses are not silently interpreted as negative
outcomes. Conditional questions retain their applicable
survey populations.

The synthetic demonstration uses an independent generator
and an in-memory relational analytical workflow.

Its inputs are explicitly classified as SYNTHETIC_DEMO.

## 3. Exploratory population health analytics

The original analytical workflow examines population health
burden, subgroup heterogeneity, missingness, clinical score
construction and relationships between health indicators.

Descriptive analysis distinguishes:

- The overall analytical population.
- Outcome-specific eligible populations.
- Observed events.
- Excluded or missing observations.
- Unweighted and weighted summaries.
- Subgroup-specific denominators.
- Survey-weight concentration and effective sample size.

Clinical score construction follows the applicable item
definitions and eligibility requirements.

The synthetic distress score is illustrative and is not
presented as a clinically validated instrument.

## 4. Weighted estimation and complex survey biostatistics

Weighted prevalence is calculated as the sum of eligible
event weights divided by the sum of all eligible weights.

Eligibility and valid survey weights are evaluated for the
specific outcome and analysis population.

Kish effective sample size is calculated as:

    ESS = sum(w)^2 / sum(w^2)

Kish ESS describes weight concentration and is not a
replacement for design-based variance estimation.

### Original empirical survey design

The original analysis uses a public-use survey-design
approximation with stratification and respondent-level
sampling-unit identifiers.

Individual-level and household-level outcomes use their
respective survey weights.

Outcome-specific eligibility, skip logic and missingness
rules are maintained.

The design approximation must not be interpreted as a
complete reconstruction of the original sampling design.

### Synthetic survey design

The deterministic demonstration contains:

- 2,000 entirely synthetic observations.
- 14 synthetic variables.
- Four sampling strata.
- Sixteen primary sampling units.
- Positive artificial survey weights.
- Controlled illustrative missingness.

The R survey workflow uses stratified PSU Taylor
linearization and nominal 95% t-Wald confidence intervals.

The full synthetic design has 12 design degrees of freedom.

The demonstration produces overall prevalence estimates,
subgroup estimates and a continuous distress-score mean.

Python and R calculations are independently reconciled
for the implemented numerical QA contracts.

These artificial sampling structures and weights do not
represent the original SHAPE sampling design.

## 5. Social determinants of health and health disparities

The original equity analysis evaluates relationships
between social determinants, health outcomes and
healthcare access.

Methods include:

- Survey-weighted subgroup estimation.
- Absolute and relative prevalence contrasts.
- Survey-weighted regression.
- Covariate-adjusted associations.
- Standardized prevalence contrasts.
- Assessment of common support and estimate precision.
- Multiplicity-aware interpretation.

Conditional odds ratios and standardized prevalence
ratios or differences are distinct estimands.

Original healthcare-access analyses retain their
care-need-specific eligibility definitions.

### Synthetic association models

The synthetic demonstration evaluates the association
between food insecurity and poor self-rated health.

It compares a crude survey-weighted logistic model with
an adjusted model incorporating age, care barriers and
chronic-condition status.

Both models use the same complete-case population.

The adjusted coefficients illustrate regression
methodology rather than actual population relationships.

These are associational models. Covariate adjustment
does not establish causality.

## 6. Predictive modeling

### Original empirical modeling

The original machine learning workflow addresses serious
psychological distress using a frozen outcome definition,
prespecified feature sets and a protected held-out
evaluation population.

The analytical approach includes:

- Reproducible stratified development and test assignment.
- Development-only preprocessing.
- Development cross-validation.
- Logistic regression and XGBoost.
- Comparison of alternative feature specifications.
- Development-based model and threshold selection.
- Held-out probability and classification evaluation.
- Separate fitting-weight and evaluation-weight policies.

The accepted original model specification and threshold
are preserved during subsequent robustness analyses.

### Synthetic predictive modeling

The standalone demonstration predicts the illustrative
binary outcome poor self-rated health.

Eight permitted predictors represent demographic,
social, chronic-condition and distress-item information.

The primary synthetic partition uses seed 2026 and
allocates 12 PSUs to development and four PSUs to testing.

No respondent identifiers or PSUs overlap between the
development and test partitions.

Three model families are evaluated:

- Prevalence-only reference model.
- Logistic regression.
- XGBoost.

The primary synthetic model-fitting policy uses
normalized artificial survey weights.

Preprocessing is fitted using development observations
only. No test-set hyperparameter tuning is performed.

The primary synthetic classification threshold is 0.50.

This threshold is not the original empirical model's
development-selected operating threshold.

## 7. Predictive evaluation

Predictive performance is evaluated using complementary
measures rather than accuracy alone.

| Measure | Interpretation |
|---|---|
| AUROC | Discrimination across ranking thresholds |
| Average precision | Precision-recall ranking summary |
| Brier score | Mean squared probability prediction error |
| Sensitivity | Positive-class detection |
| Specificity | Negative-class detection |
| Balanced accuracy | Mean sensitivity and specificity |
| Geometric mean | Square root of sensitivity times specificity |
| Calibration summaries | Agreement between predicted probabilities and observed event rates |

Average precision is distinguished from trapezoidal
precision-recall AUC.

The synthetic demonstration reports both unweighted
and survey-weighted evaluation summaries.

All primary model comparisons use the same held-out
outcome-eligible population.

Calibration summaries are descriptive and depend on
the support available within prediction bins.

## 8. Sensitivity and robustness analysis

The original empirical workflow examines uncertainty,
alternative predictor specifications, missing-data
assumptions, partition sensitivity, threshold behavior,
weight concentration and model calibration.

It also evaluates support and adjustment sensitivity
for selected epidemiological associations.

The synthetic demonstration implements seven scenarios:

| Scenario | Analytical purpose |
|---|---|
| REFERENCE | Preserve primary modeling specification |
| UNWEIGHTED_FIT | Assess fitting-weight sensitivity |
| AGE_CHRONIC_ONLY | Evaluate a reduced feature specification |
| NO_SDOH | Evaluate removal of SDOH predictors |
| IMPUTED_ON_CC_TEST | Establish the common complete-case test reference |
| COMPLETE_CASE_FIT | Assess complete-case fitting |
| ALTERNATE_PSU_SPLIT | Examine sensitivity to an alternative PSU allocation |

Paired performance comparisons require identical
evaluation observations.

Complete-case comparisons use the same restricted
test population.

The alternative PSU allocation is not treated as
a paired comparison or independent external validation.

Fixed-threshold sensitivity analysis evaluates
alternative operating points without replacing the
accepted primary threshold.

## 9. Business intelligence

The original private Power BI report provides a governed
aggregate presentation layer.

Its architecture incorporates:

- Typed Power Query imports.
- Relational semantic modeling.
- DAX measures and evaluation-context controls.
- Scientifically qualified analytical summaries.
- Controlled interactions and report navigation.
- Explicit handling of undefined estimates.
- Refresh and report-level validation.

The BI layer presents accepted analytical results;
it does not introduce a new scientific estimator.

Rates, ratios, effective sample sizes and confidence
intervals must not be summed across arbitrary groups.

The private Power BI report is not part of the standalone
synthetic CLI demonstration.

Any public-facing BI representation requires separate
content and disclosure review.

## 10. Software engineering and quality assurance

The standalone demonstration integrates Python, DuckDB,
R survey analysis and machine learning components.

The software workflow includes:

- Deterministic synthetic input generation.
- Modular analytical interfaces.
- Explicit configuration and dependency specifications.
- Standalone command-line execution.
- Regression tests.
- Cross-language numerical-parity checks.
- Aggregate-only analytical exports.
- SHA-256 artifact fingerprints.
- Independent repeated execution.

Three locally validated executions produced identical
aggregate analytical artifacts in the tested Windows
environments.

Software reproducibility is distinct from scientific
validity, external validation and publication approval.

See [Reproducibility Guide](REPRODUCIBILITY.md)
for the supported execution pathway.

See [Scientific Limitations](LIMITATIONS.md)
for interpretive boundaries.
