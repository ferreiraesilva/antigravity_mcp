---
description: Run the prototype factory pipeline end-to-end (backlog validation, traceability validation, acceptance report, and handoff export).
---

# /proto-pipeline - Prototype Delivery Pipeline

$ARGUMENTS

---

## Purpose

Execute the full prototype governance flow in one command, from story consistency to handoff package generation.

## Command

Run:

```bash
python .agent/scripts/proto_pipeline.py
```

Strict readiness gate:

```bash
python .agent/scripts/proto_pipeline.py --strict-ready
```

## Pipeline Steps

1. Sync source into `docs/product/backlog.json` and `docs/product/workboard.md`:
   - Prefer Excel (`docs/product backlog.xlsx`)
   - Fallback to Markdown folders when Excel is absent
2. Validate `docs/product/backlog.json` structure and IDs.
3. Validate traceability coverage against active stories.
4. Generate acceptance summary JSON.
5. Export handoff package:
   - `docs/product/handoff/stories-package.json`
   - `docs/product/handoff/stories-flat.csv`
   - `docs/product/handoff/handoff-summary.md`

## Outputs

- Acceptance summary JSON:
  - `docs/product/handoff/acceptance-summary.json`
- Handoff package:
  - `docs/product/handoff/*`

## Usage Examples

```bash
/proto-pipeline
/proto-pipeline --strict-ready
```
