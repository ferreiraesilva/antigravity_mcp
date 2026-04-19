---
name: proto-handoff-exporter
description: Generate the final handoff package for implementation factory with only initiatives, epics, and user stories from the validated prototype backlog. Use when preparing delivery from prototype factory to development factory.
---

# Prototype Handoff Exporter

Export a clean delivery package from prototype artifacts to implementation artifacts.

## Goal

Produce a deterministic handoff with:

1. Initiatives, epics, and user stories only.
2. Acceptance and readiness summary.
3. Optional strict validation gate before export.

## Inputs

- `docs/product/backlog.json` (required)
- `docs/product/traceability.json` (optional, for coverage summary)

## Output

Generated in `docs/product/handoff/`:

- `stories-package.json` (official handoff artifact)
- `stories-flat.csv` (easy import into PM tools)
- `handoff-summary.md` (readiness report)

## Command

```bash
python .agent/skills/proto-handoff-exporter/scripts/export_handoff.py
```

Strict gate (fails if any story is not accepted):

```bash
python .agent/skills/proto-handoff-exporter/scripts/export_handoff.py --strict-ready
```

## Workflow

1. Validate backlog IDs and minimum story fields.
2. Build hierarchical package: initiative -> epic -> story.
3. Export flat CSV with one row per story.
4. Compute readiness summary:
   - count of accepted/review/in_dev/draft stories
   - weighted acceptance percentage
   - traceability coverage when traceability file exists
5. If `--strict-ready`, stop with non-zero exit code when any story is not `accepted`.

