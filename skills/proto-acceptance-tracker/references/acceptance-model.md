# Acceptance Model

## Inputs per cycle

- `story_id`
- `accepted_criteria`
- `total_criteria`
- `client_pct` in `{0, 25, 50, 75, 100}`
- `decision` in `{accept, revise, reject}`
- optional `feedback`

## Computation

- `criteria_pct = accepted_criteria / total_criteria * 100`
- `weighted_score = 0.7 * criteria_pct + 0.3 * client_pct`

## Rollup

Use weighted average by `story_points`:

- Epic percentage = sum(story_acceptance * story_points) / sum(story_points)
- Initiative percentage = same principle across all nested stories

## Output files

- `docs/product backlog.xlsx`: update story score/status and dev notes (primary)
- `docs/product/stories/US-###.md`: fallback source when Excel is not used
- `docs/product/backlog.json`: regenerated from source after each update
- `docs/product/acceptance-log.csv`: append one line per cycle
- Optional summary JSON using `report --output`
