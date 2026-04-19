---
name: proto-acceptance-tracker
description: Track client acceptance percentage for prototype stories, log each feedback cycle, and roll up acceptance by epic and initiative. Use after each client review round.
---

# Prototype Acceptance Tracker

Track acceptance continuously using source-of-truth artifacts and keep JSON/log updated:

- Primary source: `docs/product backlog.xlsx`
- Fallback source: `docs/product/stories/US-###.md`
- Generated: `docs/product/backlog.json`
- Log: `docs/product/acceptance-log.csv`

## Formula

- `criteria_pct = accepted_criteria / total_criteria * 100`
- `story_acceptance_pct = 0.7 * criteria_pct + 0.3 * client_pct`

Where:
- `client_pct` is the explicit client rating in `{0, 25, 50, 75, 100}`.

## Workflow

1. Run one update per client feedback cycle.
2. Update source story fields (Excel row or markdown story file).
3. Sync source to JSON automatically.
4. Record decision and feedback in CSV log.
5. Generate aggregated report by epic and initiative.

## Commands

Update one story:

```bash
python .agent/skills/proto-acceptance-tracker/scripts/acceptance_tracker.py update \
  --story-id US-001 \
  --accepted-criteria 3 \
  --total-criteria 4 \
  --client-pct 75 \
  --decision revise \
  --feedback "Improve contrast and spacing on mobile"
```

Generate report:

```bash
python .agent/skills/proto-acceptance-tracker/scripts/acceptance_tracker.py report
```

## Decision Convention

- `accept`: story approved for prototype scope.
- `revise`: story needs another iteration.
- `reject`: story paused or redefined.

## Status Update Rule

- `accept` and score `>= 90` -> `accepted`
- score `>= 70` -> `review`
- score `< 70` -> `in_dev`
