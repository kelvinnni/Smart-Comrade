# Frontend language guidelines

Visible text must describe the user's situation, not the database.

## Rules

- Never render field names, ORM model names, enum values, raw identifiers or
  JSON keys as headings, badges, labels or menu items.
- A record is identified by its name, title, date or number — not by its id.
- Status values are translated and always shown with text, not colour alone.
- API errors are translated. No stack traces, SQL messages, Pydantic details or
  internal exception names reach an ordinary user.
- Backend identifiers stay intact in requests and responses; only presentation
  changes.
- Translation is centralised per application, not scattered string replaces.

## Examples used in this pass

| Backend value | Presentation |
| --- | --- |
| `in_progress` | In progress |
| `verdict_open` | Verdict open |
| `target_role_code` | Representative role (or "a representative") |
| `filed_at` | Filed date |
| `is_external` | (not shown; controls the PWA handoff) |
| `content_type` | (not shown; report form asks for a jurisdiction) |

## Representation screens

- Group member rows show "Group member", the join date and membership status.
  The API returns user ids without names, so no name is invented.
- Impeachment rows say "Case against a representative" with the level and
  status, rather than exposing `target_user_id` or `target_role_code`.
- County voting is labelled with its consequence ("Vote to remove" / "Vote to
  keep"), not with the enum values `remove`/`keep`.

## Known violations to fix

- Some pre-existing PWA admin pages render raw status/enum strings in tables.
  They are not claimed as verified.
- `docs/integration/screen-inventory.md` contains route constants and widget
  class names because it is developer documentation, not user-facing UI.
