"""Generate and export synthetic-only analytical demonstrations."""

from importlib.metadata import version
from pathlib import Path
import hashlib
import json
import platform
import shutil

import pandas as pd

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from .config import DATA_ORIGIN, DemoConfig
from .synthetic_data import generate_population
from .analytics import analyze_population
from .survey import run_survey
from .modeling import run_modeling
from .sensitivity import run_sensitivity


PIPELINE_VERSION = "1.0.0"

SOURCE_ROOT = Path(__file__).resolve().parents[1]

TABLE_CONTRACT = {
    "analytics": (
        "prevalence",
        "score",
        "qa",
    ),
    "survey": (
        "estimates",
        "models",
        "qa",
    ),
    "modeling": (
        "split",
        "metrics",
        "calibration",
        "qa",
    ),
    "sensitivity": (
        "scenarios",
        "metrics",
        "contrasts",
        "thresholds",
        "qa",
    ),
}

FIGURE_NAMES = (
    "synthetic_model_performance.png",
    "synthetic_threshold_sensitivity.png",
)

PACKAGES = (
    "numpy",
    "pandas",
    "scipy",
    "duckdb",
    "scikit-learn",
    "xgboost",
    "matplotlib",
)

DISCLAIMER = (
    "SYNTHETIC DEMONSTRATION - NOT ORIGINAL SHAPE SURVEY DATA"
)


def require(ok, message):

    if not ok:
        raise ValueError(message)


def file_sha256(path):

    with Path(path).open("rb") as handle:

        return hashlib.file_digest(
            handle, "sha256"
        ).hexdigest()


def validate_destination(output_dir):

    candidate = Path(output_dir).expanduser()

    require(
        not candidate.is_symlink(),
        "Output destination cannot be a symbolic link"
    )

    target = candidate.resolve()

    require(
        target != SOURCE_ROOT
        and not target.is_relative_to(SOURCE_ROOT),
        "Output directory must be outside the source repository"
    )

    require(
        not target.exists(),
        "Output directory already exists"
    )

    require(
        target.parent.is_dir(),
        "Output directory parent must already exist"
    )

    return target


def validate_table(name, table, is_qa=False):

    require(
        isinstance(table, pd.DataFrame)
        and not table.empty,
        name + ": missing or empty analytical table"
    )

    require(
        table.columns.is_unique,
        name + ": duplicate column names"
    )

    require(
        "data_origin" in table.columns
        and table["data_origin"].notna().all()
        and table["data_origin"].eq(DATA_ORIGIN).all(),
        name + ": invalid synthetic provenance"
    )

    forbidden = {
        "synthetic_id",
        "respondent_id",
        "patient_id",
        "record_id",
    }

    require(
        not forbidden.intersection(
            str(c).lower() for c in table.columns
        ),
        name + ": respondent-level identifier detected"
    )

    if is_qa:

        require(
            "status" in table.columns
            and table["status"].notna().all()
            and table["status"].eq("PASS").all(),
            name + ": analytical QA failure"
        )


def collect_tables(config, rscript=None):

    require(
        isinstance(config, DemoConfig),
        "Expected DemoConfig"
    )

    population = generate_population(config)

    before = population.copy(deep=True)

    results = {
        "analytics": analyze_population(population),

        "survey": run_survey(
            population,
            rscript=rscript
        ),

        "modeling": run_modeling(
            population,
            config
        ),

        "sensitivity": run_sensitivity(
            population,
            config
        ),
    }

    tables = {}

    for stage, expected in TABLE_CONTRACT.items():

        result = results[stage]

        require(
            set(result) == set(expected),
            stage + ": analytical output contract mismatch"
        )

        for name in expected:

            key = stage + "_" + name

            table = result[name]

            validate_table(
                key,
                table,
                is_qa=(name == "qa")
            )

            tables[key] = table.copy(deep=True)

    pd.testing.assert_frame_equal(
        population,
        before,
        check_exact=True
    )

    require(
        len(tables) == 15,
        "Unexpected integrated table inventory"
    )

    # Reconcile the accepted primary modeling results
    # with the sensitivity reference scenario.

    reference = tables["sensitivity_metrics"]

    reference = reference.loc[
        reference["scenario"].eq("REFERENCE")
    ].drop(columns="scenario")

    key = ["model", "evaluation_weighting"]

    a = tables["modeling_metrics"].set_index(
        key
    ).sort_index()

    b = reference.set_index(
        key
    ).sort_index()

    pd.testing.assert_frame_equal(
        a[b.columns],
        b,
        check_exact=False,
        rtol=1e-12,
        atol=1e-12
    )

    return tables


def new_figure(width=9, height=5):

    figure = Figure(
        figsize=(width, height),
        facecolor="white",
        layout="constrained"
    )

    FigureCanvasAgg(figure)

    return figure


def write_figures(tables, output_dir):

    # Figure 1: weighted discrimination.

    metrics = tables["modeling_metrics"]

    metrics = metrics.loc[
        metrics["evaluation_weighting"].eq(
            "SURVEY_WEIGHTED"
        )
    ].set_index("model")

    order = [
        "PREVALENCE_BASELINE",
        "LOGISTIC",
        "XGBOOST",
    ]

    metrics = metrics.loc[order]

    labels = [
        "Prevalence baseline",
        "Logistic regression",
        "XGBoost",
    ]

    figure = new_figure()

    ax = figure.subplots()

    x = list(range(3))

    bars_auc = ax.bar(
        [i - 0.18 for i in x],
        metrics["auroc"],
        width=0.36,
        color="#356A9A",
        label="AUROC"
    )

    bars_ap = ax.bar(
        [i + 0.18 for i in x],
        metrics["average_precision"],
        width=0.36,
        color="#368C80",
        label="Average precision"
    )

    ax.bar_label(
        bars_auc,
        fmt="%.3f",
        padding=3
    )

    ax.bar_label(
        bars_ap,
        fmt="%.3f",
        padding=3
    )

    ax.set_xticks(x, labels)

    ax.set_ylim(0, 1)

    ax.set_ylabel("Held-out performance")

    ax.set_title(
        "Survey-weighted predictive discrimination",
        loc="left",
        fontweight="bold"
    )

    ax.legend(loc="upper right")

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    figure.suptitle(
        DISCLAIMER,
        fontsize=10,
        color="#555555"
    )

    figure.savefig(
        output_dir / FIGURE_NAMES[0],
        dpi=150,
        metadata={
            "Title": "Synthetic predictive discrimination",
            "Description": DISCLAIMER
        }
    )

    figure.clear()


    # Figure 2: fixed-threshold sensitivity.

    thresholds = tables["sensitivity_thresholds"]

    thresholds = thresholds.loc[
        thresholds["evaluation_weighting"].eq(
            "SURVEY_WEIGHTED"
        )
    ]

    figure = new_figure(
        width=11,
        height=5
    )

    axes = figure.subplots(
        1, 2,
        sharey=True
    )

    for ax, model, label in zip(
        axes,
        ("LOGISTIC", "XGBOOST"),
        ("Logistic regression", "XGBoost"),
    ):

        values = thresholds.loc[
            thresholds["model"].eq(model)
        ].sort_values("threshold")

        for column, name, color in (
            ("sensitivity", "Sensitivity", "#356A9A"),
            ("specificity", "Specificity", "#368C80"),
            ("gmean", "G-mean", "#B1843B"),
        ):

            ax.plot(
                values["threshold"],
                values[column],
                marker="o",
                label=name,
                color=color
            )

        ax.axvline(
            0.5,
            linestyle="--",
            color="#555555",
            linewidth=1,
            label="Primary threshold"
        )

        ax.set_title(
            label,
            fontweight="bold"
        )

        ax.set_ylim(0, 1.05)

        ax.set_xlabel("Classification threshold")

        ax.set_xticks(
            [0.20, 0.35, 0.50, 0.65, 0.80]
        )

        ax.grid(alpha=0.2)

    axes[0].set_ylabel(
        "Survey-weighted classification metric"
    )

    axes[1].legend(
        loc="best",
        fontsize=8
    )

    figure.suptitle(
        DISCLAIMER,
        fontsize=10,
        color="#555555"
    )

    figure.savefig(
        output_dir / FIGURE_NAMES[1],
        dpi=150,
        metadata={
            "Title": "Synthetic threshold sensitivity",
            "Description": DISCLAIMER
        }
    )

    figure.clear()


def artifact_record(path, kind, table=None):

    record = {
        "file": path.name,
        "kind": kind,
        "bytes": path.stat().st_size,
        "sha256": file_sha256(path),
        "data_origin": DATA_ORIGIN,
    }

    if table is not None:

        record["rows"] = len(table)

        record["columns"] = [
            str(c) for c in table.columns
        ]

    return record


def run_pipeline(config, output_dir, rscript=None):

    """Run the complete demonstration and export aggregate deliverables."""

    target = validate_destination(output_dir)

    # Analytical execution precedes permanent output creation.

    tables = collect_tables(
        config,
        rscript=rscript
    )

    environment = {
        "python": platform.python_version(),

        "packages": {
            name: version(name)
            for name in PACKAGES
        },
    }

    # Exclusive creation: never overwrite a previous run.

    target.mkdir(
        parents=False,
        exist_ok=False
    )

    artifacts = []

    try:

        for name, table in sorted(tables.items()):

            path = target / (name + ".csv")

            with path.open(
                "x",
                encoding="utf-8",
                newline=""
            ) as handle:

                table.to_csv(
                    handle,
                    index=False,
                    lineterminator="\n",
                    float_format="%.17g"
                )

            artifacts.append(
                artifact_record(
                    path,
                    "aggregate_csv",
                    table
                )
            )

        write_figures(
            tables,
            target
        )

        for name in FIGURE_NAMES:

            artifacts.append(
                artifact_record(
                    target / name,
                    "figure_png"
                )
            )

        require(
            len(artifacts) == 17
            and all(
                row["bytes"] > 0
                for row in artifacts
            ),
            "Incomplete artifact inventory"
        )

        manifest = {
            "pipeline_version": PIPELINE_VERSION,

            "data_origin": DATA_ORIGIN,

            "disclaimer": DISCLAIMER,

            "input_data": "INDEPENDENT_SYNTHETIC_GENERATOR",

            "original_shape_data_required": False,

            "respondent_level_exports": False,

            "trained_model_exports": False,

            "publication_authorized": False,

            "configuration": {
                "seed": config.seed,
                "n": config.n,
                "test_fraction": config.test_fraction,
            },

            "environment": environment,

            "analytical_qa": "PASS",

            "qa_record_counts": {
                name: len(table)
                for name, table in tables.items()
                if name.endswith("_qa")
            },

            "artifact_count": len(artifacts),

            "artifacts": sorted(
                artifacts,
                key=lambda row: row["file"]
            ),
        }

        with (target / "manifest.json").open(
            "x",
            encoding="utf-8",
            newline="\n"
        ) as handle:

            json.dump(
                manifest,
                handle,
                indent=2,
                sort_keys=True,
                allow_nan=False
            )

            handle.write("\n")

        expected = {
            row["file"]
            for row in artifacts
        } | {"manifest.json"}

        require(
            {p.name for p in target.iterdir()} == expected,
            "Output directory inventory mismatch"
        )

        require(
            all(
                file_sha256(target / row["file"])
                == row["sha256"]
                for row in artifacts
            ),
            "Artifact fingerprint reconciliation failed"
        )

    except BaseException:

        # Only the newly created run directory is removed.
        # Preexisting destinations were rejected above.

        shutil.rmtree(target)

        raise

    return manifest
