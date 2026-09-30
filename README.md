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
