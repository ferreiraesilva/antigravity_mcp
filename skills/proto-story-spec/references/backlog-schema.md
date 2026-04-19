# Backlog Schema (docs/product/backlog.json)

## Root Object

```json
{
  "project": "VendaCity",
  "updated_at": "YYYY-MM-DD",
  "initiatives": []
}
```

## Initiative

```json
{
  "initiative_id": "INI-001",
  "title": "Initiative title",
  "objective": "Business objective",
  "status": "draft",
  "owner": "client",
  "epics": []
}
```

## Epic

```json
{
  "epic_id": "EPC-001",
  "initiative_id": "INI-001",
  "title": "Epic title",
  "objective": "Epic objective",
  "status": "draft",
  "stories": []
}
```

## User Story

```json
{
  "story_id": "US-001",
  "initiative_id": "INI-001",
  "epic_id": "EPC-001",
  "title": "Story title",
  "persona": "As a ...",
  "i_want": "I want ...",
  "so_that": "So that ...",
  "priority": "must",
  "story_points": 3,
  "status": "draft",
  "acceptance_percent": 0,
  "last_client_score": 0,
  "acceptance_criteria": [
    {
      "id": "AC-001",
      "text": "Given ... When ... Then ...",
      "status": "pending"
    }
  ],
  "implementation_refs": [],
  "notes": "Mock-first only"
}
```

## Enum Recommendations

- Initiative/Epic status: `draft`, `in_progress`, `accepted`
- Story status: `draft`, `ready`, `in_dev`, `review`, `accepted`
- Priority: `must`, `should`, `could`, `wont`
- Criteria status: `pending`, `accepted`, `rejected`

