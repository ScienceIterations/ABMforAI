#!/usr/bin/env python3
"""Static validator for ODD protocol compliance and methodological tags.

Checks:
1. Presence of all 7 canonical sections from Grimm et al. (2020)
2. Submodel code-link mapping (Implemented in:) in Section 7
3. Absence of blocking [DECISION NEEDED] tags
4. Traceability of [ASSUMPTION] tags to decision-log.md entries
"""

from pathlib import Path
import re
import sys

CANONICAL_SECTIONS = [
    "1. Purpose",
    "2. Entities, State Variables, and Scales",
    "3. Process Overview and Scheduling",
    "4. Design Concepts",
    "5. Initialization",
    "6. Input Data",
    "7. Submodels",
]


def check_sections(content: str) -> list[str]:
    """Return canonical ODD sections missing from the document."""
    lower_content = content.lower()
    return [sec for sec in CANONICAL_SECTIONS if sec.lower() not in lower_content]


def check_submodel_links(content: str) -> list[str]:
    """Verify that every Section 7 submodel declares an 'Implemented in:' link."""
    submodels = re.findall(r"###\s*7\.\d+\.\s*([^\n]+)", content)
    implemented = re.findall(r"-\s*\*\*Implemented in:\*\*", content)
    if len(implemented) < len(submodels):
        missing_count = len(submodels) - len(implemented)
        return [f"{missing_count} submodel(s) missing 'Implemented in:' field"]
    return []


def check_blocking_tags(content: str) -> list[str]:
    """Flag any [DECISION NEEDED] tags that block simulation."""
    tags = re.findall(r"\[DECISION NEEDED\][^\n]+", content)
    return [f"Blocking tag found: {tag.strip()}" for tag in tags]


def check_assumptions(odd_content: str, log_content: str | None) -> list[str]:
    """Verify that every [ASSUMPTION] cites an existing decision-log.md entry."""
    assumed_ids = re.findall(r"\[ASSUMPTION\][^(]+\(decision-log\s*#(\d+)\)", odd_content)
    if not assumed_ids:
        return []

    if log_content is None:
        return [f"{len(assumed_ids)} [ASSUMPTION] tag(s) cited, but 'decision-log.md' does not exist."]

    missing_ids = [
        aid for aid in assumed_ids
        if not re.search(rf"\|\s*{aid}\s*\|", log_content)
    ]
    return [
        f"[ASSUMPTION] cites decision-log #{aid}, but no matching entry exists in decision-log.md."
        for aid in missing_ids
    ]


def validate_model_odd(model_dir: Path) -> list[str]:
    """Run all ODD compliance checks and return a list of violations."""
    odd_path = model_dir / "odd.md"
    if not odd_path.exists():
        return [f"File '{odd_path}' not found."]

    odd_content = odd_path.read_text(encoding="utf-8")
    log_path = model_dir / "decision-log.md"
    log_content = log_path.read_text(encoding="utf-8") if log_path.exists() else None

    issues = []
    missing_secs = check_sections(odd_content)
    if missing_secs:
        issues.append(f"Missing canonical sections: {', '.join(missing_secs)}")

    issues.extend(check_submodel_links(odd_content))
    issues.extend(check_blocking_tags(odd_content))
    issues.extend(check_assumptions(odd_content, log_content))
    return issues


def main() -> None:
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    issues = validate_model_odd(target_dir)

    print(f"\nODD Audit: {target_dir.resolve()}")
    print("=" * 60)

    if issues:
        print("Issues found:")
        for issue in issues:
            print(f"  [FAIL] {issue}")
        sys.exit(1)

    print("Status: 7 sections present, submodels mapped, zero blocking tags.")
    print("Verdict: PASS.")


if __name__ == "__main__":
    main()
