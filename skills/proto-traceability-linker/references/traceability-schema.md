# Traceability Schema (docs/product/traceability.json)

## Root Object

```json
{
  "updated_at": "YYYY-MM-DD",
  "links": []
}
```

## Link Entry

```json
{
  "story_id": "US-001",
  "initiative_id": "INI-001",
  "epic_id": "EPC-001",
  "screen_id": "SCR-LOGIN-01",
  "screen_name": "Login Page",
  "components": ["Input", "Button", "Alert"],
  "routes": ["/login"],
  "files": ["src/pages/LoginPage.tsx", "src/components/ui/Input.tsx"],
  "mocks": ["src/mocks/auth.ts"],
  "status": "in_dev",
  "notes": "Mock auth session only"
}
```

## Coverage Rule

Every story with status in `in_dev`, `review`, or `accepted` must exist in at least one link entry.

