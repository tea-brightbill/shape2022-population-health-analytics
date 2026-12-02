"""Reusable SHAPE analytical primitives.

These functions do not modify the input data. Weighted estimates are
descriptive point estimates, not complex-survey variance estimates.
"""
from pathlib import Path
import hashlib
from collections.abc import Sequence

import numpy as np
import pandas as pd


def calculate_sha256(file_path: str | Path, chunk_size: int = 8192) -> str:
    """Return a file's SHA-256 fingerprint."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    digest = hashlib.sha256()
    with Path(file_path).open("rb") as file:
        for chunk in iter(lambda: file.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def reconstruct_score(
    dataframe: pd.DataFrame,
    item_columns: Sequence[str],
    minimum_code: int,
    maximum_code: int,
) -> pd.Series:
    """Sum zero-based item scores only for complete valid item responses."""
    columns = list(item_columns)
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("Provide nonempty, distinct item columns")
    if minimum_code > maximum_code:
        raise ValueError("Invalid code bounds")
    items = dataframe[columns].apply(pd.to_numeric, errors="coerce")
    allowed_codes = range(minimum_code, maximum_code + 1)
    valid = items.isin(allowed_codes).all(axis=1)
    return (items - minimum_code).sum(
        axis=1, min_count=len(columns)
    ).where(valid)


def kish_effective_sample_size(weights: pd.Series) -> float:
    """Return Kish effective N for finite positive weights; NaN if none."""
    weights = pd.to_numeric(weights, errors="coerce")
    weights = weights[np.isfinite(weights) & weights.gt(0)].astype(float)
    if weights.empty:
        return float("nan")
    # Scaling reduces numerical overflow without changing effective N.
    scaled = weights / weights.max()
    return float(scaled.sum() ** 2 / scaled.pow(2).sum())


def calculate_binary_prevalence(
    dataframe: pd.DataFrame, outcome: str, weight_column: str
) -> dict[str, str | int | float]:
    """Return descriptive prevalence on the same valid positive-weight sample.

    Values other than 0 and 1 and nonfinite or nonpositive weights are
    excluded. Analysts must establish outcome and weight eligibility first.
    """
    values = pd.to_numeric(dataframe[outcome], errors="coerce")
    weights = pd.to_numeric(dataframe[weight_column], errors="coerce")
    eligible = values.isin([0, 1]) & weights.gt(0) & np.isfinite(weights)
    y = values.loc[eligible]
    w = weights.loc[eligible].astype(float)
    if y.empty:
        raise ValueError(f"No eligible responses for {outcome}")
    scaled = w / w.max()
    unweighted_pct = float(y.mean() * 100)
    weighted_pct = float((y * scaled).sum() / scaled.sum() * 100)
    return {
        "variable": outcome,
        "weight_variable": weight_column,
        "eligible_n": len(y),
        "positive_n": int(y.sum()),
        "excluded_n": len(dataframe) - len(y),
        "unweighted_pct": unweighted_pct,
        "weighted_pct": weighted_pct,
        "difference_pp": weighted_pct - unweighted_pct,
        "kish_effective_n": kish_effective_sample_size(w),
    }
