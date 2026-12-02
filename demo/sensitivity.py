"""Prespecified descriptive sensitivity analyses on fictional survey data."""

import numpy as np
import pandas as pd

from .config import DATA_ORIGIN, OUTCOME, DemoConfig
from .modeling import (
    FEATURES, MODELS, THRESHOLD, evaluate_predictions,
    fit_predict, heldout_psus, prepare_partitions,
)

REFERENCE = "REFERENCE"
THRESHOLDS = (0.20, 0.35, 0.50, 0.65, 0.80)
REDUCED = ("age", "chronic_condition")

NO_SDOH = tuple(f for f in FEATURES if f not in (
    "food_insecurity", "care_barrier"
))

PAIRS = (
    ("UNWEIGHTED_FIT", REFERENCE),
    ("AGE_CHRONIC_ONLY", REFERENCE),
    ("NO_SDOH", REFERENCE),
    ("COMPLETE_CASE_FIT", "IMPUTED_ON_CC_TEST"),
)


def require(ok, message):

    if not ok:
        raise ValueError(message)


def alternative_config(config):

    """Change only the partition seed; never examine health outcomes."""

    original = heldout_psus(config)

    for offset in range(1, 33):

        candidate = DemoConfig(
            n=config.n,
            seed=(config.seed + offset) % (2**32),
            test_fraction=config.test_fraction,
        )

        if heldout_psus(candidate) != original:

            return candidate

    raise ValueError(
        "No distinct alternative PSU allocation found"
    )


def weight_sets(test):

    return (
        ("UNWEIGHTED", np.ones(len(test))),
        (
            "SURVEY_WEIGHTED",
            test["survey_weight"].to_numpy(dtype=float)
        ),
    )


def threshold_metrics(y, p, w, threshold):

    y, p, w = (
        np.asarray(a, dtype=float)
        for a in (y, p, w)
    )

    require(
        y.ndim == 1
        and y.shape == p.shape == w.shape
        and set(y) == {0, 1},
        "Invalid threshold evaluation labels"
    )

    require(
        np.isfinite(p).all()
        and ((p >= 0) & (p <= 1)).all()
        and np.isfinite(w).all()
        and (w > 0).all()
        and 0 <= threshold <= 1,
        "Invalid threshold inputs"
    )

    w = w / w.sum()

    predicted = p >= threshold

    sensitivity = (
        w[(y == 1) & predicted].sum()
        / w[y == 1].sum()
    )

    specificity = (
        w[(y == 0) & ~predicted].sum()
        / w[y == 0].sum()
    )

    return dict(
        sensitivity=sensitivity,
        specificity=specificity,
        accuracy=w[predicted == y].sum(),
        balanced_accuracy=(sensitivity + specificity) / 2,
        gmean=np.sqrt(sensitivity * specificity),
    )


def run_sensitivity(population, config):

    """Return aggregate scenario, paired contrast, threshold and QA tables."""

    train, test, _ = prepare_partitions(
        population, config
    )

    alt = alternative_config(config)

    alt_train, alt_test, _ = prepare_partitions(
        population, alt
    )

    train_cc = train.dropna(
        subset=list(FEATURES)
    )

    cc_mask = (
        test[list(FEATURES)]
        .notna()
        .all(axis=1)
        .to_numpy()
    )

    test_cc = test.loc[cc_mask].copy()

    for name, frame in (
        ("CC development", train_cc),
        ("CC test", test_cc)
    ):

        require(
            set(frame[OUTCOME]) == {0, 1},
            name + ": both classes required"
        )

    require(
        set(train_cc["psu"]) == set(train["psu"])
        and set(test_cc["psu"]) == set(test["psu"]),
        "Complete-case PSU support lost"
    )

    reference = fit_predict(
        train, test, config
    )

    scenarios = []
    metric_rows = []
    thresholds = []
    contrasts = []

    cohorts = {}


    def add(
        name,
        dev,
        evaluation,
        probabilities,
        features,
        weighted,
        cohort,
        split_seed,
        handling
    ):

        require(
            not set(dev["psu"]) & set(evaluation["psu"])
            and not set(dev["synthetic_id"])
            & set(evaluation["synthetic_id"]),
            name + ": partition overlap"
        )

        cohorts[name] = tuple(
            evaluation["synthetic_id"]
        )

        scenarios.append(dict(
            scenario=name,
            evaluation_cohort=cohort,
            split_seed=split_seed,
            model_seed=config.seed,
            train_n=len(dev),
            test_n=len(evaluation),
            train_positive_n=int(dev[OUTCOME].sum()),
            test_positive_n=int(evaluation[OUTCOME].sum()),
            train_psu_n=dev["psu"].nunique(),
            test_psu_n=evaluation["psu"].nunique(),

            test_psus=",".join(
                map(
                    str,
                    sorted(evaluation["psu"].unique())
                )
            ),

            fit_weighting=(
                "SURVEY_WEIGHTED"
                if weighted
                else "UNWEIGHTED"
            ),

            feature_count=len(features),
            feature_set=",".join(features),
            missing_data_handling=handling,
            data_origin=DATA_ORIGIN,
        ))

        y = evaluation[OUTCOME].to_numpy(
            dtype=int
        )

        for model in MODELS:

            for weighting, w in weight_sets(evaluation):

                metric_rows.append(dict(
                    scenario=name,
                    model=model,
                    evaluation_weighting=weighting,

                    **evaluate_predictions(
                        y,
                        probabilities[model],
                        w
                    ),

                    data_origin=DATA_ORIGIN,
                ))


    # Primary reference.

    add(
        REFERENCE,
        train,
        test,
        reference,
        FEATURES,
        True,
        "PRIMARY_TEST",
        config.seed,
        "TRAIN_MEDIAN_IMPUTATION"
    )


    # Controlled fitting-weight and feature experiments.

    for name, features, weighted in (
        ("UNWEIGHTED_FIT", FEATURES, False),
        ("AGE_CHRONIC_ONLY", REDUCED, True),
        ("NO_SDOH", NO_SDOH, True),
    ):

        p = fit_predict(
            train,
            test,
            config,
            weighted_fit=weighted,
            features=features
        )

        add(
            name,
            train,
            test,
            p,
            features,
            weighted,
            "PRIMARY_TEST",
            config.seed,
            "TRAIN_MEDIAN_IMPUTATION"
        )


    # Restrict the original model predictions to the
    # exact complete-case test population.
    # No model is refitted for this reference.

    add(
        "IMPUTED_ON_CC_TEST",
        train,
        test_cc,
        {
            m: reference[m][cc_mask]
            for m in MODELS
        },
        FEATURES,
        True,
        "PRIMARY_CC_TEST",
        config.seed,
        "FULL_TRAIN_RESTRICTED_TEST"
    )


    # Fit using only complete development records,
    # then evaluate on the same complete-case test set.

    add(
        "COMPLETE_CASE_FIT",
        train_cc,
        test_cc,

        fit_predict(
            train_cc,
            test_cc,
            config
        ),

        FEATURES,
        True,
        "PRIMARY_CC_TEST",
        config.seed,
        "COMPLETE_CASE_TRAIN_AND_TEST"
    )


    # Change partition allocation only.
    # Preserve the original model seed.

    add(
        "ALTERNATE_PSU_SPLIT",
        alt_train,
        alt_test,

        fit_predict(
            alt_train,
            alt_test,
            config
        ),

        FEATURES,
        True,
        "ALTERNATE_TEST",
        alt.seed,
        "TRAIN_MEDIAN_IMPUTATION"
    )

    scenario_table = pd.DataFrame(
        scenarios
    )

    metrics = pd.DataFrame(
        metric_rows
    )

    index = metrics.set_index([
        "scenario",
        "model",
        "evaluation_weighting"
    ])


    # Paired comparisons require identical
    # test respondent identifiers and denominators.

    for variant, comparison in PAIRS:

        require(
            cohorts[variant] == cohorts[comparison],
            variant + ": paired test IDs differ"
        )

        for model in MODELS:

            for weighting, _ in weight_sets(test):

                a = index.loc[
                    (variant, model, weighting)
                ]

                b = index.loc[
                    (comparison, model, weighting)
                ]

                require(
                    a["n"] == b["n"]
                    and a["positive_n"] == b["positive_n"]
                    and np.isclose(
                        a["event_rate"],
                        b["event_rate"]
                    ),
                    "Paired denominator mismatch"
                )

                contrasts.append(dict(
                    scenario=variant,
                    reference_scenario=comparison,
                    model=model,
                    evaluation_weighting=weighting,
                    test_n=int(a["n"]),

                    delta_auroc=(
                        a["auroc"] - b["auroc"]
                    ),

                    delta_average_precision=(
                        a["average_precision"]
                        - b["average_precision"]
                    ),

                    brier_improvement=(
                        b["brier"] - a["brier"]
                    ),

                    data_origin=DATA_ORIGIN,
                ))


    # Fixed threshold sensitivity.
    # No model refitting or threshold optimization.

    y = test[OUTCOME].to_numpy(
        dtype=int
    )

    for model in MODELS:

        for weighting, w in weight_sets(test):

            for threshold in THRESHOLDS:

                thresholds.append(dict(
                    model=model,
                    evaluation_weighting=weighting,
                    threshold=threshold,
                    test_n=len(test),

                    **threshold_metrics(
                        y,
                        reference[model],
                        w,
                        threshold
                    ),

                    data_origin=DATA_ORIGIN,
                ))

    threshold_table = pd.DataFrame(
        thresholds
    )

    contrast_table = pd.DataFrame(
        contrasts
    )

    fields = [
        "sensitivity",
        "specificity",
        "accuracy",
        "balanced_accuracy",
        "gmean"
    ]

    at_primary = threshold_table.loc[
        threshold_table["threshold"].eq(THRESHOLD)
    ]

    ref = metrics.loc[
        metrics["scenario"].eq(REFERENCE)
    ]

    key = [
        "model",
        "evaluation_weighting"
    ]

    a = at_primary.set_index(
        key
    ).sort_index()[fields]

    b = ref.set_index(
        key
    ).sort_index()[fields]

    monotonic = all(
        (
            np.diff(
                g.sort_values("threshold")["sensitivity"]
            ) <= 1e-12
        ).all()
        and (
            np.diff(
                g.sort_values("threshold")["specificity"]
            ) >= -1e-12
        ).all()

        for _, g in threshold_table.groupby(key)
    )

    checks = {

        "Seven unique scenarios":
            len(scenario_table) == 7
            and scenario_table["scenario"].is_unique,

        "Forty-two unique metric records":
            len(metrics) == 42
            and index.index.is_unique,

        "Twenty-four paired contrasts":
            len(contrast_table) == 24,

        "All paired evaluation IDs identical":
            all(
                cohorts[x] == cohorts[z]
                for x, z in PAIRS
            ),

        "Complete-case test is exact subset":
            cohorts["COMPLETE_CASE_FIT"]
            == tuple(test_cc["synthetic_id"]),

        "Distinct alternative allocation with same PSU count":
            set(alt_test["psu"]) != set(test["psu"])
            and alt_test["psu"].nunique()
            == test["psu"].nunique(),

        "Thirty unique threshold records":
            len(threshold_table) == 30
            and not threshold_table.duplicated(
                key + ["threshold"]
            ).any(),

        "Primary threshold matches modeling metrics":
            a.index.equals(b.index)
            and np.allclose(
                a, b,
                rtol=0,
                atol=1e-12
            ),

        "Threshold sensitivity and specificity monotonic":
            monotonic,

        "Alternative excluded from paired contrasts":
            not contrast_table["scenario"].eq(
                "ALTERNATE_PSU_SPLIT"
            ).any(),
    }

    for label, ok in checks.items():

        require(ok, label)

    qa = pd.DataFrame([
        dict(
            check=label,
            status="PASS",
            data_origin=DATA_ORIGIN
        )
        for label in checks
    ])

    return dict(
        scenarios=scenario_table,
        metrics=metrics,
        contrasts=contrast_table,
        thresholds=threshold_table,
        qa=qa
    )
