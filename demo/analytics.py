"""Cross-engine validation of descriptive synthetic survey estimates."""

import numpy as np
import pandas as pd

from src.shape_utils import (
    calculate_binary_prevalence,
    kish_effective_sample_size,
    reconstruct_score,
)

from .config import DATA_ORIGIN, DISTRESS_ITEMS
from .engineering import DOMAIN_SPECS, build_database


COUNT_COLUMNS = (
    "eligible_n",
    "excluded_n",
    "positive_n",
)

ESTIMATE_COLUMNS = (
    "unweighted_pct",
    "weighted_pct",
    "difference_pp",
    "kish_effective_n",
)


def _require(condition, message):

    if not condition:
        raise RuntimeError(message)


def _numeric_parity(observed, expected, label):

    np.testing.assert_allclose(
        np.asarray(observed, dtype=float),
        np.asarray(expected, dtype=float),
        rtol=1e-10,
        atol=1e-10,
        equal_nan=True,
        err_msg=label
    )


def _select_domain(frame, group_variable, group_value):

    """Select Python analytical domains independently of SQL predicates."""

    if group_variable == "all":

        return frame

    if group_variable == "age_band":

        mask = (
            frame["age"].lt(65)
            if group_value == "18-64"
            else frame["age"].ge(65)
        )

    else:

        mask = frame[group_variable].eq(
            int(group_value)
        )

    return frame.loc[
        mask.fillna(False)
    ]


def analyze_population(population: pd.DataFrame):

    """Return SQL estimates only after independent Python parity checks."""

    connection = build_database(population)

    try:

        prevalence = connection.execute(
            """
            SELECT *
            FROM analysis.prevalence_summary
            ORDER BY domain_id
            """
        ).fetchdf()

        score_summary = connection.execute(
            """
            SELECT *
            FROM analysis.score_summary
            """
        ).fetchdf()

        sql_scores = connection.execute(
            """
            SELECT synthetic_id, distress_score
            FROM curated.respondent
            ORDER BY synthetic_id
            """
        ).fetchdf()

    finally:

        connection.close()

    frame = population.reset_index(
        drop=True
    )

    qa_records = []

    def record(check):

        qa_records.append({
            "check": check,
            "status": "PASS",
            "data_origin": DATA_ORIGIN,
        })

    _require(
        len(prevalence) == len(DOMAIN_SPECS)
        and prevalence["domain_id"].is_unique,
        "Unexpected prevalence output inventory."
    )

    estimates = prevalence.set_index(
        "domain_id"
    )

    for (
        domain_id,
        outcome,
        group_variable,
        group_value,
        _
    ) in DOMAIN_SPECS:

        domain = _select_domain(
            frame,
            group_variable,
            group_value
        )

        observed = estimates.loc[
            domain_id
        ]

        _require(
            observed["outcome"] == outcome
            and observed["group_variable"] == group_variable
            and observed["group_value"] == group_value
            and observed["data_origin"] == DATA_ORIGIN,
            f"{domain_id}: metadata mismatch."
        )

        _require(
            int(observed["domain_n"]) == len(domain),
            f"{domain_id}: domain count mismatch."
        )

        if not domain[outcome].notna().any():

            # Existing utility raises ValueError when no
            # eligible responses exist. Return explicit
            # zero counts and missing estimates instead.

            expected = {
                "eligible_n": 0,
                "excluded_n": len(domain),
                "positive_n": 0,
                **{
                    name: np.nan
                    for name in ESTIMATE_COLUMNS
                }
            }

        else:

            expected = calculate_binary_prevalence(
                domain,
                outcome,
                "survey_weight"
            )

        for name in COUNT_COLUMNS:

            _require(
                int(observed[name])
                == int(expected[name]),
                f"{domain_id}: {name} mismatch."
            )

        _numeric_parity(
            [
                observed[name]
                for name in ESTIMATE_COLUMNS
            ],
            [
                expected[name]
                for name in ESTIMATE_COLUMNS
            ],
            domain_id
        )

        record(
            f"Prevalence parity: {domain_id}"
        )

    # Independently reconstruct the distress score.

    ordered = frame.sort_values(
        "synthetic_id"
    )

    python_scores = reconstruct_score(
        ordered,
        DISTRESS_ITEMS,
        minimum_code=0,
        maximum_code=3
    )

    _require(
        sql_scores["synthetic_id"].tolist()
        == ordered["synthetic_id"].tolist(),
        "Score identifier alignment failed."
    )

    _numeric_parity(
        sql_scores["distress_score"].to_numpy(
            dtype=float,
            na_value=np.nan
        ),
        python_scores.to_numpy(
            dtype=float,
            na_value=np.nan
        ),
        "Respondent-level score parity"
    )

    record("Complete-item score reconstruction parity")

    complete = python_scores.notna()

    y = python_scores.loc[
        complete
    ].astype(float)

    w = ordered.loc[
        complete,
        "survey_weight"
    ].astype(float)

    if len(y):

        scaled = w / w.max()

        expected_mean = float(
            y.mean()
        )

        expected_weighted = float(
            (y * scaled).sum()
            / scaled.sum()
        )

        expected_ess = kish_effective_sample_size(w)

    else:

        expected_mean = np.nan
        expected_weighted = np.nan
        expected_ess = np.nan

    _require(
        len(score_summary) == 1,
        "Unexpected score summary inventory."
    )

    observed = score_summary.iloc[0]

    _require(
        observed["score"] == "distress_score"
        and observed["data_origin"] == DATA_ORIGIN,
        "Score summary metadata mismatch."
    )

    _require(
        int(observed["domain_n"]) == len(frame)
        and int(observed["eligible_n"]) == len(y)
        and int(observed["excluded_n"])
        == len(frame) - len(y),
        "Score summary denominator mismatch."
    )

    _numeric_parity(
        [
            observed["unweighted_mean"],
            observed["weighted_mean"],
            observed["kish_effective_n"],
        ],
        [
            expected_mean,
            expected_weighted,
            expected_ess,
        ],
        "Score summary parity"
    )

    record("Weighted score summary parity")

    return {
        "prevalence": prevalence,
        "score": score_summary,
        "qa": pd.DataFrame(qa_records),
    }
