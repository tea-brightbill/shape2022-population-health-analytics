# Business Intelligence and Semantic Modeling

## Overview

The original private SHAPE 2022 analytical project culminated in an
interactive Power BI implementation integrating governed analytical
summaries, semantic modeling, programmatic report engineering,
interactive visualization, and scientific quality assurance.

This case study describes completed engineering work without
distributing the original report or its empirical findings.

## Implementation inventory

| Component | Implemented count |
|---|---:|
| Interactive report pages | 5 |
| Native Power BI visuals | 50 |
| Semantic model tables | 25 |
| Semantic model columns | 431 |
| Relationships | 49 |
| DAX measures | 69 |
| Interactive slicers | 9 |
| Dynamic KPI cards | 2 |
| Graphical uncertainty displays | 6 |
| Presentation metadata amendments | 11 |
| Final staged PBIR JSON definitions | 56 |
| Numbered BI CSV artifacts | 65 |

These counts describe the original validated private implementation.

## Technical architecture

```mermaid
flowchart TD
    A[Validated analytical pipeline] --> B[Governed aggregate tables]
    B --> C[Power Query typed imports]
    C --> D[TMDL semantic model]
    D --> E[DAX measures and relationships]
    E --> G[Interactive Power BI report]
    F[Python-generated PBIR definitions] --> G
    G --> H[Refresh and functional validation]
    H --> I[Scientific parity and reproducibility QA]
```

This conceptual architecture diagram is not an exported Power BI
semantic model diagram.

## Analytical report pages

| Report page | Analytical scope |
|---|---|
| Population Health | Weighted prevalence, uncertainty, effective sample sizes, and healthcare access |
| Health Equity and SDOH | Subgroup estimates, adjusted associations, and standardized contrasts |
| Predictive Performance | Held-out discrimination, average precision, operating points, and uncertainty |
| Robustness and Sensitivity | Alternative partitions, ablation, calibration, and sensitivity analyses |
| Methodology and Data Quality | Provenance, analytical populations, validation, and qualifications |

## Engineering implementation

The Power BI report consumes governed analytical summaries rather
than respondent-level records. Power Query supports typed imports,
while TMDL organizes semantic model definitions and DAX supports
interactive analytical presentation.

Python-generated PBIR definitions support programmatic report
construction and controlled presentation refinement.

## Technical validation

| Validation scope | Accepted result |
|---|---:|
| Final report-generation QA | 15/15 |
| Interactive functional checks | 11/11 |
| Final dashboard acceptance | 12/12 |
| Post-refresh table inventory | 25/25 |
| Post-refresh scientific semantic checks | 11/11 |
| Independent reproducibility checks | 16/16 |
| BI artifact fingerprints | 489/489 |
| Working report fingerprints | 111/111 |

These distinct validation scopes overlap and must not be summed
into a single scientific QA count.

These are historical local acceptance results. They do not
establish that the private report can be refreshed from a
public repository clone.

## Scientific safeguards

- Preserve analytical populations, outcome-specific denominators,
  survey weights, and uncertainty qualifications.
- Distinguish predictive fitting weights from evaluation weights.
- Present accepted statistical estimates rather than recomputing
  scientific inference inside report visuals.
- Preserve undefined metrics as missing rather than zero.
- Avoid causal interpretations of cross-sectional associations.
- Avoid claims of clinical validity or independent external
  validation from internal model comparisons.

## Demonstration and reproducibility

The separate synthetic demonstration illustrates population health
analytics, survey inference, predictive modeling, and sensitivity
analysis without requiring original survey records.

The synthetic demonstration is not a replica of the original
Power BI report and does not reproduce the original scientific findings.

- [Analytical visual evidence](VISUAL_EVIDENCE.md)
- [Reproducibility guide](REPRODUCIBILITY.md)
- [Scientific methodology](METHODOLOGY.md)
- [Scientific limitations](LIMITATIONS.md)

## Demonstrated competencies

- Healthcare analytics and health informatics
- Population health business intelligence
- Power Query and typed data imports
- Power BI semantic modeling and relationships
- DAX measure development and interactive reporting
- TMDL semantic model definitions
- Python-based PBIR engineering
- Scientific result governance
- Refresh validation and regression testing
- Reproducible analytical software workflows

## Data governance

The original Power BI project, recovery report, imported
analytical tables, and empirical artifacts remain private.

No original report screenshots, PBIX files, PBIP projects,
semantic model exports, or respondent-level records are
distributed with this case study.

Public distribution remains subject to explicit release review.
