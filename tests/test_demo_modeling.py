"""Regression tests for synthetic predictive modeling and leakage control."""

import numpy as np
import pandas as pd
import pytest

from demo.config import (
    DATA_ORIGIN,
    OUTCOME,
    DemoConfig,
)

from demo.modeling import (
    FEATURES,
    MODELS,
    evaluate_predictions,
    fit_predict,
    heldout_psus,
    prepare_partitions,
    run_modeling,
)

from demo.synthetic_data import generate_population


@pytest.fixture(scope="module")
def config():

    return DemoConfig()


@pytest.fixture(scope="module")
def population(config):

    return generate_population(config)


@pytest.fixture(scope="module")
def result(population, config):

    return run_modeling(
        population, config
    )


def test_default_cluster_split(population, config):

    train, test, split = prepare_partitions(
        population, config
    )

    assert split["assigned_n"].tolist() == [
        1500, 500
    ]

    assert split["psu_n"].tolist() == [
        12, 4
    ]

    assert split["eligible_n"].sum() == 1912

    assert split["excluded_n"].sum() == 88

    assert not set(train["psu"]) & set(test["psu"])

    assert not (
        set(train["synthetic_id"])
        & set(test["synthetic_id"])
    )

    assert set(train["stratum"]) == {1, 2, 3, 4}

    assert set(test["stratum"]) == {1, 2, 3, 4}


@pytest.mark.parametrize(
    "fraction,expected_count",
    [
        (0.1, 4),
        (0.25, 4),
        (0.375, 6),
        (0.5, 8),
    ]
)
def test_supported_partition_allocations(
    fraction, expected_count
):

    config = DemoConfig(
        test_fraction=fraction
    )

    selected = heldout_psus(config)

    assert len(selected) == expected_count

    assert len(set(selected)) == expected_count

    assert selected == heldout_psus(config)

    assert {
        (psu - 1) // 4 + 1
        for psu in selected
    } == {1, 2, 3, 4}

    for s in range(1, 5):

        count = sum(
            (psu - 1) // 4 + 1 == s
            for psu in selected
        )

        assert 1 <= count < 4


def test_hand_calculated_weighted_metrics():

    y = [0, 1, 0, 1]
    p = [0.1, 0.9, 0.7, 0.4]
    w = [1, 2, 3, 4]

    metrics = evaluate_predictions(y, p, w)

    assert metrics["event_rate"] == pytest.approx(0.6)

    assert metrics["accuracy"] == pytest.approx(0.3)

    assert metrics["sensitivity"] == pytest.approx(2 / 6)

    assert metrics["specificity"] == pytest.approx(1 / 4)

    assert metrics["brier"] == pytest.approx(0.294)

    assert metrics["gmean"] == pytest.approx(
        np.sqrt((2 / 6) * (1 / 4))
    )


def test_modeling_output_contract(result):

    assert set(result) == {
        "split", "metrics", "calibration", "qa"
    }

    metrics = result["metrics"]

    assert len(metrics) == 6

    assert set(metrics["model"]) == set(MODELS)

    assert set(metrics["evaluation_weighting"]) == {
        "UNWEIGHTED",
        "SURVEY_WEIGHTED",
    }

    assert metrics["threshold"].eq(0.5).all()

    baseline = metrics.loc[
        metrics["model"].eq("PREVALENCE_BASELINE")
    ]

    np.testing.assert_allclose(
        baseline["auroc"],
        0.5
    )

    np.testing.assert_allclose(
        baseline["average_precision"],
        baseline["event_rate"]
    )

    assert len(result["qa"]) == 8

    assert result["qa"]["status"].eq("PASS").all()

    for table in result.values():

        assert table["data_origin"].eq(
            DATA_ORIGIN
        ).all()

        assert "synthetic_id" not in table.columns


def test_determinism_order_and_nonmutation(
    population, config, result
):

    before = population.copy(deep=True)

    reordered = population.sample(
        frac=1,
        random_state=41
    )

    repeat = run_modeling(
        reordered, config
    )

    for key in result:

        pd.testing.assert_frame_equal(
            result[key],
            repeat[key],
            check_exact=False,
            rtol=1e-12,
            atol=1e-12
        )

    pd.testing.assert_frame_equal(
        population,
        before,
        check_exact=True
    )


def test_heldout_data_cannot_change_training(
    population, config
):

    train, test, _ = prepare_partitions(
        population, config
    )

    original = fit_predict(
        train, test, config
    )

    changed = test.copy(deep=True)

    # Alter all held-out outcomes and weights.
    # These must not affect model fitting.

    changed[OUTCOME] = 1 - changed[OUTCOME]

    changed["survey_weight"] *= 100

    # Alter one held-out predictor record.
    # Predictions for other records must not change.

    changed.loc[
        changed.index[-1],
        "age"
    ] = 85

    changed.loc[
        changed.index[-1],
        "food_insecurity"
    ] = np.nan

    modified = fit_predict(
        train, changed, config
    )

    for model in MODELS:

        np.testing.assert_array_equal(
            original[model][:-1],
            modified[model][:-1]
        )


def test_forbidden_feature_rejected(
    population, config
):

    train, test, _ = prepare_partitions(
        population, config
    )

    with pytest.raises(
        ValueError,
        match="feature allowlist"
    ):

        fit_predict(
            train,
            test,
            config,
            features=(*FEATURES, OUTCOME)
        )


def test_overlapping_psus_rejected(
    population, config
):

    train, test, _ = prepare_partitions(
        population, config
    )

    overlapping = pd.concat([
        test,
        train.iloc[[0]]
    ])

    with pytest.raises(
        ValueError,
        match="PSU overlap"
    ):

        fit_predict(
            train,
            overlapping,
            config
        )


def test_missing_outcome_population_rejected(
    population, config
):

    invalid = population.copy(deep=True)

    invalid[OUTCOME] = np.nan

    with pytest.raises(
        ValueError,
        match="both outcome classes required"
    ):

        prepare_partitions(
            invalid,
            config
        )
