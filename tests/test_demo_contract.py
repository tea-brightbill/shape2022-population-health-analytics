"""Regression tests for the synthetic demonstration configuration and schema."""

from dataclasses import FrozenInstanceError

import numpy as np
import pandas as pd
import pytest

from demo.config import (
    COLUMNS,
    DATA_ORIGIN,
    DemoConfig,
    PSUS,
)

from demo.validation import validate_population


@pytest.fixture
def population():

    rows = []

    for psu in PSUS:

        rows.append((
            f"SYN-{psu:06d}",
            DATA_ORIGIN,
            (psu - 1) // 4 + 1,
            psu,
            1.0 + psu / 10,
            40,
            0,
            1,
            0,
            1,
            2,
            0,
            3,
            1,
        ))

    return pd.DataFrame(
        rows,
        columns=COLUMNS
    )


def test_config_defaults_and_immutability():

    config = DemoConfig()

    assert (
        config.seed,
        config.n,
        config.test_fraction
    ) == (2026, 2000, 0.25)

    with pytest.raises(FrozenInstanceError):
        config.seed = 2


@pytest.mark.parametrize("kwargs", [
    {"seed": -1},
    {"seed": 2**32},
    {"seed": True},
    {"n": 499},
    {"n": 100001},
    {"n": 500.5},
    {"test_fraction": 0.0},
    {"test_fraction": float("nan")},
])
def test_invalid_config(kwargs):

    with pytest.raises(ValueError):
        DemoConfig(**kwargs)


def test_valid_population_and_missingness(population):

    population["food_insecurity"] = (
        population["food_insecurity"].astype(float)
    )

    population.loc[0, "food_insecurity"] = np.nan

    population["poor_self_rated_health"] = (
        population["poor_self_rated_health"].astype(float)
    )

    population.loc[1, "poor_self_rated_health"] = np.nan

    before = population.copy(deep=True)

    validate_population(
        population,
        expected_n=16
    )

    pd.testing.assert_frame_equal(
        population,
        before
    )


@pytest.mark.parametrize("column,value,message", [
    ("synthetic_id", "SYN-000002", "synthetic_id"),
    ("data_origin", "REAL", "data_origin"),
    ("stratum", 2, "psu"),
    ("survey_weight", 0.0, "survey_weight"),
    ("survey_weight", np.inf, "survey_weight"),
    ("age", 17, "age"),
    ("food_insecurity", 2, "food_insecurity"),
    ("distress_item_1", 4, "distress_item_1"),
    ("poor_self_rated_health", 2, "poor_self_rated_health"),
])
def test_invalid_population_values(
    population,
    column,
    value,
    message
):

    population.loc[0, column] = value

    with pytest.raises(
        ValueError,
        match=message
    ):
        validate_population(population)


def test_invalid_columns(population):

    with pytest.raises(
        ValueError,
        match="columns"
    ):
        validate_population(
            population.assign(extra=1)
        )


def test_incomplete_design(population):

    with pytest.raises(
        ValueError,
        match="coverage"
    ):
        validate_population(
            population.iloc[1:]
        )


def test_wrong_population_size(population):

    with pytest.raises(
        ValueError,
        match="size"
    ):
        validate_population(
            population,
            expected_n=17
        )
