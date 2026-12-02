"""Command-line entry point for the synthetic SHAPE demonstration."""

import argparse
import sys

from .config import DemoConfig
from .pipeline import (
    DISCLAIMER,
    PIPELINE_VERSION,
    run_pipeline,
)


def build_parser():

    parser = argparse.ArgumentParser(
        prog="python -m demo",
        description=(
            "Execute a synthetic-only population health "
            "analytical demonstration."
        )
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
        help="Synthetic generation and primary model seed"
    )

    parser.add_argument(
        "--n",
        type=int,
        default=2000,
        help="Synthetic population size"
    )

    parser.add_argument(
        "--test-fraction",
        type=float,
        default=0.25,
        help="Requested held-out PSU fraction"
    )

    parser.add_argument(
        "--output-dir",
        required=True,
        help=(
            "New output directory outside the source "
            "repository; existing parent required"
        )
    )

    parser.add_argument(
        "--rscript",
        default=None,
        help="Optional explicit Rscript executable"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=PIPELINE_VERSION
    )

    return parser


def main(argv=None):

    args = build_parser().parse_args(argv)

    try:

        config = DemoConfig(
            seed=args.seed,
            n=args.n,
            test_fraction=args.test_fraction
        )

        print(DISCLAIMER, flush=True)

        manifest = run_pipeline(
            config,
            args.output_dir,
            rscript=args.rscript
        )

    except Exception as exc:

        print(
            "ERROR: " + str(exc),
            file=sys.stderr
        )

        return 1

    print("Analytical QA: PASS")

    print(
        "Aggregate artifacts:",
        manifest["artifact_count"]
    )

    print("Execution manifest: manifest.json")

    print("Original SHAPE data required: NO")

    print("Publication authorized: NO")

    print("SYNTHETIC PIPELINE: PASS")

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
