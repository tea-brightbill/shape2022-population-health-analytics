"""Validate the standalone synthetic demonstration.

This program requires no original SHAPE respondent data.
It writes temporary validation outputs outside the repository.
"""

from pathlib import Path
from importlib import metadata
import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]

EXPECTED_CSV = {
    "analytics_prevalence.csv",
    "analytics_qa.csv",
    "analytics_score.csv",
    "modeling_calibration.csv",
    "modeling_metrics.csv",
    "modeling_qa.csv",
    "modeling_split.csv",
    "sensitivity_contrasts.csv",
    "sensitivity_metrics.csv",
    "sensitivity_qa.csv",
    "sensitivity_scenarios.csv",
    "sensitivity_thresholds.csv",
    "survey_estimates.csv",
    "survey_models.csv",
    "survey_qa.csv",
}

EXPECTED_FIGURES = {
    "synthetic_model_performance.png",
    "synthetic_threshold_sensitivity.png",
}

QA_COUNTS = {
    "analytics_qa.csv": 14,
    "modeling_qa.csv": 8,
    "sensitivity_qa.csv": 10,
    "survey_qa.csv": 16,
}

R_INSTALL_ORDER = [
    "DBI", "Rcpp", "RcppArmadillo", "lattice", "Matrix",
    "minqa", "mitools", "numDeriv",
    "survival", "survey"
]

BASE_R = {
    "grDevices", "graphics", "grid",
    "methods", "splines", "stats", "utils"
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)
    print(f"PASS | {message}", flush=True)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_csv(path):
    with path.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


def python_specification():

    pins = {}

    for line in (
        ROOT / "requirements-demo-lock.txt"
    ).read_text(encoding="utf-8-sig").splitlines():

        line = line.split("#", 1)[0].strip()

        if not line:
            continue

        match = re.fullmatch(
            r"([A-Za-z0-9_.-]+)\s*==\s*([^\s;]+)",
            line
        )

        if not match:
            raise RuntimeError(
                f"Unexpected Python dependency line: {line}"
            )

        name, version = match.groups()

        key = re.sub(r"[-_.]+", "-", name).lower()

        if key in pins:
            raise RuntimeError("Duplicate Python dependency.")

        pins[key] = version

    require(len(pins) == 25, "25 locked Python packages")

    return pins


def r_specification():

    spec = json.loads(
        (ROOT / "requirements-demo-r.json").read_bytes()
    )

    version = str(spec["r_version"])
    packages = spec["runtime_packages"]

    if isinstance(packages, list):
        packages = {
            item.get("package", item.get("name")): item["version"]
            for item in packages
        }

    pins = {
        str(name): str(
            value["version"]
            if isinstance(value, dict)
            else value
        )
        for name, value in packages.items()
    }

    require(version == "4.3.3", "Accepted R runtime specification")
    require(len(pins) == 17, "17 locked R packages")

    require(
        set(pins) == BASE_R.union(R_INSTALL_ORDER),
        "Accepted R dependency inventory"
    )

    require(
        pins["survey"] in {"4.4-2", "4.4.2"},
        "Accepted survey package specification"
    )

    return version, pins


def r_string(value):
    return json.dumps(str(value), ensure_ascii=True)


def run_r(rscript, version, pins, install=False):

    names = ", ".join(r_string(x) for x in pins)
    versions = ", ".join(
        r_string(pins[x]) for x in pins
    )

    order = ", ".join(
        r_string(x) for x in R_INSTALL_ORDER
    )

    script = (
        f'expected <- setNames(c({versions}), c({names}))\n'
        f'install_order <- c({order})\n'
        f'expected_r <- {r_string(version)}\n'
        f'do_install <- {"TRUE" if install else "FALSE"}\n'
    )

    script += """
options(timeout = 300)

normalize <- function(x) {
    gsub("-", ".", x, fixed = TRUE)
}

observed_version <- function(p) {
    if (!requireNamespace(p, quietly = TRUE)) {
        return(NA_character_)
    }
    as.character(utils::packageDescription(p, fields = "Version"))
}

matches <- function(p) {
    actual <- observed_version(p)
    !is.na(actual) &&
        identical(normalize(actual), normalize(expected[[p]]))
}

stopifnot(
    identical(as.character(getRversion()), expected_r)
)

if (do_install) {

    lib <- Sys.getenv("R_LIBS_USER")

    if (!nzchar(lib) || !dir.exists(lib)) {
        stop("An isolated R_LIBS_USER must be prepared.")
    }

    .libPaths(c(lib, .libPaths()))

    for (p in install_order) {

        if (matches(p)) next

        v <- expected[[p]]

        if (p == "survey") v <- "4.4-2"

        filename <- paste0(p, "_", v, ".tar.gz")

        urls <- c(
            paste0(
                "https://cran.r-project.org/src/contrib/Archive/",
                p, "/", filename
            ),
            paste0(
                "https://cran.r-project.org/src/contrib/",
                filename
            )
        )

        archive <- tempfile(fileext = ".tar.gz")
        downloaded <- FALSE

        for (url in urls) {

            result <- tryCatch(
                suppressWarnings(
                    utils::download.file(
                        url, archive,
                        mode = "wb", quiet = TRUE
                    )
                ),
                error = function(e) 1L
            )

            if (
                identical(as.integer(result), 0L) &&
                file.exists(archive) &&
                file.info(archive)$size > 0
            ) {
                downloaded <- TRUE
                break
            }
        }

        if (!downloaded) {
            stop(paste("Exact package unavailable:", p, v))
        }

        if (p %in% loadedNamespaces()) {
            unloadNamespace(p)
        }

        utils::install.packages(
            archive,
            repos = NULL,
            type = "source",
            lib = lib
        )

        unlink(archive)

        if (!matches(p)) {
            stop(paste("Exact package installation failed:", p))
        }
    }
}

for (p in names(expected)) {

    actual <- observed_version(p)

    if (!matches(p)) {
        stop(
            paste(
                "R dependency mismatch:",
                p, actual, expected[[p]]
            )
        )
    }

    cat(p, actual, "PASS\\n")
}

cat("R dependency versions: 17/17 PASS\\n")
"""

    with tempfile.TemporaryDirectory(
        prefix="shape-ci-r-"
    ) as temporary:

        path = Path(temporary) / "runtime_check.R"
        path.write_text(script, encoding="utf-8")

        subprocess.run(
            [rscript, "--vanilla", str(path)],
            cwd=ROOT,
            check=True,
            timeout=1800 if install else 120
        )


def validate_python(pins):

    require(
        sys.version_info[:3] == (3, 13, 17),
        "Python runtime 3.13.17"
    )

    for name, expected in pins.items():

        actual = metadata.version(name)

        require(
            actual == expected,
            f"Python dependency {name} {expected}"
        )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        check=True,
        timeout=120
    )


def validate_outputs(output):

    expected = EXPECTED_CSV | EXPECTED_FIGURES

    observed = {
        p.relative_to(output).as_posix()
        for p in output.rglob("*")
        if p.is_file()
    }

    require(
        observed == expected | {"manifest.json"},
        "Exact 18-file analytical output inventory"
    )

    manifest = json.loads(
        (output / "manifest.json").read_bytes()
    )

    require(
        manifest["data_origin"] == "SYNTHETIC_DEMO",
        "Synthetic output provenance"
    )

    require(
        manifest["publication_authorized"] is False,
        "Execution grants no publication authorization"
    )

    records = manifest["artifacts"]

    require(
        len(records) == 17
        and {x["file"] for x in records} == expected,
        "Exact 17-artifact manifest"
    )

    for row in records:

        path = output / row["file"]

        require(
            sha(path) == row["sha256"]
            and path.stat().st_size == int(row["bytes"]),
            f"Artifact integrity: {row['file']}"
        )

    total_qa = 0

    for filename, expected_count in QA_COUNTS.items():

        rows = read_csv(output / filename)

        require(
            len(rows) == expected_count
            and all(
                row["status"].strip().upper() == "PASS"
                for row in rows
            ),
            f"{filename}: {expected_count}/{expected_count}"
        )

        total_qa += len(rows)

    require(total_qa == 48, "48/48 analytical QA records")

    for filename in EXPECTED_CSV:

        rows = read_csv(output / filename)

        if rows and "data_origin" in rows[0]:

            require(
                all(
                    row["data_origin"] == "SYNTHETIC_DEMO"
                    for row in rows
                ),
                f"Synthetic classification: {filename}"
            )

        if rows:
            require(
                "synthetic_id" not in rows[0]
                and "respondent_id" not in rows[0],
                f"No respondent identifiers: {filename}"
            )

    benchmarks = {
        "PREVALENCE_BASELINE": (
            0.500000, 0.272635, 0.198457
        ),
        "LOGISTIC": (
            0.701821, 0.474346, 0.178217
        ),
        "XGBOOST": (
            0.656228, 0.409361, 0.189733
        ),
    }

    rows = read_csv(output / "modeling_metrics.csv")

    require(
        len(rows) == 6,
        "Six accepted model evaluation records"
    )

    weighted = [
        row for row in rows
        if row["evaluation_weighting"] == "SURVEY_WEIGHTED"
    ]

    require(
        len(weighted) == 3
        and {row["model"] for row in weighted}
        == set(benchmarks),
        "Three survey-weighted model evaluations"
    )

    for row in weighted:

        expected_metrics = benchmarks[row["model"]]

        actual = [
            float(row[key])
            for key in (
                "auroc", "average_precision", "brier"
            )
        ]

        require(
            all(
                math.isclose(
                    a, b,
                    rel_tol=0,
                    abs_tol=0.000002
                )
                for a, b in zip(
                    actual, expected_metrics
                )
            ),
            f"Accepted predictive benchmark: {row['model']}"
        )

    print("Analytical artifacts: 17/17 PASS")
    print("Analytical QA: 48/48 PASS")


def main():

    parser = argparse.ArgumentParser()

    modes = parser.add_mutually_exclusive_group()

    modes.add_argument(
        "--install-r", action="store_true"
    )

    modes.add_argument(
        "--check-config", action="store_true"
    )

    parser.add_argument("--rscript")

    args = parser.parse_args()

    python_pins = python_specification()
    r_version, r_pins = r_specification()

    if args.check_config:
        print("CI dependency configuration: PASS")
        return

    rscript = (
        args.rscript
        or shutil.which("Rscript")
    )

    require(
        bool(rscript),
        "Rscript executable available"
    )

    if args.install_r:

        run_r(
            rscript,
            r_version,
            r_pins,
            install=True
        )

        return

    validate_python(python_pins)

    run_r(rscript, r_version, r_pins)

    env = os.environ.copy()

    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["MPLBACKEND"] = "Agg"

    env["PATH"] = (
        str(Path(rscript).resolve().parent)
        + os.pathsep
        + env.get("PATH", "")
    )

    with tempfile.TemporaryDirectory(
        prefix="shape-ci-validation-"
    ) as temporary:

        work = Path(temporary)
        junit = work / "pytest.xml"
        output = work / "synthetic-output"

        print("\nExecuting regression tests...", flush=True)

        subprocess.run(
            [
                sys.executable, "-B", "-m", "pytest",
                "-q",
                "-p", "no:cacheprovider",
                f"--junitxml={junit}",
            ],
            cwd=ROOT,
            env=env,
            check=True,
            timeout=600
        )

        cases = ET.parse(junit).getroot().findall(
            ".//testcase"
        )

        require(
            len(cases) == 84
            and not any(
                case.find(tag) is not None
                for case in cases
                for tag in (
                    "failure", "error", "skipped"
                )
            ),
            "84/84 regression tests passed"
        )

        print("\nExecuting synthetic pipeline...", flush=True)

        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m", "demo",
                "--seed", "2026",
                "--n", "2000",
                "--test-fraction", "0.25",
                "--rscript", rscript,
                "--output-dir", str(output),
            ],
            cwd=ROOT,
            env=env,
            check=True,
            timeout=900
        )

        validate_outputs(output)

    print("\nSYNTHETIC CONTINUOUS INTEGRATION: PASS")


if __name__ == "__main__":
    main()
