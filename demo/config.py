"""Configuration and schema constants for the synthetic demonstration."""

from dataclasses import dataclass

DATA_ORIGIN = "SYNTHETIC_DEMO"
STRATA = tuple(range(1, 5))
PSUS_PER_STRATUM = 4
PSUS = tuple(range(1, len(STRATA) * PSUS_PER_STRATUM + 1))

DISTRESS_ITEMS = tuple(
    f"distress_item_{i}" for i in range(1, 5)
)

BINARY_PREDICTORS = (
    "food_insecurity",
    "care_barrier",
    "chronic_condition"
)

OUTCOME = "poor_self_rated_health"

COLUMNS = (
    "synthetic_id",
    "data_origin",
    "stratum",
    "psu",
    "survey_weight",
    "age",
    *BINARY_PREDICTORS,
    *DISTRESS_ITEMS,
    OUTCOME,
)


@dataclass(frozen=True)
class DemoConfig:
    """Immutable settings for generation and later model evaluation."""

    seed: int = 2026
    n: int = 2000
    test_fraction: float = 0.25

    def __post_init__(self):

        if (
            type(self.seed) is not int
            or not 0 <= self.seed <= 2**32 - 1
        ):
            raise ValueError(
                "seed must be an integer in [0, 2**32 - 1]"
            )

        if (
            type(self.n) is not int
            or not 500 <= self.n <= 100000
        ):
            raise ValueError(
                "n must be an integer in [500, 100000]"
            )

        if (
            type(self.test_fraction) not in (int, float)
            or not 0.1 <= self.test_fraction <= 0.5
        ):
            raise ValueError(
                "test_fraction must be a number in [0.1, 0.5]"
            )
