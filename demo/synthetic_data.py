"""Generate independently simulated fictional survey records."""

import numpy as np
import pandas as pd

from .config import (
    COLUMNS, DATA_ORIGIN, DISTRESS_ITEMS, OUTCOME,
    PSUS, PSUS_PER_STRATUM, DemoConfig,
)
from .validation import validate_population


def _logistic(x):
    return 1.0 / (1.0 + np.exp(-x))


def generate_population(config: DemoConfig) -> pd.DataFrame:
    """Return a new validated population; no source data or files are read."""

    if not isinstance(config, DemoConfig):
        raise TypeError("Expected DemoConfig")

    n = config.n

    design_seed, health_seed, missing_seed = np.random.SeedSequence(
        config.seed
    ).spawn(3)

    design = np.random.default_rng(design_seed)
    health = np.random.default_rng(health_seed)
    missing = np.random.default_rng(missing_seed)

    psu = design.permutation(
        np.resize(np.array(PSUS), n)
    )

    stratum = (
        (psu - 1) // PSUS_PER_STRATUM + 1
    )

    cluster_effect = design.normal(
        0.0, 0.35, len(PSUS)
    )[psu - 1]

    age = health.integers(18, 86, size=n)

    age_scaled = (age - 50) / 15.0

    weights = np.round(
        np.exp(
            design.normal(0.0, 0.45, n)
            + 0.12 * (stratum - 2.5)
        ),
        6
    )

    food = health.binomial(
        1,
        _logistic(
            -1.2
            - 0.25 * age_scaled
            + cluster_effect
        )
    )

    care = health.binomial(
        1,
        _logistic(
            -1.5
            + 0.9 * food
            + 0.4 * cluster_effect
        )
    )

    chronic = health.binomial(
        1,
        _logistic(
            -0.8
            + 0.8 * age_scaled
            + 0.25 * cluster_effect
        )
    )

    distress = (
        0.55 * food
        + 0.40 * care
        + 0.25 * chronic
        + cluster_effect
        + health.normal(0.0, 0.85, n)
    )

    items = {
        name: np.digitize(
            distress + health.normal(0.0, 0.65, n),
            [-0.5, 0.3, 1.2]
        ).astype(float)
        for name in DISTRESS_ITEMS
    }

    outcome = health.binomial(
        1,
        _logistic(
            -1.9
            + 0.25 * age_scaled
            + 0.65 * chronic
            + 0.5 * food
            + 0.5 * care
            + 0.65 * distress
            + 0.35 * cluster_effect
        )
    )

    frame = pd.DataFrame(
        {
            "synthetic_id": [
                f"SYN-{i:06d}"
                for i in range(1, n + 1)
            ],
            "data_origin": DATA_ORIGIN,
            "stratum": stratum,
            "psu": psu,
            "survey_weight": weights,
            "age": age,
            "food_insecurity": food.astype(float),
            "care_barrier": care.astype(float),
            "chronic_condition": chronic.astype(float),
            **items,
            OUTCOME: outcome.astype(float),
        },
        columns=COLUMNS
    )

    # Generate missingness only after complete
    # fictional outcomes exist.

    rates = {
        "food_insecurity": 0.05,
        "care_barrier": 0.06,
        "chronic_condition": 0.03,
        **{
            name: 0.04
            for name in DISTRESS_ITEMS
        },
        OUTCOME: 0.03 + 0.04 * (age >= 65),
    }

    for name, rate in rates.items():

        frame.loc[
            missing.random(n) < rate,
            name
        ] = np.nan

    validate_population(
        frame,
        expected_n=n
    )

    return frame
