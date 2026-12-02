"""Fixed PSU-holdout prediction on fictional synthetic survey data."""

import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from xgboost import XGBClassifier

from .config import (
    BINARY_PREDICTORS,
    DATA_ORIGIN,
    DISTRESS_ITEMS,
    OUTCOME,
    PSUS_PER_STRATUM,
    STRATA,
    DemoConfig,
)
from .validation import validate_population


FEATURES = (
    "age",
    *BINARY_PREDICTORS,
    *DISTRESS_ITEMS
)

MODELS = (
    "PREVALENCE_BASELINE",
    "LOGISTIC",
    "XGBOOST"
)

THRESHOLD = 0.5


def _require(ok, message):

    if not ok:
        raise ValueError(message)


def heldout_psus(config):

    """Choose clusters without inspecting any respondent values."""

    _require(
        isinstance(config, DemoConfig),
        "Expected DemoConfig"
    )

    rng = np.random.default_rng(
        np.random.SeedSequence(
            [config.seed, 905]
        )
    )

    total = len(STRATA) * PSUS_PER_STRATUM

    count = max(
        len(STRATA),
        min(
            total - len(STRATA),
            int(
                np.floor(
                    total * config.test_fraction + 0.5
                )
            )
        )
    )

    base, extra = divmod(
        count, len(STRATA)
    )

    extra_strata = set(
        rng.permutation(STRATA)[:extra]
    )

    selected = []

    for s in STRATA:

        candidates = np.arange(
            (s - 1) * PSUS_PER_STRATUM + 1,
            s * PSUS_PER_STRATUM + 1
        )

        selected.extend(
            rng.choice(
                candidates,
                base + int(s in extra_strata),
                replace=False
            ).tolist()
        )

    return tuple(sorted(selected))


def prepare_partitions(population, config):

    _require(
        isinstance(config, DemoConfig),
        "Expected DemoConfig"
    )

    validate_population(
        population,
        expected_n=config.n
    )

    frame = population.sort_values(
        "synthetic_id"
    ).reset_index(drop=True)

    mask = frame["psu"].isin(
        heldout_psus(config)
    )

    partitions = []
    rows = []

    for name, part in (
        ("DEVELOPMENT", frame.loc[~mask]),
        ("TEST", frame.loc[mask]),
    ):

        eligible = part.loc[
            part[OUTCOME].notna()
        ].copy()

        _require(
            set(eligible[OUTCOME]) == {0, 1},
            name + ": both outcome classes required"
        )

        _require(
            set(eligible["psu"]) == set(part["psu"]),
            name + ": eligible PSU support lost"
        )

        rows.append(dict(
            partition=name,
            assigned_n=len(part),
            eligible_n=len(eligible),
            excluded_n=len(part) - len(eligible),
            positive_n=int(eligible[OUTCOME].sum()),
            psu_n=part["psu"].nunique(),
            strata_n=part["stratum"].nunique(),
            requested_test_fraction=config.test_fraction,
            assigned_fraction=len(part) / len(frame),
            data_origin=DATA_ORIGIN
        ))

        partitions.append(eligible)

    return (
        partitions[0],
        partitions[1],
        pd.DataFrame(rows)
    )


def fit_predict(
    train,
    test,
    config,
    *,
    weighted_fit=True,
    features=FEATURES
):

    """Fit on development records and return test probabilities."""

    features = tuple(features)

    _require(
        bool(features)
        and len(set(features)) == len(features)
        and set(features) <= set(FEATURES),
        "Invalid feature allowlist"
    )

    _require(
        not set(train["psu"]) & set(test["psu"]),
        "PSU overlap"
    )

    _require(
        not set(train["synthetic_id"])
        & set(test["synthetic_id"]),
        "ID overlap"
    )

    X_train = train[list(features)]
    X_test = test[list(features)]

    y = train[OUTCOME].to_numpy(dtype=int)

    w = train["survey_weight"].to_numpy(
        dtype=float
    )

    w = (
        w / w.mean()
        if weighted_fit
        else np.ones(len(train))
    )

    seed = config.seed % (2**31 - 1)

    models = {

        "LOGISTIC": Pipeline([

            (
                "impute",
                SimpleImputer(
                    strategy="median",
                    add_indicator=True,
                    keep_empty_features=True
                )
            ),

            ("scale", StandardScaler()),

            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    solver="lbfgs"
                )
            ),
        ]),

        "XGBOOST": Pipeline([

            (
                "impute",
                SimpleImputer(
                    strategy="median",
                    add_indicator=True,
                    keep_empty_features=True
                )
            ),

            (
                "classifier",
                XGBClassifier(
                    n_estimators=150,
                    max_depth=3,
                    learning_rate=0.05,
                    subsample=1.0,
                    colsample_bytree=1.0,
                    tree_method="hist",
                    objective="binary:logistic",
                    eval_metric="logloss",
                    n_jobs=1,
                    random_state=seed,
                    verbosity=0
                )
            ),
        ]),
    }

    probabilities = {
        "PREVALENCE_BASELINE": np.full(
            len(test),
            np.average(y, weights=w)
        )
    }

    for name, model in models.items():

        model.fit(
            X_train,
            y,
            classifier__sample_weight=w
        )

        _require(
            list(model.classes_) == [0, 1],
            name + ": unexpected class order"
        )

        probabilities[name] = (
            model.predict_proba(X_test)[:, 1]
            .astype(float)
        )

    for name, p in probabilities.items():

        _require(
            p.shape == (len(test),)
            and np.isfinite(p).all()
            and ((p >= 0) & (p <= 1)).all(),
            name + ": invalid probabilities"
        )

    return probabilities


def evaluate_predictions(y, p, w):

    y, p, w = (
        np.asarray(a, dtype=float)
        for a in (y, p, w)
    )

    _require(
        y.ndim == 1
        and y.shape == p.shape == w.shape
        and set(y) == {0, 1},
        "Evaluation requires aligned binary classes"
    )

    _require(
        np.isfinite(p).all()
        and ((p >= 0) & (p <= 1)).all()
        and np.isfinite(w).all()
        and (w > 0).all(),
        "Invalid probabilities or weights"
    )

    w = w / w.sum()

    positive = p >= THRESHOLD

    tp = w[
        (y == 1) & positive
    ].sum()

    tn = w[
        (y == 0) & ~positive
    ].sum()

    fp = w[
        (y == 0) & positive
    ].sum()

    fn = w[
        (y == 1) & ~positive
    ].sum()

    sensitivity = tp / (tp + fn)
    specificity = tn / (tn + fp)

    return dict(
        n=len(y),
        positive_n=int(y.sum()),
        event_rate=np.dot(w, y),
        mean_prediction=np.dot(w, p),

        auroc=roc_auc_score(
            y, p, sample_weight=w
        ),

        average_precision=average_precision_score(
            y, p, sample_weight=w
        ),

        brier=np.dot(w, (p - y)**2),
        accuracy=tp + tn,
        sensitivity=sensitivity,
        specificity=specificity,

        balanced_accuracy=(
            sensitivity + specificity
        ) / 2,

        gmean=np.sqrt(
            sensitivity * specificity
        ),

        threshold=THRESHOLD
    )


def run_modeling(
    population,
    config,
    *,
    weighted_fit=True,
    features=FEATURES
):

    """Return aggregate split, performance, calibration and QA tables."""

    features = tuple(features)

    train, test, split = prepare_partitions(
        population,
        config
    )

    probabilities = fit_predict(
        train,
        test,
        config,
        weighted_fit=weighted_fit,
        features=features
    )

    y = test[OUTCOME].to_numpy(
        dtype=int
    )

    weights = test["survey_weight"].to_numpy(
        dtype=float
    )

    metric_rows = []
    calibration_rows = []

    for name in MODELS:

        p = probabilities[name]

        bins = np.minimum(
            (p * 5).astype(int),
            4
        )

        for weighting, w in (
            ("UNWEIGHTED", np.ones(len(y))),
            ("SURVEY_WEIGHTED", weights),
        ):

            metric_rows.append(dict(
                model=name,
                evaluation_weighting=weighting,

                **evaluate_predictions(y, p, w),

                data_origin=DATA_ORIGIN
            ))

            for b in range(5):

                mask = bins == b

                if not mask.any():
                    continue

                calibration_rows.append(dict(
                    model=name,
                    evaluation_weighting=weighting,
                    bin_id=b,
                    bin_low=b / 5,
                    bin_high=(b + 1) / 5,
                    n=int(mask.sum()),

                    weight_share=(
                        w[mask].sum() / w.sum()
                    ),

                    mean_prediction=np.average(
                        p[mask],
                        weights=w[mask]
                    ),

                    observed_rate=np.average(
                        y[mask],
                        weights=w[mask]
                    ),

                    data_origin=DATA_ORIGIN
                ))

    metrics = pd.DataFrame(metric_rows)

    calibration = pd.DataFrame(
        calibration_rows
    )

    grouped = calibration.groupby(
        ["model", "evaluation_weighting"]
    )

    baseline = metrics.loc[
        metrics["model"].eq(
            "PREVALENCE_BASELINE"
        )
    ]

    bounded = [
        "event_rate",
        "mean_prediction",
        "auroc",
        "average_precision",
        "brier",
        "accuracy",
        "sensitivity",
        "specificity",
        "balanced_accuracy",
        "gmean",
    ]

    checks = {

        "Assigned population reconciled":
            split["assigned_n"].sum() == config.n,

        "Outcome eligibility reconciled":
            split["eligible_n"].sum()
            == population[OUTCOME].notna().sum(),

        "Disjoint PSUs and respondent IDs":
            not set(train["psu"]) & set(test["psu"])
            and not set(train["synthetic_id"])
            & set(test["synthetic_id"]),

        "All strata in both partitions":
            split["strata_n"].eq(len(STRATA)).all(),

        "Six held-out metric records":
            len(metrics) == 6
            and metrics["n"].eq(len(test)).all(),

        "Metric bounds":
            (
                (metrics[bounded] >= -1e-12)
                & (metrics[bounded] <= 1 + 1e-12)
            ).all().all(),

        "Constant baseline AUROC and AP":
            np.allclose(
                baseline["auroc"], 0.5
            )
            and np.allclose(
                baseline["average_precision"],
                baseline["event_rate"]
            ),

        "Calibration denominator and weight reconciliation":
            len(grouped) == 6
            and grouped["n"].sum().eq(len(test)).all()
            and np.allclose(
                grouped["weight_share"].sum(),
                1
            ),
    }

    for label, ok in checks.items():

        _require(ok, label)

    qa = pd.DataFrame([
        dict(
            check=label,
            status="PASS",
            data_origin=DATA_ORIGIN
        )
        for label in checks
    ])

    for table in (metrics, calibration):

        table["fit_weighting"] = (
            "SURVEY_WEIGHTED"
            if weighted_fit
            else "UNWEIGHTED"
        )

        table["feature_set"] = ",".join(
            features
        )

    return dict(
        split=split,
        metrics=metrics,
        calibration=calibration,
        qa=qa
    )
