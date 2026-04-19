# Handoff Format

## Primary artifact

`docs/product/handoff/stories-package.json`

```json
{
  "project": "VendaCity",
  "exported_at": "ISO-8601",
  "summary": {
    "initiatives": 1,
    "epics": 2,
    "stories": 10,
    "weighted_acceptance_percent": 84.5
  },
  "initiatives": [
    {
      "initiative_id": "INI-001",
      "title": "Initiative",
      "objective": "Objective",
      "epics": [
        {
          "epic_id": "EPC-001",
          "title": "Epic",
          "objective": "Epic objective",
          "stories": [
            {
              "story_id": "US-001",
              "title": "Story",
              "persona": "As a ...",
              "i_want": "I want ...",
              "so_that": "So that ...",
              "priority": "must",
              "story_points": 3,
              "status": "accepted",
              "acceptance_percent": 95,
              "acceptance_criteria": []
            }
          ]
        }
      ]
    }
  ]
}
```

## Secondary artifacts

- `stories-flat.csv`: one row per story for quick import.
- `handoff-summary.md`: human-readable readiness summary.

