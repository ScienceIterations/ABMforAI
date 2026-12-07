"""Automated tests for ABMforAI CLI tools and installer.

Uses only the Python standard library (unittest) so it runs with both
`python -m unittest` and `pytest`.
"""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
CLI_JS = REPO_ROOT / "bin" / "cli.js"
EXAMPLE_DIR = REPO_ROOT / "examples" / "opinion-dynamics"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


class TestTasksCLI(unittest.TestCase):
    def test_full_task_lifecycle_with_trailing_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            tasks_file = tmp_path / "TASKS.md"
            evidence_file = tmp_path / "agents.py"
            evidence_file.write_text("# proof\n", encoding="utf-8")

            # init with --path after subcommand
            res = run_py(TOOLS_DIR / "tasks.py", "init", "--path", str(tasks_file))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(tasks_file.exists())

            # add with --path after subcommand
            res = run_py(
                TOOLS_DIR / "tasks.py",
                "add",
                "Implement agent step",
                "--section",
                "Pending",
                "--path",
                str(tasks_file),
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("- [ ] Implement agent step", tasks_file.read_text(encoding="utf-8"))

            # move from Pending to In Progress
            res = run_py(
                TOOLS_DIR / "tasks.py",
                "move",
                "Implement agent",
                "--to",
                "In Progress",
                "--path",
                str(tasks_file),
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            content = tasks_file.read_text(encoding="utf-8")
            self.assertLess(content.index("- [ ] Implement agent step"), content.index("## Pending"))

            # complete fails if evidence does not exist
            res = run_py(
                TOOLS_DIR / "tasks.py",
                "complete",
                "Implement agent",
                "--evidence",
                str(tmp_path / "nonexistent.py"),
                "--path",
                str(tasks_file),
            )
            self.assertNotEqual(res.returncode, 0)

            # complete succeeds with real evidence file
            res = run_py(
                TOOLS_DIR / "tasks.py",
                "complete",
                "Implement agent",
                "--evidence",
                str(evidence_file),
                "--path",
                str(tasks_file),
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            content = tasks_file.read_text(encoding="utf-8")
            self.assertIn("- [x] Implement agent step", content)
            self.assertIn("approved by researcher", content)

            # remove works with --path before subcommand too
            res = run_py(
                TOOLS_DIR / "tasks.py",
                "--path",
                str(tasks_file),
                "remove",
                "Implement agent",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertNotIn("Implement agent step", tasks_file.read_text(encoding="utf-8"))


class TestOddValidator(unittest.TestCase):
    def test_example_model_passes(self) -> None:
        res = run_py(TOOLS_DIR / "odd_validator.py", str(EXAMPLE_DIR))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("Verdict: PASS.", res.stdout)

    def test_flags_missing_sections_and_blocking_tags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "odd.md").write_text(
                "# ODD\n## 1. Purpose\n[DECISION NEEDED] Choose topology\n"
                "[ASSUMPTION] Fixed grid (decision-log #99)\n",
                encoding="utf-8",
            )
            res = run_py(TOOLS_DIR / "odd_validator.py", str(tmp_path))
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Missing canonical sections", res.stdout)
            self.assertIn("Blocking tag found", res.stdout)
            self.assertIn("decision-log.md", res.stdout)


class TestScaffoldAndVerify(unittest.TestCase):
    def test_scaffold_creates_complete_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_py(
                TOOLS_DIR / "scaffold_abm.py",
                "demo-model",
                "--output-dir",
                tmp,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            model_dir = Path(tmp) / "demo-model"
            expected = [
                "odd.md",
                "model-specification.md",
                "decision-log.md",
                "experiment-config.yaml",
                "requirements.txt",
                "agents.py",
                "model.py",
                "metrics.py",
                "experiments.py",
                "tests/__init__.py",
                "tests/test_model.py",
                "TASKS.md",
                "README.md",
            ]
            for rel in expected:
                self.assertTrue((model_dir / rel).exists(), f"Missing {rel}")

    def test_verify_model_reports_missing_tests_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_py(TOOLS_DIR / "verify_model.py", "--model-dir", tmp)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Verdict: FAIL", res.stdout)


class TestNodeCLI(unittest.TestCase):
    def test_doctor_and_setup(self) -> None:
        doc = subprocess.run(
            ["node", str(CLI_JS), "doctor"],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(doc.returncode, 0, doc.stdout + doc.stderr)
        self.assertIn("HEALTHY", doc.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            dry = subprocess.run(
                ["node", str(CLI_JS), "setup", "--target", tmp, "--dry-run"],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertFalse((Path(tmp) / "AGENTS.md").exists())

            real = subprocess.run(
                ["node", str(CLI_JS), "setup", "--target", tmp],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(real.returncode, 0, real.stdout + real.stderr)

            doc_tmp = subprocess.run(
                ["node", str(CLI_JS), "doctor", "--target", tmp],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(doc_tmp.returncode, 0, doc_tmp.stdout + doc_tmp.stderr)
            self.assertIn("HEALTHY", doc_tmp.stdout)


if __name__ == "__main__":
    unittest.main()
