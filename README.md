# SHAPE 2022 Population Health Analytics

[![Synthetic analytical CI](https://github.com/tea-brightbill/shape2022-population-health-analytics/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tea-brightbill/shape2022-population-health-analytics/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Healthcare analytics | Health informatics | Biostatistics | Data science**

An independent, end-to-end population health analytics portfolio
developed around the 2022 SHAPE survey.

The project integrates population health research, relational data
engineering, complex survey statistics, social determinants of
health, predictive modeling, sensitivity analysis and business
intelligence.

## Technical capabilities

| Domain | Implementation |
|---|---|
| Data engineering | Python, SQL and DuckDB |
| Population health | Weighted prevalence and subgroup analysis |
| Biostatistics | R survey, stratified cluster designs and regression |
| Health disparities | SDOH and adjusted associations |
| Machine learning | Logistic regression and XGBoost |
| Robustness | Feature ablation, missingness and partition sensitivity |
| Business intelligence | Power BI semantic modeling and reporting |
| Software engineering | Modular CLI, dependency management and regression tests |

## Analytical architecture

```mermaid
flowchart TD
    A[Synthetic population generator] --> B[Validated synthetic inputs]
    B --> C[DuckDB and Python analytics]
    B --> D[R complex survey inference]
    B --> E[Cluster-separated predictive modeling]
    E --> F[Sensitivity analysis]
    C --> G[Aggregate outputs and QA]
    D --> G
    E --> G
    F --> G
    G --> H[Reproducibility validation]
```

## Reproducible demonstration

The standalone synthetic application executes the analytical
workflow without requiring original SHAPE respondent records.

See the [reproducibility guide](docs/REPRODUCIBILITY.md) for environment setup, execution and automated validation.

The demonstration generates 2,000 artificial observations without requiring access to the original survey or private artifacts.

## Verified engineering results

| Validation | Verified result |
|---|---:|
| Independent regression tests | 84/84 passed |
| Analytical QA records per execution | 48/48 passed |
| Original local reproducibility executions | 3 |
| Independent GitHub-hosted Windows CI | PASS |
| Independent fresh-clone validation | PASS |
| Fresh-clone source fingerprints | 37/37 matched |
| Aggregate artifacts per execution | 17 |
| Pairwise artifact comparisons | 51/51 byte-identical |
| Locked Python packages | 25 |
| Recorded R runtime and build package versions | 17 |

These results describe synthetic software validation, not
empirical population health findings.

**Hosted validation:** [Successful GitHub Actions run](https://github.com/tea-brightbill/shape2022-population-health-analytics/actions/runs/46860293721) (December 2, 2026).

The hosted workflow restored all 25 Python and 17 R package versions, passed all 84 regression tests and 48 analytical QA checks, and verified all 17 registered artifacts and three predictive benchmark sets.

## Synthetic analytical results

![Synthetic held-out model performance comparison](docs/figures/synthetic_model_performance.png)

Illustrative survey-weighted held-out performance on independently generated synthetic data. These are not empirical SHAPE findings.

See [Analytical visual evidence](docs/VISUAL_EVIDENCE.md) for numerical results and threshold sensitivity.

## Documentation

- [Reproducibility guide](docs/REPRODUCIBILITY.md)
- [Software source map](docs/SOURCE_MAP.md)
- [Scientific methodology](docs/METHODOLOGY.md)
- [Scientific limitations](docs/LIMITATIONS.md)
- [Analytical visual evidence](docs/VISUAL_EVIDENCE.md)
- [Business intelligence and semantic modeling](docs/BUSINESS_INTELLIGENCE.md)

## Scientific and ethical boundaries

The private empirical research and synthetic software demonstration
are distinct analytical tracks.

Synthetic estimates must not be interpreted as actual SHAPE
estimates. Observational associations do not establish causality.
Predictive models are not validated clinical decision tools.

This independent portfolio project is not an official Hennepin
County publication.

## Status

MIT-licensed standalone synthetic demonstration. Independent Windows hosted CI and fresh-clone validation have passed.

The original research repository, respondent-level data, private empirical results and Power BI report files are excluded. Business intelligence capabilities are represented through documentation rather than a distributed Power BI report.
