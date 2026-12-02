"""Fail-closed validation of the synthetic population schema."""

import numpy as np
import pandas as pd

from pandas.api.types import (
    is_bool_dtype,
    is_numeric_dtype,
    is_complex_dtype,
)

from .config import (
    BINARY_PREDICTORS,
    COLUMNS,
    DATA_ORIGIN,
    DISTRESS_ITEMS,
    OUTCOME,
    PSUS,
    PSUS_PER_STRATUM,
    STRATA,
)


def _numeric(
    series,
    lower,
    upper=None,
    *,
    integer=False,
    nullable=False
):
    name = series.name

    if (
        not is_numeric_dtype(series)
        or is_bool_dtype(series)
        or is_complex_dtype(series)
    ):
        raise ValueError(
            f"{name}: expected real numeric values"
        )

    if not nullable and series.isna().any():
        raise ValueError(
            f"{name}: missing values are not allowed"
        )

    values = series.dropna().to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError(
            f"{name}: non-finite values"
        )

    if (
        (values < lower).any()
        or (
            upper is not None
            and (values > upper).any()
        )
    ):
        raise ValueError(
            f"{name}: values outside allowed range"
        )

    if integer and (values != np.floor(values)).any():
        raise ValueError(
            f"{name}: expected integer codes"
        )


def validate_population(
    frame: pd.DataFrame,
    expected_n: int | None = None
) -> None:
    """Validate a complete synthetic population without mutating the input."""

    if not isinstance(frame, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame")

    if tuple(frame.columns) != COLUMNS:
        raise ValueError(
            "Unexpected columns or column order"
        )

    if (
        frame.empty
        or (
            expected_n is not None
            and len(frame) != expected_n
        )
    ):
        raise ValueError("Unexpected population size")

    ids = frame["synthetic_id"]

    if not ids.map(
        lambda x: isinstance(x, str)
    ).all():
        raise ValueError(
            "synthetic_id: expected strings"
        )

    if (
        not ids.str.fullmatch(
            r"SYN-[0-9]{6}",
            na=False
        ).all()
        or not ids.is_unique
    ):
        raise ValueError(
            "synthetic_id: invalid or duplicate identifiers"
        )

    origin = frame["data_origin"]

    if (
        origin.isna().any()
        or not origin.eq(DATA_ORIGIN).all()
    ):
        raise ValueError(
            "data_origin: only synthetic demo records accepted"
        )

    _numeric(
        frame["stratum"],
        min(STRATA),
        max(STRATA),
        integer=True
    )

    _numeric(
        frame["psu"],
        min(PSUS),
        max(PSUS),
        integer=True
    )

    expected_stratum = (
        (frame["psu"] - 1)
        // PSUS_PER_STRATUM
        + 1
    )

    if not frame["stratum"].eq(expected_stratum).all():
        raise ValueError(
            "psu: inconsistent stratum assignment"
        )

    if set(frame["psu"]) != set(PSUS):
        raise ValueError(
            "psu: incomplete synthetic design coverage"
        )

    _numeric(frame["survey_weight"], 0)

    if not frame["survey_weight"].gt(0).all():
        raise ValueError(
            "survey_weight: weights must be positive"
        )

    _numeric(
        frame["age"],
        18,
        85,
        integer=True
    )

    for name in (*BINARY_PREDICTORS, OUTCOME):

        _numeric(
            frame[name],
            0,
            1,
            integer=True,
            nullable=True
        )

    for name in DISTRESS_ITEMS:

        _numeric(
            frame[name],
            0,
            3,
            integer=True,
            nullable=True
        )
