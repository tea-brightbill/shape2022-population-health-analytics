"""Optional R survey inference with independent Python validation."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
import pandas as pd

from scipy.special import expit
from scipy.stats import t

from src.shape_utils import reconstruct_score

from .analytics import analyze_population
from .config import (
    DATA_ORIGIN,
    DISTRESS_ITEMS,
    OUTCOME,
    PSUS,
)
from .engineering import DOMAIN_SPECS
from .validation import validate_population


def find_rscript(explicit_path=None):
    """Resolve Rscript without changing PATH or installing software."""

    if explicit_path is not None:

        candidate = Path(explicit_path)

        if not candidate.is_file():
            raise FileNotFoundError(
                "Explicit Rscript path not found"
            )

        return str(candidate.resolve())

    discovered = (
        shutil.which("Rscript.exe")
        or shutil.which("Rscript")
    )

    if discovered:
        return discovered

    program_files = os.environ.get("ProgramFiles")

    if program_files:

        candidate = (
            Path(program_files)
            / "R" / "R-4.3.3"
            / "bin" / "Rscript.exe"
        )

        if candidate.is_file():
            return str(candidate)

    raise FileNotFoundError(
        "Rscript not found; provide its executable path"
    )


def _require(condition, message):

    if not condition:
        raise RuntimeError(message)


def _near(actual, expected, label):

    np.testing.assert_allclose(
        actual,
        expected,
        rtol=1e-8,
        atol=1e-10,
        err_msg=label
    )


def _domain_mask(frame, group, value):

    if group == "all":
        return pd.Series(True, index=frame.index)

    if group == "age_band":

        return (
            frame["age"].lt(65)
            if value == "18-64"
            else frame["age"].ge(65)
        )

    return frame[group].eq(
        int(value)
    ).fillna(False)


def _linearized_mean(frame, variable, scale):
    """Independent stratified PSU Taylor variance, without FPC."""

    if set(frame["psu"]) != set(PSUS):
        raise ValueError(
            "Insufficient synthetic PSU support"
        )

    y = frame[variable].to_numpy(dtype=float)

    w = frame["survey_weight"].to_numpy(dtype=float)

    w = w / w.max()

    mean = float(
        np.dot(w, y) / w.sum()
    )

    influence = (
        w * (y - mean) / w.sum()
    )

    cluster_totals = pd.DataFrame({
        "stratum": frame["stratum"].to_numpy(),
        "psu": frame["psu"].to_numpy(),
        "influence": influence,
    }).groupby(
        ["stratum", "psu"]
    )["influence"].sum()

    variance = 0.0

    for _, values in cluster_totals.groupby(level=0):

        u = values.to_numpy(dtype=float)

        m = len(u)

        if m < 2:
            raise ValueError(
                "Insufficient stratum support"
            )

        variance += (
            m / (m - 1)
            * np.square(u - u.mean()).sum()
        )

    return (
        mean * scale,
        variance * scale**2
    )


def run_survey(population, rscript=None):
    """Return aggregate survey results only after independent QA."""

    validate_population(population)

    executable = find_rscript(rscript)

    driver = Path(__file__).resolve().with_name(
        "survey_inference.R"
    )

    if not driver.is_file():
        raise FileNotFoundError(
            "Synthetic R driver missing"
        )

    frame = population.reset_index(
        drop=True
    ).copy(deep=True)

    descriptive = analyze_population(frame)

    with tempfile.TemporaryDirectory(
        prefix="shape09_synthetic_survey_"
    ) as temporary_directory:

        temporary = Path(temporary_directory)

        input_path = temporary / "synthetic_input.csv"

        estimate_path = temporary / "survey_estimates.csv"

        model_path = temporary / "survey_models.csv"

        frame.to_csv(
            input_path,
            index=False,
            encoding="utf-8",
            lineterminator="\n",
            float_format="%.17g",
            na_rep="NA"
        )

        process = subprocess.run(
            [
                executable,
                "--vanilla",
                str(driver),
                str(input_path),
                str(estimate_path),
                str(model_path),
            ],
            cwd=str(temporary),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180
        )

        if process.returncode != 0:

            raise RuntimeError(
                "R survey execution failed:\n"
                + process.stdout
                + process.stderr
            )

        _require(
            "SYNTHETIC_SURVEY_INFERENCE_COMPLETE"
            in process.stdout,
            "R completion marker missing"
        )

        estimates = pd.read_csv(estimate_path)

        models = pd.read_csv(model_path)

    # Temporary exchange files have now been removed.

    frame["distress_score"] = reconstruct_score(
        frame,
        DISTRESS_ITEMS,
        minimum_code=0,
        maximum_code=3
    )

    frame["age10"] = (
        frame["age"] - 50
    ) / 10

    specs = [
        (
            domain_id,
            variable,
            group,
            value,
            100,
            "percent"
        )
        for (
            domain_id,
            variable,
            group,
            value,
            _
        ) in DOMAIN_SPECS
    ]

    specs.append((
        "overall_distress_score",
        "distress_score",
        "all",
        "ALL",
        1,
        "score"
    ))

    _require(
        len(estimates) == 13
        and estimates["domain_id"].is_unique
        and set(estimates["domain_id"])
        == {spec[0] for spec in specs},
        "Unexpected survey estimate inventory"
    )

    _require(
        estimates["data_origin"].eq(DATA_ORIGIN).all()
        and models["data_origin"].eq(DATA_ORIGIN).all(),
        "Synthetic output classification mismatch"
    )

    estimate_index = estimates.set_index(
        "domain_id"
    )

    sql_prevalence = descriptive[
        "prevalence"
    ].set_index("domain_id")

    qa = []

    def record(label):

        qa.append({
            "check": label,
            "status": "PASS",
            "data_origin": DATA_ORIGIN,
        })

    for (
        domain_id,
        variable,
        group,
        value,
        scale,
        unit
    ) in specs:

        membership = _domain_mask(
            frame, group, value
        )

        domain = frame.loc[membership]

        eligible = domain.loc[
            domain[variable].notna()
        ]

        observed = estimate_index.loc[
            domain_id
        ]

        _require(
            observed["variable"] == variable
            and observed["unit"] == unit
            and observed["domain_n"] == len(domain)
            and observed["eligible_n"] == len(eligible)
            and observed["excluded_n"]
                == len(domain) - len(eligible)
            and observed["design_df"] == 12,
            f"{domain_id}: metadata or denominator mismatch"
        )

        mean, variance = _linearized_mean(
            eligible,
            variable,
            scale
        )

        if scale == 100:

            sql_point = sql_prevalence.loc[
                domain_id,
                "weighted_pct"
            ]

        else:

            sql_point = descriptive[
                "score"
            ].iloc[0]["weighted_mean"]

        _near(
            observed["estimate"],
            sql_point,
            domain_id + ": SQL point estimate"
        )

        se = np.sqrt(variance)

        critical = t.ppf(
            0.975, df=12
        )

        _near(
            [
                observed["estimate"],
                observed["variance"],
                observed["se"],
                observed["ci_low"],
                observed["ci_high"],
            ],
            [
                mean,
                variance,
                se,
                mean - critical * se,
                mean + critical * se,
            ],
            domain_id + ": Taylor inference"
        )

        expected_status = (
            "OK"
            if observed["se"] > 0
            else "ZERO_VARIANCE"
        )

        _require(
            observed["status"] == expected_status,
            domain_id + ": invalid status"
        )

        record(
            "Survey point and variance parity: " + domain_id
        )


    # Independently verify both survey regression models.

    model_features = {
        "CRUDE_COMMON_CC": [
            "food_insecurity"
        ],
        "ADJUSTED_COMMON_CC": [
            "food_insecurity",
            "age10",
            "care_barrier",
            "chronic_condition",
        ],
    }

    common_variables = [
        OUTCOME,
        *model_features["ADJUSTED_COMMON_CC"]
    ]

    common = frame.dropna(
        subset=common_variables
    )

    _require(
        len(models) == 7
        and not models.duplicated(
            ["model_id", "term"]
        ).any()
        and set(models["model_id"])
        == set(model_features),
        "Unexpected model output inventory"
    )

    y = common[OUTCOME].to_numpy(dtype=float)

    w = common["survey_weight"].to_numpy(dtype=float)

    w = w / w.sum()

    for model_id, features in model_features.items():

        terms = ["(Intercept)", *features]

        result = models.loc[
            models["model_id"].eq(model_id)
        ].set_index("term")

        _require(
            set(result.index) == set(terms),
            model_id + ": unexpected coefficient names"
        )

        result = result.loc[terms]

        expected_df = 12 - len(features)

        _require(
            result["model_n"].eq(len(common)).all()
            and result["design_df"].eq(12).all()
            and result["residual_df"].eq(expected_df).all(),
            model_id + ": model denominator or df mismatch"
        )

        beta = result["coefficient"].to_numpy(dtype=float)

        se = result["se"].to_numpy(dtype=float)

        X = np.column_stack([
            np.ones(len(common)),
            common[features].to_numpy(dtype=float)
        ])

        _require(
            np.linalg.matrix_rank(X) == len(terms)
            and np.isfinite(beta).all()
            and np.isfinite(se).all()
            and (se > 0).all(),
            model_id + ": invalid regression parameters"
        )

        fitted = expit(X @ beta)

        # The survey-weighted logistic score equations
        # must be approximately zero at convergence.

        gradient = X.T @ (
            w * (y - fitted)
        )

        _require(
            np.max(np.abs(gradient)) < 1e-6,
            model_id + ": weighted score equation failure"
        )

        critical = t.ppf(
            0.975,
            df=expected_df
        )

        low = beta - critical * se
        high = beta + critical * se

        _near(
            result["ci_low"], low,
            model_id + ": coefficient lower CI"
        )

        _near(
            result["ci_high"], high,
            model_id + ": coefficient upper CI"
        )

        _near(
            result["odds_ratio"], np.exp(beta),
            model_id + ": odds ratios"
        )

        _near(
            result["or_ci_low"], np.exp(low),
            model_id + ": OR lower CI"
        )

        _near(
            result["or_ci_high"], np.exp(high),
            model_id + ": OR upper CI"
        )

        _near(
            result["p_value"],
            2 * t.sf(
                np.abs(beta / se),
                df=expected_df
            ),
            model_id + ": p-values"
        )

        record(
            "Regression score and inference arithmetic: "
            + model_id
        )


    # Independently verify the crude food insecurity OR
    # against weighted event/non-event totals.

    weighted_odds = []

    for value in (0, 1):

        group = common.loc[
            common["food_insecurity"].eq(value)
        ]

        event = group[OUTCOME].eq(1)

        positive_weight = group.loc[
            event, "survey_weight"
        ].sum()

        negative_weight = group.loc[
            ~event, "survey_weight"
        ].sum()

        _require(
            positive_weight > 0
            and negative_weight > 0,
            "Crude odds ratio lacks support"
        )

        weighted_odds.append(
            positive_weight / negative_weight
        )

    expected_or = (
        weighted_odds[1] / weighted_odds[0]
    )

    observed_or = models.loc[
        models["model_id"].eq("CRUDE_COMMON_CC")
        & models["term"].eq("food_insecurity"),
        "odds_ratio"
    ].iloc[0]

    np.testing.assert_allclose(
        observed_or,
        expected_or,
        rtol=1e-6,
        atol=1e-8
    )

    record("Crude OR weighted contingency-table parity")

    return {
        "estimates": estimates,
        "models": models,
        "qa": pd.DataFrame(qa),
    }
