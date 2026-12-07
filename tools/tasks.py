#!/usr/bin/env python3
"""Simple CLI to manage TASKS.md without direct text editing.

Supported operations:
  python tools/tasks.py init [--path TASKS.md]
  python tools/tasks.py add "description" [--section Pending|In Progress|Decisions Needed] [--path TASKS.md]
  python tools/tasks.py move "task_substring" --to Pending|In Progress|Decisions Needed [--path TASKS.md]
  python tools/tasks.py complete "task_substring" --evidence <file> [--approver researcher] [--path TASKS.md]
  python tools/tasks.py remove "task_substring" [--path TASKS.md]
"""

import argparse
from datetime import date
from pathlib import Path
import sys

TEMPLATE = """# Tasks

## In Progress

## Pending

## Decisions Needed

## Completed
"""

ACTIVE_SECTIONS = ["Pending", "In Progress", "Decisions Needed"]


def _resolve_path(args: argparse.Namespace) -> Path:
    return Path(args.path or "TASKS.md")


def _insert_into_section(content: str, section: str, line: str) -> str:
    section_header = f"## {section}"
    if section_header not in content:
        sys.exit(f"Section '{section_header}' not found.")
    parts = content.split(section_header, 1)
    remainder = parts[1].lstrip("\n")
    return f"{parts[0]}{section_header}\n{line}\n{remainder}"


def cmd_init(args: argparse.Namespace) -> None:
    path = _resolve_path(args)
    if path.exists():
        print(f"File already exists: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE, encoding="utf-8")
    print(f"Created: {path}")


def cmd_add(args: argparse.Namespace) -> None:
    path = _resolve_path(args)
    if not path.exists():
        sys.exit(f"File not found: {path}")

    content = path.read_text(encoding="utf-8")
    updated = _insert_into_section(content, args.section, f"- [ ] {args.text}")
    path.write_text(updated, encoding="utf-8")
    print(f"Added to '{args.section}': {args.text}")


def cmd_move(args: argparse.Namespace) -> None:
    path = _resolve_path(args)
    if not path.exists():
        sys.exit(f"File not found: {path}")

    lines = path.read_text(encoding="utf-8").splitlines()
    target_idx = None
    for idx, line in enumerate(lines):
        if line.startswith("- [ ]") and args.task.lower() in line.lower():
            target_idx = idx
            break

    if target_idx is None:
        sys.exit(f"Pending task matching '{args.task}' not found (- [ ]).")

    moved_line = lines.pop(target_idx)
    content = "\n".join(lines) + "\n"
    updated = _insert_into_section(content, args.to, moved_line)
    path.write_text(updated, encoding="utf-8")
    print(f"Moved to '{args.to}': {moved_line}")


def cmd_complete(args: argparse.Namespace) -> None:
    path = _resolve_path(args)
    if not path.exists():
        sys.exit(f"File not found: {path}")

    evidence_path = Path(args.evidence)
    if not evidence_path.exists() and not (path.parent / evidence_path).exists():
        sys.exit(f"Error: evidence file '{args.evidence}' does not exist on disk.")

    lines = path.read_text(encoding="utf-8").splitlines()
    target_idx = None
    for idx, line in enumerate(lines):
        if line.startswith("- [ ]") and args.task.lower() in line.lower():
            target_idx = idx
            break

    if target_idx is None:
        sys.exit(f"Pending task matching '{args.task}' not found (- [ ]).")

    raw_text = lines.pop(target_idx).replace("- [ ]", "", 1).strip()
    today = date.today().isoformat()
    completed_entry = (
        f"- [x] {raw_text} (evidence: {args.evidence}; approved by {args.approver} {today})"
    )

    try:
        completed_sec_idx = lines.index("## Completed")
        lines.insert(completed_sec_idx + 1, completed_entry)
    except ValueError:
        lines.extend(["", "## Completed", completed_entry])

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Completed: {completed_entry}")


def cmd_remove(args: argparse.Namespace) -> None:
    path = _resolve_path(args)
    if not path.exists():
        sys.exit(f"File not found: {path}")

    content = path.read_text(encoding="utf-8")
    lines = [
        line
        for line in content.splitlines()
        if not (line.startswith("- [") and args.task.lower() in line.lower())
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Removed: {args.task}")


def _add_path_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--path",
        default=argparse.SUPPRESS,
        help="Path to TASKS.md (default: TASKS.md)",
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simple CLI manager for TASKS.md")
    parser.add_argument("--path", default="TASKS.md", help="Path to TASKS.md (default: TASKS.md)")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init", help="Create an empty TASKS.md with the 4 canonical sections")
    _add_path_arg(p_init)
    p_init.set_defaults(func=cmd_init)

    p_add = sub.add_parser("add", help="Add a task to a section")
    p_add.add_argument("text", help="Task description")
    p_add.add_argument(
        "--section",
        default="Pending",
        choices=ACTIVE_SECTIONS,
        help="Target section (default: Pending)",
    )
    _add_path_arg(p_add)
    p_add.set_defaults(func=cmd_add)

    p_move = sub.add_parser("move", help="Move an open task between active sections")
    p_move.add_argument("task", help="Substring identifying the task to move")
    p_move.add_argument(
        "--to",
        required=True,
        choices=ACTIVE_SECTIONS,
        help="Destination section",
    )
    _add_path_arg(p_move)
    p_move.set_defaults(func=cmd_move)

    p_comp = sub.add_parser("complete", help="Mark a task as completed with disk evidence")
    p_comp.add_argument("task", help="Substring identifying the task to complete")
    p_comp.add_argument("--evidence", required=True, help="Path to file proving completion")
    p_comp.add_argument("--approver", default="researcher", help="Approver (default: researcher)")
    _add_path_arg(p_comp)
    p_comp.set_defaults(func=cmd_complete)

    p_rem = sub.add_parser("remove", help="Remove a task matching a substring")
    p_rem.add_argument("task", help="Substring identifying the task to remove")
    _add_path_arg(p_rem)
    p_rem.set_defaults(func=cmd_remove)

    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
