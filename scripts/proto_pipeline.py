#!/usr/bin/env python3
"""Run prototype delivery pipeline in a single command."""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class StepResult:
    name: str
    command: list[str]
    returncode: int
    stdout: str
    stderr: str


def run_step(name: str, command: list[str], cwd: Path) -> StepResult:
    result = subprocess.run(
        command,
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    return StepResult(
        name=name,
        command=command,
        returncode=result.returncode,
        stdout=result.stdout.strip(),
        stderr=result.stderr.strip(),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run backlog + traceability + acceptance + handoff pipeline."
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root path (default: current directory)",
    )
    parser.add_argument(
        "--strict-ready",
        action="store_true",
        help="Fail handoff export if any story is not accepted",
    )
    parser.add_argument(
        "--acceptance-output",
        default="docs/product/handoff/acceptance-summary.json",
        help="Output path for aggregated acceptance report JSON",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.project_root).resolve()
    python_bin = sys.executable

    xlsx_path = root / "docs" / "product backlog.xlsx"
    if xlsx_path.exists():
        sync_step = (
            "sync_backlog_from_xlsx",
            [python_bin, ".agent/scripts/import_product_backlog_xlsx.py", "--skip-markdown"],
        )
    else:
        sync_step = (
            "sync_backlog_from_md",
            [python_bin, ".agent/scripts/sync_backlog_from_md.py"],
        )

    steps: list[tuple[str, list[str]]] = [
        sync_step,
        (
            "backlog_check",
            [python_bin, ".agent/skills/proto-story-spec/scripts/backlog_check.py"],
        ),
        (
            "traceability_check",
            [
                python_bin,
                ".agent/skills/proto-traceability-linker/scripts/traceability_check.py",
            ],
        ),
        (
            "acceptance_report",
            [
                python_bin,
                ".agent/skills/proto-acceptance-tracker/scripts/acceptance_tracker.py",
                "report",
                "--output",
                args.acceptance_output,
            ],
        ),
    ]

    handoff_cmd = [
        python_bin,
        ".agent/skills/proto-handoff-exporter/scripts/export_handoff.py",
    ]
    if args.strict_ready:
        handoff_cmd.append("--strict-ready")
    steps.append(("handoff_export", handoff_cmd))

    print(f"[info] project_root={root}")
    print(f"[info] strict_ready={args.strict_ready}")
    print(f"[info] source_mode={'xlsx' if xlsx_path.exists() else 'markdown'}")

    results: list[StepResult] = []
    for name, command in steps:
        print(f"[run] {name}: {' '.join(command)}")
        step = run_step(name, command, root)
        results.append(step)

        if step.stdout:
            print(step.stdout)
        if step.stderr:
            print(step.stderr)

        if step.returncode != 0:
            print(f"[fail] step={name} exit_code={step.returncode}")
            break
        print(f"[ok] step={name}")

    failed = [r for r in results if r.returncode != 0]
    if failed:
        print("[summary] pipeline failed")
        return 1

    print("[summary] pipeline passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
