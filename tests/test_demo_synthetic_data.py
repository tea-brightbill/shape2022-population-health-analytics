"""Regression tests for independent fictional population generation."""

import numpy as np
import pandas as pd
import pytest

from demo.config import (
    BINARY_PREDICTORS,
    COLUMNS,
    DATA_ORIGIN,
    DISTRESS_ITEMS,
    OUTCOME,
    PSUS,
    DemoConfig,
)

from demo.synthetic_data import generate_population
from demo.validation import validate_population


@pytest.fixture(scope="module")
def population():

    return generate_population(
        DemoConfig()
    )


@pytest.mark.parametrize(
    "n", [500, 2000, 100000]
)
def test_population_sizes(n):

    frame = generate_population(
        DemoConfig(n=n)
    )

    validate_population(
        frame,
        expected_n=n
    )

    assert len(frame) == n


def test_same_seed_reproducible(population):

    pd.testing.assert_frame_equal(
        population,
        generate_population(DemoConfig()),
        check_exact=True
    )


def test_different_seed_changes_data(population):

    other = generate_population(
        DemoConfig(seed=2027)
    )

    assert not population["age"].equals(
        other["age"]
    )


def test_balanced_psu_coverage(population):

    counts = population.groupby("psu").size()

    assert set(counts.index) == set(PSUS)

    assert counts.max() - counts.min() <= 1


def test_schema_and_provenance(population):

    assert tuple(population.columns) == COLUMNS

    assert population["synthetic_id"].is_unique

    assert population["data_origin"].eq(
        DATA_ORIGIN
    ).all()


def test_controlled_missingness(population):

    nullable = [
        *BINARY_PREDICTORS,
        *DISTRESS_ITEMS,
        OUTCOME
    ]

    for name in nullable:

        rate = population[name].isna().mean()

        assert 0 < rate < 0.15

    assert not population.drop(
        columns=nullable
    ).isna().any().any()


def test_heterogeneous_positive_weights(population):

    weights = population["survey_weight"]

    assert np.isfinite(weights).all()
    assert weights.gt(0).all()
    assert weights.nunique() > 1


def test_outcome_has_both_classes(population):

    assert set(
        population[OUTCOME].dropna()
    ) == {0, 1}


def test_intended_associations():

    frame = generate_population(
        DemoConfig(n=10000)
    )

    chronic = frame.groupby(
        frame["age"] >= 65
    )["chronic_condition"].mean()

    care = frame.groupby(
        "food_insecurity"
    )["care_barrier"].mean()

    assert chronic.loc[True] > chronic.loc[False]

    assert care.loc[1.0] > care.loc[0.0]

    assert frame[list(DISTRESS_ITEMS)].corr().loc[
        DISTRESS_ITEMS[0],
        DISTRESS_ITEMS[1]
    ] > 0.2


def test_wrong_config_type():

    with pytest.raises(
        TypeError,
        match="DemoConfig"
    ):

        generate_population(
            {"seed": 2026}
        )


def test_global_random_state_unchanged():

    before = np.random.get_state()

    generate_population(
        DemoConfig(n=500)
    )

    after = np.random.get_state()

    assert before[0] == after[0]

    np.testing.assert_array_equal(
        before[1],
        after[1]
    )

    assert before[2:] == after[2:]
