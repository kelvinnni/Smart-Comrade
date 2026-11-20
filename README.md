# Smart Comrade

> Student collaboration and academic coordination platform for the N.O.U. Digital Systems ecosystem. FastAPI backend serving the native app and Progressive Web App (PWA).

[![Status](https://img.shields.io/badge/status-active-brightgreen)]()
[![Python](https://img.shields.io/badge/python-3.12-blue)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-latest-teal)]()
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue)]()
[![License](https://img.shields.io/badge/license-proprietary-red)]()

---

## Overview

Smart Comrade is a multi-module academic platform serving students, student leaders, academic administrators, and external participants (lecturers, mentors, alumni, investors, organizations). It provides the operational backbone for student collaboration, unit coordination, assessments, projects, communication, and governance.

The backend exposes a single REST API consumed by two sibling environments:

- **Native App** — the operational student environment (groups, messaging, governance, awareness)
- **Progressive Web App (PWA)** — the formal academic and evaluation environment (assessments, project showcase, external engagement)

**560 routes** are currently registered across 14 modules.

---

## Features

- **Academic Structure Management** — institutions, schools, courses, units, academic years, semesters, student enrollments, and unit offerings
- **Student Groups** — group creation, membership, leadership elections, meetings, activities, announcements, and timetables
- **Unit Representation** — Unit Representatives, coordination networks, unit-level discussions, issues, questions, and shared resources
- **Assessments** — creation, question banks, attempts, grading, results, appeals, and analytics with AI-assisted drafting
- **Elections & Governance** — multi-level elections (group, school, institution, county), candidate management, voting, results, disputes, and impeachment proceedings
- **Communication** — direct messaging (gated by contact requests), official announcements (all scopes), persistent notifications, shared files, and discussion forums
- **Financial** — subscriptions, transactions, invoices, receipts, refunds, fee handling (nomination, transfer, club election, event advertising), reconciliation, and M-Pesa integration
- **Identity & Authentication** — registration for 13 user types, JWT sessions, 2FA (TOTP, email, SMS), password reset, break-glass access, and admin invitation workflow
- **Community Chats** — course-year, school, and institution text communities with moderation
- **Activity Clubs** — institution-scoped clubs with milestone reporting, elections, and county promotion

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Framework | FastAPI |
| ORM | SQLAlchemy 2.0 (declarative, `Mapped[]` typed) |
| Migrations | Alembic |
| Database | PostgreSQL |
| Validation | Pydantic v2 + `pydantic-settings` |
| Auth | JWT (`python-jose`), bcrypt, TOTP (`pyotp`) |
| HTTP Client | httpx |
| Cache / Rate Limit | Redis (falls back to in-memory) |
| Payments | M-Pesa (primary), card, bank, manual |
| OCR / Extraction | pymupdf, pytesseract, optional OpenAI |
| Testing | pytest, pytest-cov |

---

## Architecture

The platform is split into a single FastAPI backend and two sibling frontend environments.

### Backend (`backend/`)

```
backend/
├── app/
│   ├── api/          Route modules (one per domain)
│   ├── core/         Settings, security, dependencies
│   ├── models/       SQLAlchemy 2.0 models
│   ├── schemas/      Pydantic v2 request/response contracts
│   └── services/     Business logic
├── alembic/          Database migrations
├── scripts/          Operational + verification scripts
└── Dockerfile        Multi-stage, non-root, healthchecked
```

### Frontend (`frontend/`)

An npm workspace holding two installable **Vite + React** PWAs served from
separate subdomains, plus a shared design system. Students do not get a PWA
(they use the native app); the browser apps cover the other two audiences.

```
frontend/
├── apps/admin/       Admin console PWA (navy) — Module 014, Super Admin
├── apps/external/    External Engagement PWA (teal) — Module 013
└── packages/ui/      Shared tokens, components, and API client
```

| App | Audience | Theme |
|---|---|---|
| Admin console (`admin.smartcomrade.app`) | Platform administrators | Dark navy `#0F2B50` / `#072348`, gold accent |
| External Engagement (`app.smartcomrade.app`) | External participants (investor, mentor, organization, alumni, specialist) | Teal `#148B92`, tint `#ECF7F7`, gold accent |

Because the apps live on their own subdomains, every API call is cross-origin;
the backend allow-lists them via the `CORS_ORIGINS` setting (see
`backend/app/core/config.py`). See `frontend/README.md` for the full command
reference and the module 013/014 surface each app exposes.

### Infrastructure

Containerisation (`docker-compose.yml`), Kubernetes manifests (`k8s/`), and a
validate → test → build → scan → deploy CI pipeline (`.gitlab-ci.yml`) are
included. `backend/scripts/validate_infra.py` checks the whole tree,
`frontend/scripts/smoke_preview.py` checks a running PWA's shell, manifest,
and icons, and `backend/scripts/verify_cors.py` confirms the CORS wiring at
runtime.

---

*Backend and frontend are versioned together in this repository.*
