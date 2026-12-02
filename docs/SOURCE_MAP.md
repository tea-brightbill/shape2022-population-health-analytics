# Software Source Map

Validated isolated synthetic software inventory.
This inventory describes the core synthetic analytical software, rather than the complete repository file inventory.

| Relative path | File type |
|---|---|
| `demo/__init__.py` | .py |
| `demo/__main__.py` | .py |
| `demo/analytics.py` | .py |
| `demo/config.py` | .py |
| `demo/engineering.py` | .py |
| `demo/modeling.py` | .py |
| `demo/pipeline.py` | .py |
| `demo/sensitivity.py` | .py |
| `demo/survey.py` | .py |
| `demo/survey_inference.R` | .R |
| `demo/synthetic_data.py` | .py |
| `demo/validation.py` | .py |
| `requirements-demo-lock.txt` | .txt |
| `requirements-demo-r.json` | .json |
| `requirements-demo.txt` | .txt |
| `src/shape_utils.py` | .py |
| `tests/test_demo_analytics.py` | .py |
| `tests/test_demo_contract.py` | .py |
| `tests/test_demo_modeling.py` | .py |
| `tests/test_demo_pipeline.py` | .py |
| `tests/test_demo_sensitivity.py` | .py |
| `tests/test_demo_survey.py` | .py |
| `tests/test_demo_synthetic_data.py` | .py |

Total validated source files: 23.

## Execution interface

- Module entry point: `demo/__main__.py`
- Application invocation: `python -m demo`
- Input mode: deterministic synthetic generation
- Output mode: aggregate analytical tables and figures

## Regression test files

- `tests/test_demo_analytics.py`
- `tests/test_demo_contract.py`
- `tests/test_demo_modeling.py`
- `tests/test_demo_pipeline.py`
- `tests/test_demo_sensitivity.py`
- `tests/test_demo_survey.py`
- `tests/test_demo_synthetic_data.py`

Previously accepted independent regression tests: 84/84.

The standalone software is distributed under the MIT License. Original research notebooks, data and private artifacts are excluded.

Automated validation entry point: `scripts/ci_validate.py`.
Hosted workflow: `.github/workflows/ci.yml`.
