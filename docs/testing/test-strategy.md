# Test strategy

## Layers

1. **Static analysis** — `flutter analyze` and the PWA build must have no error
   or warning findings. Info lints are tracked but not treated as failures.
2. **Unit tests** — pure presentation and service logic (labels, pagination,
   cache scoping).
3. **Widget/component tests** — a screen renders its loading, empty and error
   states without a live backend.
4. **Contract conformance** — every API call in both frontends is checked
   against the live FastAPI route table (`scripts/conformance_test.py`).
5. **Runtime smoke** — authenticated student calls across all 22 catalogue
   modules.
6. **End-to-end** — real workflows in a browser and on a device. Required before
   any screen is called verified.

## Rules

- Do not weaken assertions or replace a real integration with a mock to obtain a
  green report.
- A screen is not complete because it compiles, and not verified because a
  contract check passed.
- Every failure is either fixed or recorded as a blocker with its exact command
  and output.
- Tests for a new screen must cover its loading, empty, error and success states
  plus its authorization boundary.

## Current coverage

| Layer | State |
| --- | --- |
| Static analysis | passing (0 errors/warnings) |
| Flutter unit/widget | 19 passing; new representation helpers covered; new screens not yet widget-tested |
| PWA unit | 5 passing |
| Contract conformance | 0 failures |
| Runtime smoke | 22/22 pass |
| End-to-end | not implemented |

The gap between the first five layers and the last is the reason the project is
reported as incomplete.
