#!/usr/bin/env python3
"""Validate docs/product/backlog.json structure and ID consistency."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

INI_RE = re.compile(r"^INI-\d{3}$")
EPC_RE = re.compile(r"^EPC-\d{3}$")
US_RE = re.compile(r"^US-\d{3}$")


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[error] file not found: {path}")
        sys.exit(1)
    except json.JSONDecodeError as exc:
        print(f"[error] invalid JSON: {path} ({exc})")
        sys.exit(1)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate backlog.json")
    parser.add_argument(
        "--backlog",
        default="docs/product/backlog.json",
        help="Path to backlog JSON file",
    )
    args = parser.parse_args()

    path = Path(args.backlog)
    data = load_json(path)
    errors: list[str] = []
    warnings: list[str] = []

    initiatives = data.get("initiatives")
    if not isinstance(initiatives, list):
        errors.append("root.initiatives must be a list")
        initiatives = []

    initiative_ids: set[str] = set()
    epic_ids: set[str] = set()
    story_ids: set[str] = set()

    for i, initiative in enumerate(initiatives):
        iid = initiative.get("initiative_id")
        if not isinstance(iid, str) or not INI_RE.match(iid):
            errors.append(f"initiative[{i}] has invalid initiative_id: {iid}")
            continue
        if iid in initiative_ids:
            errors.append(f"duplicate initiative_id: {iid}")
        initiative_ids.add(iid)

        epics = initiative.get("epics", [])
        if not isinstance(epics, list):
            errors.append(f"initiative {iid} has non-list epics")
            continue

        for j, epic in enumerate(epics):
            eid = epic.get("epic_id")
            epic_iid = epic.get("initiative_id")
            if not isinstance(eid, str) or not EPC_RE.match(eid):
                errors.append(f"epic[{iid}][{j}] has invalid epic_id: {eid}")
                continue
            if eid in epic_ids:
                errors.append(f"duplicate epic_id: {eid}")
            epic_ids.add(eid)

            if epic_iid != iid:
                errors.append(
                    f"epic {eid} initiative_id mismatch: expected {iid}, found {epic_iid}"
                )

            stories = epic.get("stories", [])
            if not isinstance(stories, list):
                errors.append(f"epic {eid} has non-list stories")
                continue

            for k, story in enumerate(stories):
                sid = story.get("story_id")
                if not isinstance(sid, str) or not US_RE.match(sid):
                    errors.append(f"story[{eid}][{k}] has invalid story_id: {sid}")
                    continue
                if sid in story_ids:
                    errors.append(f"duplicate story_id: {sid}")
                story_ids.add(sid)

                if story.get("initiative_id") != iid:
                    errors.append(
                        f"story {sid} initiative_id mismatch: expected {iid}, found {story.get('initiative_id')}"
                    )
                if story.get("epic_id") != eid:
                    errors.append(
                        f"story {sid} epic_id mismatch: expected {eid}, found {story.get('epic_id')}"
                    )

                points = story.get("story_points")
                if not isinstance(points, int) or points < 0:
                    errors.append(f"story {sid} invalid story_points: {points}")

                pct = story.get("acceptance_percent", 0)
                if not isinstance(pct, (int, float)) or pct < 0 or pct > 100:
                    errors.append(f"story {sid} invalid acceptance_percent: {pct}")

                criteria = story.get("acceptance_criteria", [])
                if not isinstance(criteria, list):
                    errors.append(f"story {sid} acceptance_criteria must be a list")
                elif story.get("status") != "draft" and len(criteria) == 0:
                    warnings.append(
                        f"story {sid} is not draft but has no acceptance criteria"
                    )

    print(
        f"[info] initiatives={len(initiative_ids)} epics={len(epic_ids)} stories={len(story_ids)}"
    )
    for warning in warnings:
        print(f"[warn] {warning}")
    for error in errors:
        print(f"[error] {error}")

    if errors:
        print(f"[fail] backlog validation failed with {len(errors)} error(s)")
        return 1

    print("[ok] backlog validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

