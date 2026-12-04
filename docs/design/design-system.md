# Design system

Shared rules for the Flutter student app and the React PWA. Where current
implementation differs from this target, the difference is listed in
`docs/integration/remaining-gaps.md`; this document does not describe the PWA
themes as built when they are not.

## Composition

1. Application navigation (PWA side navigation; Flutter five tabs).
2. Page heading and one short contextual sentence.
3. Primary action or compact toolbar.
4. Search and filters only where the list needs them.
5. Main content: vertical lists, structured tables, detail sections.
6. Secondary context, then pagination where needed.

Not every screen uses every band. Detail and form screens get a heading, their
fields and the save/cancel actions — not a dashboard template.

## Prohibited

- Grids of boxed metric cards, tiled navigation and repeated card rows.
- Boxing every form section, list item and statistic.
- Decorative containers with no function.
- Colour as the only status signal.
- Raw field names, enum values, model names or identifiers as visible text.

## Typography

Flutter keeps the Royal Blue Theme 5 identity with Bell MT headings and Times
New Roman body text. The PWA uses one consistent scale for page titles, section
headings, body, secondary text, labels, table headers and metadata. Ordinary data
screens do not use display-size text.

## Colour and themes

- Flutter: Royal Blue Theme 5. Unchanged by the PWA themes.
- PWA target: **Black & Gold** default, **Teal & White** alternative, selectable
  by every role and persisted. Current build: teal/white only; Black & Gold and
  the persisted switch are still to be implemented.

Status colours: green success, amber pending, red attention/failure, blue or
neutral informational, muted grey inactive. Always pair with a label.

## Lists, tables and forms

- Lists for people, groups, events, notifications, reports and records.
- Tables for comparison and administrative review, with readable headers,
  sensible widths, overflow handling, empty states and accessible actions.
- Forms: visible labels, help text, correct input types, inline validation,
  human-readable errors, required markers, clear save/cancel, confirmation for
  destructive actions.
- Never expose database column names or API keys as labels or placeholders.

## Status and feedback

Every data screen implements loading, empty, error and success states. Errors
are translated into user-facing language; diagnostics stay in logs. Empty states
say what the student can do next rather than showing a blank panel.

## Charts

Only where they communicate something specific: a titled chart, readable labels,
units, a legend when needed, an empty state and a text summary for accessibility.

## Components

Existing Flutter components: `SmartPage`, `SectionLabel`, `ListRow`,
`SmartList`, `FilterRow`, `EmptyState`, `ErrorView`, `LoadingView`,
`AsyncListBuilder`, `LabelledField`, `PrimaryButton`, `KeyValueLine`,
`LeadStory`.

PWA components live under `src/components/{layout,app,admin,auth,landing}`. New
components must follow these rules; do not introduce a card component and then
use it as the default layout.
