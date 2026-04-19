---
name: proto-story-spec
description: Define and maintain prototype-ready initiatives, epics, and user stories with acceptance criteria in a single source of truth. Use when creating, refining, or prioritizing backlog items for a front-end mock-first prototype.
---

# Prototype Story Spec

Maintain markdown files as source of truth and generate JSON:

- `docs/product/initiatives/*.md`
- `docs/product/epics/*.md`
- `docs/product/stories/*.md`

`docs/product/backlog.json` is generated from markdown.

## Workflow

1. Read product context from `docs/arquitetura.md`, `docs/atores.md`, and feature docs in `docs/`.
2. Create or update only what changed in the current cycle:
   - Initiative (`INI-###`)
   - Epic (`EPC-###`)
   - User Story (`US-###`)
3. Write user stories in this format:
   - Persona: `As a <actor>`
   - Intent: `I want <goal>`
   - Value: `So that <business value>`
4. Define objective acceptance criteria per story.
5. Keep story status aligned with implementation state (`draft`, `ready`, `in_dev`, `review`, `accepted`).
6. Run markdown sync and validation after edits:
   - `python .agent/scripts/sync_backlog_from_md.py`
   - `python .agent/skills/proto-story-spec/scripts/backlog_check.py`

## Data Rules

- Keep IDs stable and unique.
- Keep `initiative_id` and `epic_id` references consistent in nested objects.
- Keep `story_points` as integer.
- Keep `acceptance_percent` between 0 and 100.
- Keep external dependencies mocked in `notes` or `implementation_refs`.

## Backlog Contract

Read `references/backlog-schema.md` for the generated JSON structure and examples.

## Validation

Run:

```bash
python .agent/skills/proto-story-spec/scripts/backlog_check.py
```
