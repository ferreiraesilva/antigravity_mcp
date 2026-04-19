#!/usr/bin/env python3
"""Validate story-to-implementation traceability coverage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[error] file not found: {path}")
        sys.exit(1)
    except json.JSONDecodeError as exc:
        print(f"[error] invalid JSON: {path} ({exc})")
        sys.exit(1)


def collect_story_index(backlog: dict) -> dict[str, dict[str, str]]:
    index: dict[str, dict[str, str]] = {}
    for initiative in backlog.get("initiatives", []):
        iid = initiative.get("initiative_id", "")
        for epic in initiative.get("epics", []):
            eid = epic.get("epic_id", "")
            for story in epic.get("stories", []):
                sid = story.get("story_id")
                if isinstance(sid, str):
                    index[sid] = {
                        "initiative_id": iid,
                        "epic_id": eid,
                        "status": story.get("status", "draft"),
                    }
    return index


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate traceability links")
    parser.add_argument("--backlog", default="docs/product/backlog.json")
    parser.add_argument("--traceability", default="docs/product/traceability.json")
    args = parser.parse_args()

    backlog = load_json(Path(args.backlog))
    traceability = load_json(Path(args.traceability))

    story_index = collect_story_index(backlog)
    links = traceability.get("links", [])
    if not isinstance(links, list):
        print("[error] traceability.links must be a list")
        return 1

    active_status = {"in_dev", "review", "accepted"}
    required_stories = {
        sid for sid, meta in story_index.items() if meta.get("status") in active_status
    }

    linked_story_ids: set[str] = set()
    errors: list[str] = []
    warnings: list[str] = []

    for idx, link in enumerate(links):
        sid = link.get("story_id")
        if not isinstance(sid, str):
            errors.append(f"link[{idx}] missing story_id")
            continue

        if sid not in story_index:
            errors.append(f"link[{idx}] references unknown story_id: {sid}")
            continue

        linked_story_ids.add(sid)
        files = link.get("files", [])
        routes = link.get("routes", [])

        if not isinstance(files, list) or len(files) == 0:
            warnings.append(f"story {sid} has link without files")
        if not isinstance(routes, list) or len(routes) == 0:
            warnings.append(f"story {sid} has link without routes")

        for file_path in files if isinstance(files, list) else []:
            if isinstance(file_path, str) and not Path(file_path).exists():
                warnings.append(f"story {sid} references missing file: {file_path}")

    missing = sorted(required_stories - linked_story_ids)
    for sid in missing:
        errors.append(f"story {sid} requires traceability link (status active)")

    total_required = len(required_stories)
    covered = total_required - len(missing)
    coverage = round((covered / total_required) * 100, 2) if total_required > 0 else 100.0

    print(
        f"[info] required_stories={total_required} linked={covered} coverage={coverage}%"
    )
    for warning in warnings:
        print(f"[warn] {warning}")
    for error in errors:
        print(f"[error] {error}")

    if errors:
        print(f"[fail] traceability validation failed with {len(errors)} error(s)")
        return 1

    print("[ok] traceability validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

