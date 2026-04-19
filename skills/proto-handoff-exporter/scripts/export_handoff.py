#!/usr/bin/env python3
"""Export prototype backlog into final handoff package."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[error] file not found: {path}")
        sys.exit(1)
    except json.JSONDecodeError as exc:
        print(f"[error] invalid JSON in {path}: {exc}")
        sys.exit(1)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def weighted_avg(items: list[tuple[float, int]]) -> float:
    total_weight = sum(weight for _, weight in items)
    if total_weight == 0:
        return 0.0
    return round(sum(score * weight for score, weight in items) / total_weight, 2)


def extract_traceability_coverage(traceability_path: Path, required_story_ids: set[str]) -> float:
    if not traceability_path.exists():
        return -1.0
    data = load_json(traceability_path)
    links = data.get("links", [])
    if not isinstance(links, list):
        return -1.0

    linked = {
        link.get("story_id")
        for link in links
        if isinstance(link, dict) and isinstance(link.get("story_id"), str)
    }
    if not required_story_ids:
        return 100.0
    coverage = (len(required_story_ids.intersection(linked)) / len(required_story_ids)) * 100
    return round(coverage, 2)


def build_package(backlog: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    flat_rows: list[dict[str, Any]] = []
    initiatives_out: list[dict[str, Any]] = []

    story_scores: list[tuple[float, int]] = []
    accepted = 0
    review = 0
    in_dev = 0
    draft = 0
    epics_count = 0
    stories_count = 0

    for initiative in backlog.get("initiatives", []):
        initiative_out = {
            "initiative_id": initiative.get("initiative_id", ""),
            "title": initiative.get("title", ""),
            "objective": initiative.get("objective", ""),
            "epics": [],
        }

        for epic in initiative.get("epics", []):
            epics_count += 1
            epic_out = {
                "epic_id": epic.get("epic_id", ""),
                "title": epic.get("title", ""),
                "objective": epic.get("objective", ""),
                "stories": [],
            }

            for story in epic.get("stories", []):
                stories_count += 1
                sid = story.get("story_id", "")
                title = story.get("title", "")
                persona = story.get("persona", "")
                i_want = story.get("i_want", "")
                so_that = story.get("so_that", "")
                criteria = story.get("acceptance_criteria", [])
                status = story.get("status", "draft")
                points = int(story.get("story_points", 0))
                acceptance_percent = float(story.get("acceptance_percent", 0))

                if not sid:
                    errors.append("story missing story_id")
                if not title:
                    errors.append(f"story {sid} missing title")
                if not persona or not i_want or not so_that:
                    errors.append(f"story {sid} missing persona/i_want/so_that")
                if not isinstance(criteria, list) or len(criteria) == 0:
                    errors.append(f"story {sid} missing acceptance_criteria")

                if status == "accepted":
                    accepted += 1
                elif status == "review":
                    review += 1
                elif status == "in_dev":
                    in_dev += 1
                else:
                    draft += 1

                story_scores.append((acceptance_percent, max(points, 1)))

                story_out = {
                    "story_id": sid,
                    "title": title,
                    "persona": persona,
                    "i_want": i_want,
                    "so_that": so_that,
                    "priority": story.get("priority", ""),
                    "story_points": points,
                    "status": status,
                    "acceptance_percent": acceptance_percent,
                    "acceptance_criteria": criteria,
                }
                epic_out["stories"].append(story_out)

                flat_rows.append(
                    {
                        "initiative_id": initiative.get("initiative_id", ""),
                        "initiative_title": initiative.get("title", ""),
                        "epic_id": epic.get("epic_id", ""),
                        "epic_title": epic.get("title", ""),
                        "story_id": sid,
                        "story_title": title,
                        "priority": story.get("priority", ""),
                        "story_points": points,
                        "status": status,
                        "acceptance_percent": acceptance_percent,
                    }
                )

            initiative_out["epics"].append(epic_out)

        initiatives_out.append(initiative_out)

    package = {
        "project": backlog.get("project", ""),
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "initiatives": len(initiatives_out),
            "epics": epics_count,
            "stories": stories_count,
            "accepted_stories": accepted,
            "review_stories": review,
            "in_dev_stories": in_dev,
            "draft_stories": draft,
            "weighted_acceptance_percent": weighted_avg(story_scores),
        },
        "initiatives": initiatives_out,
    }
    return package, flat_rows, errors


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "initiative_id",
        "initiative_title",
        "epic_id",
        "epic_title",
        "story_id",
        "story_title",
        "priority",
        "story_points",
        "status",
        "acceptance_percent",
    ]
    with path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_summary_md(path: Path, package: dict[str, Any], traceability_coverage: float) -> None:
    s = package["summary"]
    lines = [
        "# Prototype Handoff Summary",
        "",
        f"- Project: {package.get('project', '')}",
        f"- Exported at (UTC): {package.get('exported_at', '')}",
        f"- Initiatives: {s['initiatives']}",
        f"- Epics: {s['epics']}",
        f"- Stories: {s['stories']}",
        f"- Accepted stories: {s['accepted_stories']}",
        f"- Review stories: {s['review_stories']}",
        f"- In dev stories: {s['in_dev_stories']}",
        f"- Draft stories: {s['draft_stories']}",
        f"- Weighted acceptance: {s['weighted_acceptance_percent']}%",
    ]

    if traceability_coverage >= 0:
        lines.append(f"- Traceability coverage: {traceability_coverage}%")
    else:
        lines.append("- Traceability coverage: not available")

    lines.extend(
        [
            "",
            "## Delivery Files",
            "",
            "- stories-package.json",
            "- stories-flat.csv",
            "- handoff-summary.md",
            "",
            "## Note",
            "",
            "This package contains initiatives, epics, and user stories only, extracted from prototype artifacts.",
        ]
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export handoff package from backlog")
    parser.add_argument("--backlog", default="docs/product/backlog.json")
    parser.add_argument("--traceability", default="docs/product/traceability.json")
    parser.add_argument("--output-dir", default="docs/product/handoff")
    parser.add_argument("--strict-ready", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    backlog = load_json(Path(args.backlog))

    package, rows, errors = build_package(backlog)
    if errors:
        for err in errors:
            print(f"[error] {err}")
        print(f"[fail] cannot export handoff; {len(errors)} issue(s) found")
        return 1

    output_dir = Path(args.output_dir)
    json_out = output_dir / "stories-package.json"
    csv_out = output_dir / "stories-flat.csv"
    md_out = output_dir / "handoff-summary.md"

    required_story_ids = {row["story_id"] for row in rows if row["status"] in {"in_dev", "review", "accepted"}}
    traceability_coverage = extract_traceability_coverage(Path(args.traceability), required_story_ids)

    if args.strict_ready:
        not_accepted = [row for row in rows if row["status"] != "accepted"]
        if not_accepted:
            print(
                f"[fail] strict-ready enabled and {len(not_accepted)} story(ies) are not accepted"
            )
            return 1

    write_json(json_out, package)
    write_csv(csv_out, rows)
    write_summary_md(md_out, package, traceability_coverage)

    print(f"[ok] wrote {json_out}")
    print(f"[ok] wrote {csv_out}")
    print(f"[ok] wrote {md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

