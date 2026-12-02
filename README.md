# SHAPE 2022 Population Health Analytics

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

See the reproducibility guide for environment setup and execution.

## Verified engineering results

| Validation | Locally verified result |
|---|---:|
| Independent regression tests | 84/84 passed |
| Analytical QA records per execution | 48/48 passed |
| Independent application executions | 3 |
| Aggregate artifacts per execution | 17 |
| Pairwise artifact comparisons | 51/51 byte-identical |
| Locked Python packages | 25 |
| Recorded R runtime and build package versions | 17 |

These results describe synthetic software validation, not
empirical population health findings.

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

Local release-review draft. Public distribution, licensing,
source clearance and additional scientific evidence remain
subject to separate approval.
