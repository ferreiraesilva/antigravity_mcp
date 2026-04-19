#!/usr/bin/env python3
"""Sync docs/product markdown backlog into docs/product/backlog.json."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
AC_LINE_RE = re.compile(r"^- \[(?P<mark>[ xX!~\-])\]\s*(?P<body>.+)$")
AC_ID_RE = re.compile(r"^(AC-\d{3})\s*:\s*(.+)$")


@dataclass
class Initiative:
    initiative_id: str
    title: str
    objective: str
    status: str
    owner: str


@dataclass
class Epic:
    epic_id: str
    initiative_id: str
    title: str
    objective: str
    status: str


@dataclass
class Story:
    story_id: str
    initiative_id: str
    epic_id: str
    title: str
    priority: str
    story_points: int
    status: str
    acceptance_percent: float
    last_client_score: float
    last_decision: str
    last_feedback: str
    next_action: str
    persona: str
    i_want: str
    so_that: str
    acceptance_criteria: list[dict[str, str]]
    implementation_refs: list[str]
    notes: str


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str, path: Path) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.search(text)
    if not match:
        raise ValueError(f"{path}: missing YAML-like frontmatter")

    fm_text = match.group(1)
    rest = text[match.end() :]
    frontmatter: dict[str, str] = {}
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"{path}: invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        frontmatter[key.strip()] = value.strip()
    return frontmatter, rest


def parse_sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    matches = list(SECTION_RE.finditer(text))
    if not matches:
        return sections

    for i, match in enumerate(matches):
        name = match.group(1).strip().lower()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end].strip()
    return sections


def parse_bullet_list(section_text: str) -> list[str]:
    items: list[str] = []
    for line in section_text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            items.append(line[2:].strip())
    return items


def to_int(value: str, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def to_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_user_story_lines(section_text: str) -> tuple[str, str, str]:
    persona = ""
    i_want = ""
    so_that = ""
    for raw in section_text.splitlines():
        line = raw.strip()
        lower = line.lower()
        if lower.startswith("persona:"):
            persona = line.split(":", 1)[1].strip()
        elif lower.startswith("i want:"):
            i_want = line.split(":", 1)[1].strip()
        elif lower.startswith("so that:"):
            so_that = line.split(":", 1)[1].strip()

    return persona, i_want, so_that


def parse_acceptance_criteria(section_text: str) -> list[dict[str, str]]:
    criteria: list[dict[str, str]] = []
    generated_index = 1
    for raw in section_text.splitlines():
        line = raw.strip()
        match = AC_LINE_RE.match(line)
        if not match:
            continue
        mark = match.group("mark")
        body = match.group("body").strip()

        id_match = AC_ID_RE.match(body)
        if id_match:
            ac_id = id_match.group(1)
            ac_text = id_match.group(2).strip()
        else:
            ac_id = f"AC-{generated_index:03d}"
            ac_text = body
        generated_index += 1

        status = "pending"
        if mark.lower() == "x":
            status = "accepted"
        elif mark in {"!", "~"}:
            status = "rejected"

        criteria.append({"id": ac_id, "text": ac_text, "status": status})

    return criteria


def parse_initiative(path: Path) -> Initiative:
    fm, _ = parse_frontmatter(read_text(path), path)
    return Initiative(
        initiative_id=fm.get("initiative_id", ""),
        title=fm.get("title", ""),
        objective=fm.get("objective", ""),
        status=fm.get("status", "draft"),
        owner=fm.get("owner", "client"),
    )


def parse_epic(path: Path) -> Epic:
    fm, _ = parse_frontmatter(read_text(path), path)
    return Epic(
        epic_id=fm.get("epic_id", ""),
        initiative_id=fm.get("initiative_id", ""),
        title=fm.get("title", ""),
        objective=fm.get("objective", ""),
        status=fm.get("status", "draft"),
    )


def parse_story(path: Path) -> Story:
    fm, body = parse_frontmatter(read_text(path), path)
    sections = parse_sections(body)

    user_story_text = sections.get("user story", "")
    persona, i_want, so_that = parse_user_story_lines(user_story_text)
    acceptance_criteria = parse_acceptance_criteria(sections.get("acceptance criteria", ""))
    notes = sections.get("notes", "").strip()
    implementation_refs = parse_bullet_list(sections.get("implementation refs", ""))

    return Story(
        story_id=fm.get("story_id", ""),
        initiative_id=fm.get("initiative_id", ""),
        epic_id=fm.get("epic_id", ""),
        title=fm.get("title", ""),
        priority=fm.get("priority", "must"),
        story_points=to_int(fm.get("story_points", "0")),
        status=fm.get("status", "draft"),
        acceptance_percent=to_float(fm.get("acceptance_percent", "0")),
        last_client_score=to_float(fm.get("last_client_score", "0")),
        last_decision=fm.get("last_decision", ""),
        last_feedback=fm.get("last_feedback", ""),
        next_action=fm.get("next_action", ""),
        persona=persona,
        i_want=i_want,
        so_that=so_that,
        acceptance_criteria=acceptance_criteria,
        implementation_refs=implementation_refs,
        notes=notes,
    )


def build_backlog(root: Path) -> dict[str, Any]:
    initiatives_dir = root / "docs" / "product" / "initiatives"
    epics_dir = root / "docs" / "product" / "epics"
    stories_dir = root / "docs" / "product" / "stories"

    if not initiatives_dir.exists() or not epics_dir.exists() or not stories_dir.exists():
        raise ValueError(
            "Missing markdown folders. Expected docs/product/{initiatives,epics,stories}"
        )

    initiatives = [
        parse_initiative(path)
        for path in sorted(initiatives_dir.glob("*.md"), key=lambda p: p.name)
    ]
    epics = [parse_epic(path) for path in sorted(epics_dir.glob("*.md"), key=lambda p: p.name)]
    stories = [
        parse_story(path) for path in sorted(stories_dir.glob("*.md"), key=lambda p: p.name)
    ]

    initiative_map = {item.initiative_id: item for item in initiatives}
    epic_map = {item.epic_id: item for item in epics}

    errors: list[str] = []
    for item in initiatives:
        if not item.initiative_id or not item.title:
            errors.append(f"invalid initiative in {item.initiative_id or 'unknown'}")
    for item in epics:
        if item.initiative_id not in initiative_map:
            errors.append(
                f"epic {item.epic_id} references unknown initiative {item.initiative_id}"
            )
    for item in stories:
        if item.initiative_id not in initiative_map:
            errors.append(
                f"story {item.story_id} references unknown initiative {item.initiative_id}"
            )
        if item.epic_id not in epic_map:
            errors.append(f"story {item.story_id} references unknown epic {item.epic_id}")

    if errors:
        raise ValueError("\n".join(errors))

    backlog_initiatives: list[dict[str, Any]] = []
    for initiative in initiatives:
        initiative_epics = [
            epic for epic in epics if epic.initiative_id == initiative.initiative_id
        ]

        backlog_epics: list[dict[str, Any]] = []
        for epic in initiative_epics:
            epic_stories = [story for story in stories if story.epic_id == epic.epic_id]
            backlog_stories: list[dict[str, Any]] = []

            for story in epic_stories:
                backlog_stories.append(
                    {
                        "story_id": story.story_id,
                        "initiative_id": story.initiative_id,
                        "epic_id": story.epic_id,
                        "title": story.title,
                        "persona": story.persona,
                        "i_want": story.i_want,
                        "so_that": story.so_that,
                        "priority": story.priority,
                        "story_points": story.story_points,
                        "status": story.status,
                        "acceptance_percent": story.acceptance_percent,
                        "last_client_score": story.last_client_score,
                        "last_decision": story.last_decision,
                        "last_feedback": story.last_feedback,
                        "next_action": story.next_action,
                        "acceptance_criteria": story.acceptance_criteria,
                        "implementation_refs": story.implementation_refs,
                        "notes": story.notes,
                    }
                )

            backlog_epics.append(
                {
                    "epic_id": epic.epic_id,
                    "initiative_id": epic.initiative_id,
                    "title": epic.title,
                    "objective": epic.objective,
                    "status": epic.status,
                    "stories": backlog_stories,
                }
            )

        backlog_initiatives.append(
            {
                "initiative_id": initiative.initiative_id,
                "title": initiative.title,
                "objective": initiative.objective,
                "status": initiative.status,
                "owner": initiative.owner,
                "epics": backlog_epics,
            }
        )

    return {
        "project": "VendaCity",
        "updated_at": date.today().isoformat(),
        "initiatives": backlog_initiatives,
    }


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def generate_workboard(backlog: dict[str, Any]) -> str:
    lines = [
        "# Workboard",
        "",
        "| Story | Epic | Initiative | Status | Priority | Acceptance | Next action | Title |",
        "|---|---|---|---|---|---|---|---|",
    ]

    rows: list[dict[str, str]] = []
    for initiative in backlog.get("initiatives", []):
        iid = initiative.get("initiative_id", "")
        for epic in initiative.get("epics", []):
            eid = epic.get("epic_id", "")
            for story in epic.get("stories", []):
                rows.append(
                    {
                        "story_id": str(story.get("story_id", "")),
                        "epic_id": str(eid),
                        "initiative_id": str(iid),
                        "status": str(story.get("status", "")),
                        "priority": str(story.get("priority", "")),
                        "acceptance": f"{story.get('acceptance_percent', 0)}%",
                        "next_action": str(story.get("next_action", "")) or "-",
                        "title": str(story.get("title", "")),
                    }
                )

    for row in sorted(rows, key=lambda x: x["story_id"]):
        lines.append(
            f"| {row['story_id']} | {row['epic_id']} | {row['initiative_id']} | "
            f"{row['status']} | {row['priority']} | {row['acceptance']} | "
            f"{row['next_action']} | {row['title']} |"
        )

    lines.extend(
        [
            "",
            "## How To Work",
            "",
            "1. Choose the story row to work on.",
            "2. Edit `docs/product/stories/US-###.md` interactively.",
            "3. Run `python .agent/scripts/sync_backlog_from_md.py` to refresh JSON and board.",
        ]
    )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sync markdown backlog to JSON")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--backlog-out", default="docs/product/backlog.json")
    parser.add_argument("--workboard-out", default="docs/product/workboard.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.project_root).resolve()
    try:
        backlog = build_backlog(root)
    except ValueError as exc:
        print(f"[fail] {exc}")
        return 1

    backlog_out = root / args.backlog_out
    workboard_out = root / args.workboard_out
    write_json(backlog_out, backlog)
    workboard_out.write_text(generate_workboard(backlog), encoding="utf-8")

    story_count = sum(
        len(epic.get("stories", []))
        for initiative in backlog.get("initiatives", [])
        for epic in initiative.get("epics", [])
    )
    print(
        f"[ok] synced markdown -> {args.backlog_out} and {args.workboard_out} "
        f"(stories={story_count})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

