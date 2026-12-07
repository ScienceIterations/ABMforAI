#!/usr/bin/env python3
"""Scaffolder for new ABM projects with ABMforAI governance pre-configured.

Steps:
1. Copy formal templates (ODD, Model Specification, Decision Log, Experiment Config)
2. Create modular Python/Mesa code and test stubs
3. Initialize the contractual TASKS.md via tools/tasks.py
"""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

DEFAULT_REQUIREMENTS = """mesa>=3.5.0,<4.0.0
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
pytest>=7.0.0
networkx>=3.0
pyyaml>=6.0.0
"""

CODE_STUBS = {
    "agents.py": '"""Agent definitions and behavioral submodels."""\n\nimport mesa\n',
    "model.py": '"""Model controller, initialization, scheduling, and data collection."""\n\nimport mesa\n',
    "metrics.py": '"""Observation functions, statistical aggregations, and plots."""\n',
    "experiments.py": '"""Scenario runner, parameter sweeps, and CSV exporters."""\n',
    "tests/__init__.py": "",
    "tests/test_model.py": '"""Automated verification suite (Checks V1 to V8)."""\n\nimport pytest\n',
}


def scaffold_model(model_name: str, target_dir: Path) -> Path:
    """Create the model directory structure and files from templates."""
    if target_dir.exists():
        sys.exit(f"Error: directory '{target_dir}' already exists.")

    target_dir.mkdir(parents=True, exist_ok=True)
    repo_root = Path(__file__).resolve().parent.parent
    resources_dir = repo_root / ".agents" / "skills" / "abm-modeler" / "resources"

    template_map = {
        "model-specification.md": "model-specification.md",
        "odd-template.md": "odd.md",
        "decision-log.md": "decision-log.md",
        "experiment-config.yaml": "experiment-config.yaml",
    }
    for src_name, dest_name in template_map.items():
        src_path = resources_dir / src_name
        if src_path.exists():
            shutil.copy2(src_path, target_dir / dest_name)

    (target_dir / "requirements.txt").write_text(DEFAULT_REQUIREMENTS, encoding="utf-8")

    for rel_path, stub_content in CODE_STUBS.items():
        dest = target_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(stub_content, encoding="utf-8")

    tasks_script = repo_root / "tools" / "tasks.py"
    tasks_file = target_dir / "TASKS.md"
    subprocess.run(
        [sys.executable, str(tasks_script), "init", "--path", str(tasks_file)],
        check=True,
    )

    readme_content = (
        f"# Model: {model_name}\n\n"
        "Initialized via `tools/scaffold_abm.py` following the ODD protocol and ABMforAI workflow.\n"
    )
    (target_dir / "README.md").write_text(readme_content, encoding="utf-8")

    return target_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold a new ABM model directory")
    parser.add_argument("model_name", help="Name of the new model (e.g., market-dynamics)")
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Parent output directory (default: current directory)",
    )
    args = parser.parse_args()

    dest_dir = Path(args.output_dir) / args.model_name
    created = scaffold_model(args.model_name, dest_dir)
    print(f"\nModel '{args.model_name}' initialized successfully at:\n{created.resolve()}")


if __name__ == "__main__":
    main()
