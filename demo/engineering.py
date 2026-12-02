"""In-memory relational engineering for synthetic survey records."""

import duckdb
import pandas as pd

from .config import (
    BINARY_PREDICTORS,
    DATA_ORIGIN,
    DISTRESS_ITEMS,
    OUTCOME,
)
from .validation import validate_population


# Domain specifications are internal constants.
# No user-supplied strings are interpolated into SQL.

DOMAIN_SPECS = (
    *(
        (
            f"overall_{name}",
            name,
            "all",
            "ALL",
            "TRUE"
        )
        for name in (OUTCOME, *BINARY_PREDICTORS)
    ),
    (
        "poor_health_age_18_64",
        OUTCOME,
        "age_band",
        "18-64",
        "age < 65"
    ),
    (
        "poor_health_age_65_85",
        OUTCOME,
        "age_band",
        "65-85",
        "age >= 65"
    ),
    *(
        (
            f"poor_health_{name}_{value}",
            OUTCOME,
            name,
            str(value),
            f"{name} = {value}"
        )
        for name in BINARY_PREDICTORS
        for value in (0, 1)
    ),
)


def build_database(population: pd.DataFrame):

    """Create an isolated database; the caller owns the connection."""

    validate_population(population)

    connection = duckdb.connect(":memory:")

    try:

        connection.execute("SET threads = 1")

        connection.execute("CREATE SCHEMA raw")
        connection.execute("CREATE SCHEMA curated")
        connection.execute("CREATE SCHEMA analysis")

        connection.register(
            "synthetic_input",
            population
        )

        connection.execute(
            """
            CREATE TABLE raw.respondent AS
            SELECT *
            FROM synthetic_input
            """
        )

        connection.unregister(
            "synthetic_input"
        )

        complete_items = " AND ".join(
            f"{name} IS NOT NULL"
            for name in DISTRESS_ITEMS
        )

        item_sum = " + ".join(
            DISTRESS_ITEMS
        )

        connection.execute(
            f"""
            CREATE VIEW curated.respondent AS
            SELECT *,
                CASE
                    WHEN age < 65 THEN '18-64'
                    ELSE '65-85'
                END AS age_band,
                CASE
                    WHEN {complete_items}
                    THEN {item_sum}
                    ELSE NULL
                END AS distress_score
            FROM raw.respondent
            """
        )

        connection.execute(
            """
            CREATE TABLE analysis.domain_registry (
                domain_id VARCHAR PRIMARY KEY,
                outcome VARCHAR NOT NULL,
                group_variable VARCHAR NOT NULL,
                group_value VARCHAR NOT NULL
            )
            """
        )

        connection.executemany(
            """
            INSERT INTO analysis.domain_registry
            VALUES (?, ?, ?, ?)
            """,
            [
                spec[:4]
                for spec in DOMAIN_SPECS
            ]
        )

        membership_queries = []

        for (
            domain_id,
            outcome,
            group_variable,
            group_value,
            predicate
        ) in DOMAIN_SPECS:

            membership_queries.append(
                f"""
                SELECT
                    '{domain_id}' AS domain_id,
                    synthetic_id,
                    {outcome} AS y,
                    survey_weight
                FROM curated.respondent
                WHERE {predicate}
                """
            )

        membership_sql = " UNION ALL ".join(
            membership_queries
        )

        connection.execute(
            "CREATE VIEW analysis.outcome_eligibility AS "
            + membership_sql
        )

        # Scale eligible weights within each domain
        # for improved numerical stability.

        connection.execute(
            f"""
            CREATE VIEW analysis.prevalence_summary AS
            WITH scaled AS (
                SELECT *,
                    CASE
                        WHEN y IS NOT NULL THEN
                            survey_weight /
                            NULLIF(
                                MAX(
                                    CASE
                                        WHEN y IS NOT NULL
                                        THEN survey_weight
                                    END
                                ) OVER (
                                    PARTITION BY domain_id
                                ),
                                0
                            )
                    END AS w
                FROM analysis.outcome_eligibility
            ),
            estimates AS (
                SELECT
                    r.domain_id,
                    r.outcome,
                    r.group_variable,
                    r.group_value,

                    COUNT(m.synthetic_id) AS domain_n,

                    COUNT(m.y) AS eligible_n,

                    COUNT(m.synthetic_id)
                        - COUNT(m.y) AS excluded_n,

                    CAST(
                        COALESCE(SUM(m.y), 0)
                        AS BIGINT
                    ) AS positive_n,

                    100.0 * AVG(m.y)
                        AS unweighted_pct,

                    100.0 * SUM(m.y * m.w)
                        / NULLIF(SUM(m.w), 0)
                        AS weighted_pct,

                    POWER(SUM(m.w), 2)
                        / NULLIF(SUM(m.w * m.w), 0)
                        AS kish_effective_n

                FROM analysis.domain_registry AS r

                LEFT JOIN scaled AS m
                    ON r.domain_id = m.domain_id

                GROUP BY
                    r.domain_id,
                    r.outcome,
                    r.group_variable,
                    r.group_value
            )

            SELECT *,
                weighted_pct - unweighted_pct
                    AS difference_pp,

                '{DATA_ORIGIN}' AS data_origin

            FROM estimates
            """
        )

        connection.execute(
            f"""
            CREATE VIEW analysis.score_summary AS
            WITH scaled AS (
                SELECT
                    distress_score,

                    CASE
                        WHEN distress_score IS NOT NULL
                        THEN survey_weight /
                            NULLIF(
                                MAX(
                                    CASE
                                        WHEN distress_score IS NOT NULL
                                        THEN survey_weight
                                    END
                                ) OVER (),
                                0
                            )
                    END AS w

                FROM curated.respondent
            )

            SELECT
                'distress_score' AS score,

                COUNT(*) AS domain_n,

                COUNT(distress_score)
                    AS eligible_n,

                COUNT(*) - COUNT(distress_score)
                    AS excluded_n,

                AVG(distress_score)
                    AS unweighted_mean,

                SUM(distress_score * w)
                    / NULLIF(SUM(w), 0)
                    AS weighted_mean,

                POWER(SUM(w), 2)
                    / NULLIF(SUM(w * w), 0)
                    AS kish_effective_n,

                '{DATA_ORIGIN}' AS data_origin

            FROM scaled
            """
        )

        return connection

    except BaseException:

        connection.close()
        raise
