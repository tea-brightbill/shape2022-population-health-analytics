"""Integration and export-governance tests for the synthetic CLI."""

from pathlib import Path
import json
import subprocess
import sys

import pandas as pd
import pytest

from demo.config import DATA_ORIGIN, DemoConfig
from demo import pipeline
from demo.__main__ import main


@pytest.fixture(scope="module")
def completed_run(tmp_path_factory):

    parent = tmp_path_factory.mktemp(
        "shape_pipeline"
    )

    output = parent / "result"

    manifest = pipeline.run_pipeline(
        DemoConfig(),
        output
    )

    return output, manifest


def test_integrated_output_contract(completed_run):

    output, manifest = completed_run

    assert manifest["artifact_count"] == 17

    assert len(list(output.glob("*.csv"))) == 15

    assert len(list(output.glob("*.png"))) == 2

    assert len(list(output.iterdir())) == 18

    assert manifest["analytical_qa"] == "PASS"

    assert manifest["data_origin"] == DATA_ORIGIN

    assert not manifest["original_shape_data_required"]

    assert not manifest["respondent_level_exports"]

    assert not manifest["trained_model_exports"]

    assert not manifest["publication_authorized"]

    assert manifest["configuration"] == {
        "seed": 2026,
        "n": 2000,
        "test_fraction": 0.25,
    }

    assert len(manifest["qa_record_counts"]) == 4


def test_manifest_roundtrip_and_fingerprints(completed_run):

    output, manifest = completed_run

    loaded = json.loads(
        (output / "manifest.json").read_text(
            encoding="utf-8"
        )
    )

    assert loaded == manifest

    for row in loaded["artifacts"]:

        path = output / row["file"]

        assert path.is_file()

        assert path.stat().st_size == row["bytes"]

        assert pipeline.file_sha256(path) == row["sha256"]


def test_csv_provenance_and_privacy(completed_run):

    output, manifest = completed_run

    forbidden = {
        "synthetic_id",
        "respondent_id",
        "patient_id",
        "record_id",
    }

    for row in manifest["artifacts"]:

        if row["kind"] != "aggregate_csv":

            continue

        frame = pd.read_csv(
            output / row["file"]
        )

        assert len(frame) == row["rows"]

        assert list(frame.columns) == row["columns"]

        assert frame["data_origin"].eq(DATA_ORIGIN).all()

        assert not forbidden.intersection(
            str(c).lower() for c in frame.columns
        )

        if row["file"].endswith("_qa.csv"):

            assert frame["status"].eq("PASS").all()


def test_generated_figures(completed_run):

    output, _ = completed_run

    for name in pipeline.FIGURE_NAMES:

        path = output / name

        assert path.read_bytes().startswith(
            bytes.fromhex("89504e470d0a1a0a")
        )

        assert path.stat().st_size > 1000


def test_existing_destination_not_overwritten(
    tmp_path, monkeypatch
):

    target = tmp_path / "existing"

    target.mkdir()

    sentinel = target / "preserve.txt"

    sentinel.write_text(
        "preserve",
        encoding="utf-8"
    )

    def unexpected(*args, **kwargs):

        pytest.fail(
            "Existing output must be rejected before analysis"
        )

    monkeypatch.setattr(
        pipeline,
        "collect_tables",
        unexpected
    )

    with pytest.raises(
        ValueError,
        match="already exists"
    ):

        pipeline.run_pipeline(
            DemoConfig(),
            target
        )

    assert sentinel.read_text(
        encoding="utf-8"
    ) == "preserve"


def test_repository_destination_rejected():

    target = pipeline.SOURCE_ROOT / (
        "forbidden_pipeline_output"
    )

    with pytest.raises(
        ValueError,
        match="outside the source repository"
    ):

        pipeline.validate_destination(target)


def test_analytical_failure_creates_no_output(
    tmp_path, monkeypatch
):

    target = tmp_path / "failed_analysis"

    def fail(*args, **kwargs):

        raise RuntimeError(
            "Synthetic analytical failure"
        )

    monkeypatch.setattr(
        pipeline,
        "collect_tables",
        fail
    )

    with pytest.raises(
        RuntimeError,
        match="Synthetic analytical failure"
    ):

        pipeline.run_pipeline(
            DemoConfig(),
            target
        )

    assert not target.exists()


def test_export_failure_rolls_back(
    tmp_path, monkeypatch
):

    target = tmp_path / "failed_export"

    monkeypatch.setattr(
        pipeline,
        "collect_tables",
        lambda *a, **k: {
            "example": pd.DataFrame({
                "value": [1],
                "data_origin": [DATA_ORIGIN],
            })
        }
    )

    def fail(*args, **kwargs):

        raise RuntimeError(
            "Synthetic figure export failure"
        )

    monkeypatch.setattr(
        pipeline,
        "write_figures",
        fail
    )

    with pytest.raises(
        RuntimeError,
        match="Synthetic figure export failure"
    ):

        pipeline.run_pipeline(
            DemoConfig(),
            target
        )

    assert not target.exists()


def test_cli_help():

    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "demo",
            "--help"
        ],
        cwd=pipeline.SOURCE_ROOT,
        capture_output=True,
        text=True,
        check=True
    )

    assert "--output-dir" in result.stdout

    assert "--seed" in result.stdout

    assert "--test-fraction" in result.stdout


def test_invalid_configuration_rejected(tmp_path):

    target = tmp_path / "invalid_config"

    code = main([
        "--n", "1",
        "--output-dir", str(target)
    ])

    assert code != 0

    assert not target.exists()
