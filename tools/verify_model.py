#!/usr/bin/env python3
"""Automated integrity and test runner for ABM models.

Checks:
1. Presence of experiment-config.yaml
2. Execution of the pytest verification suite in tests/
"""

import argparse
from pathlib import Path
import subprocess
import sys


def run_tests(model_dir: Path) -> tuple[int, str]:
    """Run the pytest suite inside the model's tests/ directory."""
    tests_dir = model_dir / "tests"
    if not tests_dir.exists():
        return (
            1,
            f"Tests directory '{tests_dir}' not found. "
            "Pass a model directory, e.g. --model-dir examples/opinion-dynamics.",
        )

    cmd = [sys.executable, "-m", "pytest", str(tests_dir), "-v"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout or result.stderr
    return result.returncode, output.strip()


def check_config(model_dir: Path) -> list[str]:
    """Verify that experiment-config.yaml exists in the model directory."""
    config_path = model_dir / "experiment-config.yaml"
    if not config_path.exists():
        return [f"Warning: '{config_path.name}' not found."]
    return []


def verify_model(model_dir: Path) -> int:
    """Orchestrate model verification and print a concise report."""
    print(f"\nModel Verification: {model_dir.resolve()}")
    print("=" * 60)

    warnings = check_config(model_dir)
    for warning in warnings:
        print(f"  {warning}")

    code, test_output = run_tests(model_dir)
    print("\nTest Execution (pytest):")
    print("-" * 60)
    print(test_output)
    print("-" * 60)

    if code != 0:
        print("\nVerdict: FAIL - Automated verification tests failed.")
        return 1

    print("\nVerdict: PASS - All integrity tests passed.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated verification runner for an ABM model.")
    parser.add_argument("path", nargs="?", default=".", help="Model directory (default: .)")
    parser.add_argument("--model-dir", dest="model_dir", default=None, help="Path to the model directory")
    args = parser.parse_args()
    target_dir = Path(args.model_dir if args.model_dir else args.path)
    exit_code = verify_model(target_dir)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
