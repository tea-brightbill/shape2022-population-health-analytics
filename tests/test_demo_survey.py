"""Complex-survey and regression integration tests."""

import numpy as np
import pandas as pd
import pytest

from demo.config import DATA_ORIGIN, OUTCOME, DemoConfig

from demo.synthetic_data import generate_population

from demo.survey import find_rscript, run_survey


@pytest.fixture(scope="module")
def population():

    return generate_population(
        DemoConfig()
    )


@pytest.fixture(scope="module")
def executable():

    try:
        return find_rscript()

    except FileNotFoundError:
        pytest.skip("Optional R runtime unavailable")


@pytest.fixture(scope="module")
def result(population, executable):

    return run_survey(
        population,
        rscript=executable
    )


def test_survey_output_contract(result):

    assert len(result["estimates"]) == 13
    assert len(result["models"]) == 7
    assert len(result["qa"]) == 16

    assert result["qa"]["status"].eq("PASS").all()

    for table in result.values():
        assert table["data_origin"].eq(DATA_ORIGIN).all()


def test_default_prevalence_and_score(result):

    estimates = result["estimates"].set_index(
        "domain_id"
    )

    outcome = estimates.loc[
        "overall_" + OUTCOME
    ]

    score = estimates.loc[
        "overall_distress_score"
    ]

    assert outcome["eligible_n"] == 1912

    assert outcome["estimate"] == pytest.approx(
        26.331933,
        abs=0.000001
    )

    assert score["eligible_n"] == 1701

    assert score["estimate"] == pytest.approx(
        5.701681,
        abs=0.000001
    )

    assert outcome["design_df"] == 12

    assert outcome["ci_low"] < outcome["estimate"]

    assert outcome["ci_high"] > outcome["estimate"]

    assert outcome["se"] > 0


def test_models_share_complete_case_domain(
    population, result
):

    expected_n = population.dropna(
        subset=[
            OUTCOME,
            "food_insecurity",
            "care_barrier",
            "chronic_condition",
            "age",
        ]
    ).shape[0]

    models = result["models"]

    assert models["model_n"].eq(
        expected_n
    ).all()

    assert set(
        models["residual_df"]
    ) == {8, 11}

    assert models["odds_ratio"].gt(0).all()

    assert models["p_value"].between(0, 1).all()


def test_determinism_and_nonmutation(
    population, executable, result
):

    before = population.copy(deep=True)

    repeat = run_survey(
        population,
        rscript=executable
    )

    for key in result:

        pd.testing.assert_frame_equal(
            result[key],
            repeat[key],
            check_exact=False,
            rtol=1e-10,
            atol=1e-10
        )

    pd.testing.assert_frame_equal(
        population,
        before,
        check_exact=True
    )


def test_invalid_population_rejected(population):

    invalid = population.copy(deep=True)

    invalid.loc[0, "data_origin"] = "REAL"

    with pytest.raises(
        ValueError,
        match="data_origin"
    ):
        run_survey(invalid)


def test_sparse_domain_rejected(
    population, executable
):

    sparse = population.copy(deep=True)

    sparse["food_insecurity"] = np.nan

    with pytest.raises(
        RuntimeError,
        match="insufficient synthetic PSU support"
    ):
        run_survey(
            sparse,
            rscript=executable
        )
