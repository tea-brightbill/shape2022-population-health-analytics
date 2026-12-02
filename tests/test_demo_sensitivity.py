"""Regression tests for the fixed synthetic sensitivity protocol."""

import numpy as np
import pandas as pd
import pytest

from demo.config import DATA_ORIGIN, OUTCOME, DemoConfig

from demo.modeling import (
    FEATURES,
    heldout_psus,
    prepare_partitions,
    run_modeling,
)

from demo.sensitivity import (
    NO_SDOH,
    PAIRS,
    REFERENCE,
    alternative_config,
    run_sensitivity,
    threshold_metrics,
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

    return run_sensitivity(
        population, config
    )


def test_output_contract(result):

    assert {
        k: len(v)
        for k, v in result.items()
    } == dict(
        scenarios=7,
        metrics=42,
        contrasts=24,
        thresholds=30,
        qa=10
    )

    assert result["qa"]["status"].eq("PASS").all()

    for table in result.values():

        assert table["data_origin"].eq(DATA_ORIGIN).all()

        assert "synthetic_id" not in table.columns


def test_reference_preserved(
    population, config, result
):

    original = run_modeling(
        population, config
    )["metrics"]

    ref = result["metrics"].loc[
        result["metrics"]["scenario"].eq(REFERENCE)
    ]

    key = [
        "model",
        "evaluation_weighting"
    ]

    a = original.set_index(
        key
    ).sort_index()

    b = ref.set_index(
        key
    ).sort_index()

    pd.testing.assert_frame_equal(
        a[b.columns.drop("scenario")],
        b.drop(columns="scenario"),
        check_exact=False,
        rtol=1e-12,
        atol=1e-12
    )


def test_feature_ablation_and_weighting(result):

    scenarios = result["scenarios"].set_index(
        "scenario"
    )

    assert scenarios.loc[
        "NO_SDOH", "feature_count"
    ] == 6

    assert set(NO_SDOH) == set(FEATURES) - {
        "food_insecurity",
        "care_barrier"
    }

    assert scenarios.loc[
        "AGE_CHRONIC_ONLY", "feature_count"
    ] == 2

    assert scenarios.loc[
        "UNWEIGHTED_FIT", "fit_weighting"
    ] == "UNWEIGHTED"

    assert scenarios.loc[
        "UNWEIGHTED_FIT", "feature_set"
    ] == scenarios.loc[
        REFERENCE, "feature_set"
    ]


def test_paired_contrast_arithmetic(result):

    metrics = result["metrics"].set_index([
        "scenario",
        "model",
        "evaluation_weighting"
    ])

    contrasts = result["contrasts"]

    assert set(zip(
        contrasts["scenario"],
        contrasts["reference_scenario"]
    )) == set(PAIRS)

    for row in contrasts.itertuples(index=False):

        a = metrics.loc[
            (
                row.scenario,
                row.model,
                row.evaluation_weighting
            )
        ]

        b = metrics.loc[
            (
                row.reference_scenario,
                row.model,
                row.evaluation_weighting
            )
        ]

        assert a["n"] == b["n"] == row.test_n

        assert row.delta_auroc == pytest.approx(
            a["auroc"] - b["auroc"]
        )

        assert row.delta_average_precision == pytest.approx(
            a["average_precision"] - b["average_precision"]
        )

        assert row.brier_improvement == pytest.approx(
            b["brier"] - a["brier"]
        )


def test_complete_case_comparison(
    population, config, result
):

    train, test, _ = prepare_partitions(
        population, config
    )

    scenarios = result["scenarios"].set_index(
        "scenario"
    )

    a = scenarios.loc[
        "IMPUTED_ON_CC_TEST"
    ]

    b = scenarios.loc[
        "COMPLETE_CASE_FIT"
    ]

    assert a["train_n"] == len(train)

    assert b["train_n"] == len(
        train.dropna(subset=list(FEATURES))
    )

    assert a["test_n"] == b["test_n"] == len(
        test.dropna(subset=list(FEATURES))
    )

    assert a["test_psus"] == b["test_psus"]

    assert b["train_n"] < a["train_n"]


def test_alternative_partition(
    population, config, result
):

    alt = alternative_config(config)

    assert alt.seed != config.seed

    assert alt.n == config.n

    assert alt.test_fraction == config.test_fraction

    assert heldout_psus(alt) != heldout_psus(config)

    scenarios = result["scenarios"].set_index(
        "scenario"
    )

    row = scenarios.loc[
        "ALTERNATE_PSU_SPLIT"
    ]

    assert row["model_seed"] == config.seed

    assert row["split_seed"] == alt.seed

    assert row["test_psu_n"] == scenarios.loc[
        REFERENCE, "test_psu_n"
    ]

    assert not result["contrasts"]["scenario"].eq(
        "ALTERNATE_PSU_SPLIT"
    ).any()


def test_hand_calculated_threshold():

    m = threshold_metrics(
        [0, 1, 0, 1],
        [.1, .9, .7, .4],
        [1, 2, 3, 4],
        .5
    )

    assert m["sensitivity"] == pytest.approx(2/6)

    assert m["specificity"] == pytest.approx(1/4)

    assert m["accuracy"] == pytest.approx(.3)

    assert m["gmean"] == pytest.approx(
        np.sqrt((2/6)*(1/4))
    )


def test_threshold_monotonic(result):

    for _, g in result["thresholds"].groupby([
        "model",
        "evaluation_weighting"
    ]):

        g = g.sort_values(
            "threshold"
        )

        assert (
            np.diff(g["sensitivity"]) <= 1e-12
        ).all()

        assert (
            np.diff(g["specificity"]) >= -1e-12
        ).all()


def test_repeat_and_nonmutation(
    population, config, result
):

    before = population.copy(deep=True)

    repeat = run_sensitivity(
        population.sample(
            frac=1,
            random_state=19
        ),
        config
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


def test_invalid_origin_rejected(
    population, config
):

    frame = population.copy(deep=True)

    frame.loc[0, "data_origin"] = "REAL"

    with pytest.raises(
        ValueError,
        match="data_origin"
    ):

        run_sensitivity(
            frame, config
        )
