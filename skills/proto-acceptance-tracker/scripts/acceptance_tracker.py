#!/usr/bin/env python3
"""Update and report acceptance progress for prototype stories."""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
AC_CHECKBOX_RE = re.compile(r"^(\s*-\s*\[)([ xX!~\-])(\]\s*.+)$")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def normalize_header(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def find_story(
    backlog: dict[str, Any], story_id: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    for initiative in backlog.get("initiatives", []):
        for epic in initiative.get("epics", []):
            for story in epic.get("stories", []):
                if story.get("story_id") == story_id:
                    return initiative, epic, story
    raise ValueError(f"story_id not found: {story_id}")


def compute_score(
    accepted_criteria: int, total_criteria: int, client_pct: float
) -> tuple[float, float]:
    if total_criteria <= 0:
        raise ValueError("total_criteria must be > 0")
    if accepted_criteria < 0 or accepted_criteria > total_criteria:
        raise ValueError("accepted_criteria must be between 0 and total_criteria")
    if client_pct < 0 or client_pct > 100:
        raise ValueError("client_pct must be between 0 and 100")

    criteria_pct = (accepted_criteria / total_criteria) * 100
    weighted_score = 0.7 * criteria_pct + 0.3 * client_pct
    return round(criteria_pct, 2), round(weighted_score, 2)


def append_log(
    log_path: Path,
    row: dict[str, Any],
) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    exists = log_path.exists()
    fieldnames = [
        "timestamp",
        "initiative_id",
        "epic_id",
        "story_id",
        "accepted_criteria",
        "total_criteria",
        "criteria_pct",
        "client_pct",
        "story_points",
        "weighted_score",
        "decision",
        "feedback",
        "next_action",
    ]
    with log_path.open("a", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def sync_backlog_from_source(project_root: Path) -> str:
    xlsx_path = project_root / "docs" / "product backlog.xlsx"
    if xlsx_path.exists():
        command = [
            sys.executable,
            ".agent/scripts/import_product_backlog_xlsx.py",
            "--skip-markdown",
        ]
        mode = "xlsx"
    else:
        command = [sys.executable, ".agent/scripts/sync_backlog_from_md.py"]
        mode = "markdown"

    result = subprocess.run(
        command,
        cwd=str(project_root),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = result.stdout or result.stderr or "source sync failed"
        raise RuntimeError(message.strip())
    return mode


def parse_frontmatter(text: str, path: Path) -> tuple[dict[str, str], int, int]:
    match = FRONTMATTER_RE.search(text)
    if not match:
        raise ValueError(f"{path}: missing frontmatter")
    frontmatter: dict[str, str] = {}
    for raw in match.group(1).splitlines():
        line = raw.strip()
        if not line:
            continue
        if ":" not in line:
            raise ValueError(f"{path}: invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        frontmatter[key.strip()] = value.strip()
    return frontmatter, match.start(), match.end()


def render_frontmatter(frontmatter: dict[str, str]) -> str:
    ordered_keys = [
        "story_id",
        "initiative_id",
        "epic_id",
        "title",
        "priority",
        "story_points",
        "status",
        "acceptance_percent",
        "last_client_score",
        "last_decision",
        "last_feedback",
        "next_action",
        "updated_at",
    ]
    lines = ["---"]
    for key in ordered_keys:
        if key in frontmatter:
            lines.append(f"{key}: {frontmatter[key]}")
    for key in sorted(frontmatter.keys()):
        if key not in ordered_keys:
            lines.append(f"{key}: {frontmatter[key]}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def find_story_markdown_file(project_root: Path, story_id: str) -> Path:
    stories_dir = project_root / "docs" / "product" / "stories"
    if not stories_dir.exists():
        raise ValueError(f"stories folder not found: {stories_dir}")
    for path in sorted(stories_dir.glob("*.md"), key=lambda p: p.name):
        text = path.read_text(encoding="utf-8")
        frontmatter, _, _ = parse_frontmatter(text, path)
        if frontmatter.get("story_id") == story_id:
            return path
    raise ValueError(f"story markdown not found for {story_id}")


def update_criteria_checkboxes(
    text: str, accepted_criteria: int, total_criteria: int, path: Path
) -> str:
    lines = text.splitlines()
    start_idx = -1
    end_idx = len(lines)

    for i, line in enumerate(lines):
        if line.strip().lower() == "## acceptance criteria":
            start_idx = i + 1
            break

    if start_idx == -1:
        raise ValueError(f"{path}: missing '## Acceptance Criteria' section")

    for i in range(start_idx, len(lines)):
        if lines[i].startswith("## "):
            end_idx = i
            break

    checkbox_indices: list[int] = []
    for i in range(start_idx, end_idx):
        if AC_CHECKBOX_RE.match(lines[i]):
            checkbox_indices.append(i)

    if len(checkbox_indices) != total_criteria:
        raise ValueError(
            f"{path}: total_criteria={total_criteria} but found {len(checkbox_indices)} checkbox criteria"
        )

    for index, line_idx in enumerate(checkbox_indices):
        match = AC_CHECKBOX_RE.match(lines[line_idx])
        if not match:
            continue
        mark = "x" if index < accepted_criteria else " "
        lines[line_idx] = f"{match.group(1)}{mark}{match.group(3)}"

    return "\n".join(lines) + "\n"


def append_feedback_log(
    text: str,
    timestamp: str,
    decision: str,
    client_pct: float,
    weighted: float,
    feedback: str,
    next_action: str,
) -> str:
    clean_feedback = (feedback or "").replace("|", "/").strip()
    clean_next = (next_action or "").replace("|", "/").strip()
    entry = (
        f"- {timestamp} | decision={decision} | client_pct={client_pct} | "
        f"weighted={weighted} | feedback={clean_feedback or '-'} | next_action={clean_next or '-'}"
    )

    lines = text.splitlines()
    section_idx = -1
    section_end = len(lines)

    for i, line in enumerate(lines):
        if line.strip().lower() == "## feedback log":
            section_idx = i
            break

    if section_idx == -1:
        suffix = "\n## Feedback Log\n\n" + entry + "\n"
        if text.endswith("\n"):
            return text + suffix
        return text + "\n" + suffix

    for i in range(section_idx + 1, len(lines)):
        if lines[i].startswith("## "):
            section_end = i
            break

    updated = lines[:section_end] + [entry] + lines[section_end:]
    return "\n".join(updated) + "\n"


def format_number(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def update_story_markdown(
    project_root: Path,
    story_id: str,
    status: str,
    weighted: float,
    client_pct: float,
    decision: str,
    feedback: str,
    next_action: str,
    accepted_criteria: int,
    total_criteria: int,
    now: str,
) -> None:
    story_path = find_story_markdown_file(project_root, story_id)
    text = story_path.read_text(encoding="utf-8")
    frontmatter, start, end = parse_frontmatter(text, story_path)

    frontmatter["status"] = status
    frontmatter["acceptance_percent"] = format_number(weighted)
    frontmatter["last_client_score"] = format_number(client_pct)
    frontmatter["last_decision"] = decision
    frontmatter["last_feedback"] = feedback
    frontmatter["next_action"] = next_action
    frontmatter["updated_at"] = now

    body = text[end:]
    body = update_criteria_checkboxes(body, accepted_criteria, total_criteria, story_path)
    body = append_feedback_log(
        body, now, decision, client_pct, weighted, feedback, next_action
    )

    rendered = render_frontmatter(frontmatter) + body.lstrip("\n")
    story_path.write_text(rendered, encoding="utf-8")


def map_internal_status_to_excel(status: str) -> str:
    mapping = {
        "draft": "Backlog",
        "ready": "Refinado",
        "in_dev": "Em Desenvolvimento",
        "review": "Em Review",
        "accepted": "Concluido",
    }
    return mapping.get(status, "Backlog")


def update_story_excel(
    project_root: Path,
    story_id: str,
    status: str,
    weighted: float,
    client_pct: float,
    decision: str,
    feedback: str,
    next_action: str,
    now: str,
) -> None:
    xlsx_path = project_root / "docs" / "product backlog.xlsx"
    workbook = openpyxl.load_workbook(xlsx_path)
    if "Product Backlog" not in workbook.sheetnames:
        raise ValueError("Sheet 'Product Backlog' not found in xlsx")
    sheet = workbook["Product Backlog"]

    header_map: dict[str, int] = {}
    for col in range(1, sheet.max_column + 1):
        key = normalize_header(sheet.cell(1, col).value)
        if key:
            header_map[key] = col

    def col_for(*aliases: str) -> int | None:
        for alias in aliases:
            key = normalize_header(alias)
            if key in header_map:
                return header_map[key]
        return None

    id_col = col_for("ID")
    status_col = col_for("Status")
    decision_col = col_for("Decisão Cliente (accept / revise / reject)")
    score_col = col_for("Nota Cliente (%) (0/25/50/75/100)")
    next_action_col = col_for("Próxima Ação")
    feedback_date_col = col_for("Data Último Feedback")
    notes_col = col_for("Observações", "Observacoes")

    missing = []
    if id_col is None:
        missing.append("ID")
    if status_col is None:
        missing.append("Status")
    if decision_col is None:
        missing.append("Decisão Cliente (accept / revise / reject)")
    if score_col is None:
        missing.append("Nota Cliente (%) (0/25/50/75/100)")
    if next_action_col is None:
        missing.append("Próxima Ação")
    if feedback_date_col is None:
        missing.append("Data Último Feedback")
    if notes_col is None:
        missing.append("Observações")
    if missing:
        raise ValueError("Missing required Excel columns: " + ", ".join(missing))

    found_row = None
    for row_idx in range(2, sheet.max_row + 1):
        cell_value = sheet.cell(row_idx, id_col).value
        if str(cell_value).strip() == story_id:
            found_row = row_idx
            break
    if found_row is None:
        raise ValueError(f"story_id not found in xlsx: {story_id}")

    sheet.cell(found_row, status_col).value = map_internal_status_to_excel(status)
    sheet.cell(found_row, decision_col).value = decision
    sheet.cell(found_row, score_col).value = client_pct
    sheet.cell(found_row, next_action_col).value = next_action or "-"
    sheet.cell(found_row, feedback_date_col).value = now
    sheet.cell(found_row, notes_col).value = feedback or "-"
    workbook.save(xlsx_path)


def update_command(args: argparse.Namespace) -> int:
    project_root = Path(args.project_root).resolve()
    backlog_path = project_root / args.backlog
    log_path = project_root / args.log
    source_mode = sync_backlog_from_source(project_root)
    backlog_before = load_json(backlog_path)
    _, _, story_before = find_story(backlog_before, args.story_id)

    criteria_pct, weighted = compute_score(
        args.accepted_criteria, args.total_criteria, args.client_pct
    )

    decision = args.decision.lower()
    if decision not in {"accept", "revise", "reject"}:
        raise ValueError("decision must be one of: accept, revise, reject")

    if decision == "accept" and weighted >= 90:
        status = "accepted"
    elif weighted >= 70:
        status = "review"
    else:
        status = "in_dev"

    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    if source_mode == "xlsx":
        update_story_excel(
            project_root=project_root,
            story_id=args.story_id,
            status=status,
            weighted=weighted,
            client_pct=args.client_pct,
            decision=decision,
            feedback=args.feedback or "",
            next_action=args.next_action or "",
            now=now,
        )
    else:
        update_story_markdown(
            project_root=project_root,
            story_id=args.story_id,
            status=status,
            weighted=weighted,
            client_pct=args.client_pct,
            decision=decision,
            feedback=args.feedback or "",
            next_action=args.next_action or "",
            accepted_criteria=args.accepted_criteria,
            total_criteria=args.total_criteria,
            now=now,
        )

    sync_backlog_from_source(project_root)
    backlog = load_json(backlog_path)
    initiative, epic, story = find_story(backlog, args.story_id)

    append_log(
        log_path,
        {
            "timestamp": now,
            "initiative_id": initiative.get("initiative_id", ""),
            "epic_id": epic.get("epic_id", ""),
            "story_id": story.get("story_id", ""),
            "accepted_criteria": args.accepted_criteria,
            "total_criteria": args.total_criteria,
            "criteria_pct": criteria_pct,
            "client_pct": args.client_pct,
            "story_points": story_before.get("story_points", 0),
            "weighted_score": weighted,
            "decision": decision,
            "feedback": args.feedback or "",
            "next_action": args.next_action or "",
        },
    )

    print(
        f"[ok] {args.story_id}: criteria={criteria_pct}% client={args.client_pct}% weighted={weighted}% status={status}"
    )
    return 0


def weighted_avg(items: list[tuple[float, int]]) -> float:
    total_weight = sum(weight for _, weight in items)
    if total_weight == 0:
        return 0.0
    return round(sum(score * weight for score, weight in items) / total_weight, 2)


def report_command(args: argparse.Namespace) -> int:
    project_root = Path(args.project_root).resolve()
    sync_backlog_from_source(project_root)
    backlog = load_json(project_root / args.backlog)
    summary: dict[str, Any] = {"project": backlog.get("project", ""), "initiatives": []}
    all_story_scores: list[tuple[float, int]] = []

    for initiative in backlog.get("initiatives", []):
        initiative_items: list[tuple[float, int]] = []
        epic_summaries: list[dict[str, Any]] = []

        for epic in initiative.get("epics", []):
            story_items: list[tuple[float, int]] = []
            for story in epic.get("stories", []):
                points = int(story.get("story_points", 0))
                score = float(story.get("acceptance_percent", 0))
                story_items.append((score, points))
                initiative_items.append((score, points))
                all_story_scores.append((score, points))

            epic_summaries.append(
                {
                    "epic_id": epic.get("epic_id", ""),
                    "title": epic.get("title", ""),
                    "acceptance_percent": weighted_avg(story_items),
                    "stories": len(epic.get("stories", [])),
                }
            )

        summary["initiatives"].append(
            {
                "initiative_id": initiative.get("initiative_id", ""),
                "title": initiative.get("title", ""),
                "acceptance_percent": weighted_avg(initiative_items),
                "epics": epic_summaries,
            }
        )

    summary["overall_acceptance_percent"] = weighted_avg(all_story_scores)

    print(f"[info] overall_acceptance_percent={summary['overall_acceptance_percent']}%")
    for initiative in summary["initiatives"]:
        print(
            f"[initiative] {initiative['initiative_id']} {initiative['acceptance_percent']}%"
        )
        for epic in initiative["epics"]:
            print(f"  [epic] {epic['epic_id']} {epic['acceptance_percent']}%")

    if args.output:
        output_path = project_root / args.output
        save_json(output_path, summary)
        print(f"[ok] wrote summary: {output_path}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prototype acceptance tracker")
    parser.add_argument("--backlog", default="docs/product/backlog.json")
    parser.add_argument("--log", default="docs/product/acceptance-log.csv")
    parser.add_argument("--project-root", default=".")

    subparsers = parser.add_subparsers(dest="command", required=True)

    update = subparsers.add_parser("update", help="Update one story acceptance")
    update.add_argument("--story-id", required=True)
    update.add_argument("--accepted-criteria", type=int, required=True)
    update.add_argument("--total-criteria", type=int, required=True)
    update.add_argument("--client-pct", type=float, required=True)
    update.add_argument("--decision", required=True)
    update.add_argument("--feedback", default="")
    update.add_argument("--next-action", default="")

    report = subparsers.add_parser("report", help="Aggregate acceptance report")
    report.add_argument("--output", default="")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "update":
        return update_command(args)
    return report_command(args)


if __name__ == "__main__":
    raise SystemExit(main())
