---
name: proto-traceability-linker
description: Link each implemented user story to screens, components, routes, mocks, and files for prototype traceability. Use when implementing or reviewing front-end mock-first stories.
---

# Prototype Traceability Linker

Maintain `docs/product/traceability.json` so every implemented story can be traced from backlog to code.

## Workflow

1. Read `docs/product/backlog.json`.
2. For each story in `in_dev`, `review`, or `accepted`, ensure at least one link entry exists.
3. Update `docs/product/traceability.json` with:
   - `story_id`
   - `screen_id` and `screen_name`
   - `components`
   - `routes`
   - `files`
   - `mocks`
4. Keep links incremental; do not delete historical entries unless story scope changed.
5. Run `scripts/traceability_check.py`.

## Link Rules

- One story can have multiple screens/files.
- One file can support multiple stories.
- Keep `status` aligned with story progress.
- Keep only front-end and mock references (no real backend dependencies).

## Validation

Run:

```bash
python .agent/skills/proto-traceability-linker/scripts/traceability_check.py
```

