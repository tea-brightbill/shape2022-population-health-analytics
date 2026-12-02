"""SQL-Python parity and synthetic analytical regression tests."""

import numpy as np
import pandas as pd
import pytest

from demo.analytics import analyze_population
from demo.config import (
    DATA_ORIGIN,
    DISTRESS_ITEMS,
    OUTCOME,
    DemoConfig,
)
from demo.engineering import build_database
from demo.synthetic_data import generate_population


@pytest.fixture(scope="module")
def population():

    return generate_population(
        DemoConfig()
    )


def get_domain(result, domain_id):

    return result["prevalence"].set_index(
        "domain_id"
    ).loc[domain_id]


def test_relational_inventory(population):

    connection = build_database(population)

    try:

        raw_n = connection.execute(
            "SELECT COUNT(*) FROM raw.respondent"
        ).fetchone()[0]

        curated_n = connection.execute(
            "SELECT COUNT(*) FROM curated.respondent"
        ).fetchone()[0]

        domain_n = connection.execute(
            "SELECT COUNT(*) FROM analysis.domain_registry"
        ).fetchone()[0]

        assert raw_n == curated_n == 2000
        assert domain_n == 12

    finally:

        connection.close()


def test_default_outcome_contract(population):

    result = analyze_population(population)

    row = get_domain(
        result,
        "overall_" + OUTCOME
    )

    assert row["domain_n"] == 2000
    assert row["eligible_n"] == 1912
    assert row["excluded_n"] == 88
    assert row["positive_n"] == 496

    assert row["unweighted_pct"] == pytest.approx(
        100 * 496 / 1912
    )

    assert len(result["prevalence"]) == 12
    assert len(result["score"]) == 1
    assert len(result["qa"]) == 14

    assert result["qa"]["status"].eq(
        "PASS"
    ).all()

    for table in result.values():

        assert table["data_origin"].eq(
            DATA_ORIGIN
        ).all()


def test_hand_calculated_weighted_prevalence(population):

    frame = population.copy(deep=True)

    frame[OUTCOME] = np.nan
    frame["survey_weight"] = 1.0

    frame.loc[0, OUTCOME] = 0.0
    frame.loc[1, OUTCOME] = 1.0

    frame.loc[1, "survey_weight"] = 3.0

    row = get_domain(
        analyze_population(frame),
        "overall_" + OUTCOME
    )

    assert row["eligible_n"] == 2
    assert row["positive_n"] == 1
    assert row["excluded_n"] == 1998

    assert row["unweighted_pct"] == pytest.approx(50)
    assert row["weighted_pct"] == pytest.approx(75)
    assert row["difference_pp"] == pytest.approx(25)

    assert row["kish_effective_n"] == pytest.approx(
        16 / 10
    )


def test_all_outcomes_missing(population):

    frame = population.copy(deep=True)
    frame[OUTCOME] = np.nan

    row = get_domain(
        analyze_population(frame),
        "overall_" + OUTCOME
    )

    assert row["eligible_n"] == 0
    assert row["positive_n"] == 0
    assert row["excluded_n"] == len(frame)

    assert pd.isna(row["weighted_pct"])
    assert pd.isna(row["unweighted_pct"])
    assert pd.isna(row["kish_effective_n"])


def test_empty_subgroup_retained(population):

    frame = population.copy(deep=True)
    frame["food_insecurity"] = np.nan

    result = analyze_population(frame)

    assert len(result["prevalence"]) == 12

    for value in (0, 1):

        row = get_domain(
            result,
            f"poor_health_food_insecurity_{value}"
        )

        assert row["domain_n"] == 0
        assert row["eligible_n"] == 0
        assert row["excluded_n"] == 0
        assert pd.isna(row["weighted_pct"])


def test_score_requires_all_four_items(population):

    frame = population.copy(deep=True)

    for name in DISTRESS_ITEMS:

        frame[name] = np.nan

    frame.loc[
        0,
        list(DISTRESS_ITEMS)
    ] = [0.0, 1.0, 2.0, 3.0]

    frame.loc[
        1,
        list(DISTRESS_ITEMS[:3])
    ] = [3.0, 3.0, 3.0]

    score = analyze_population(
        frame
    )["score"].iloc[0]

    assert score["eligible_n"] == 1
    assert score["excluded_n"] == 1999

    assert score["unweighted_mean"] == pytest.approx(6)
    assert score["weighted_mean"] == pytest.approx(6)
    assert score["kish_effective_n"] == pytest.approx(1)


def test_all_scores_missing(population):

    frame = population.copy(deep=True)

    for name in DISTRESS_ITEMS:

        frame[name] = np.nan

    score = analyze_population(
        frame
    )["score"].iloc[0]

    assert score["eligible_n"] == 0
    assert score["excluded_n"] == 2000
    assert pd.isna(score["weighted_mean"])
    assert pd.isna(score["kish_effective_n"])


def test_weight_scale_invariance(population):

    baseline = analyze_population(population)

    frame = population.copy(deep=True)

    frame["survey_weight"] = (
        frame["survey_weight"] * 10
    )

    scaled = analyze_population(frame)

    for key in ("prevalence", "score"):

        pd.testing.assert_frame_equal(
            baseline[key],
            scaled[key],
            check_exact=False,
            rtol=1e-10,
            atol=1e-10
        )


def test_determinism_and_nonmutation(population):

    before = population.copy(deep=True)

    first = analyze_population(population)
    second = analyze_population(population)

    for key in first:

        pd.testing.assert_frame_equal(
            first[key],
            second[key],
            check_exact=True
        )

    pd.testing.assert_frame_equal(
        before,
        population,
        check_exact=True
    )


def test_invalid_population_rejected(population):

    frame = population.copy(deep=True)
    frame.loc[0, "data_origin"] = "REAL"

    with pytest.raises(
        ValueError,
        match="data_origin"
    ):

        analyze_population(frame)


def test_missing_exposure_denominator(population):

    result = analyze_population(population)

    eligible_exposure_n = 0

    for value in (0, 1):

        row = get_domain(
            result,
            f"poor_health_food_insecurity_{value}"
        )

        eligible_exposure_n += int(
            row["domain_n"]
        )

    assert eligible_exposure_n == 1901

    overall = get_domain(
        result,
        "overall_" + OUTCOME
    )

    assert overall["domain_n"] == 2000
