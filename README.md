# Lumo — AI Chat Platform (User-Facing Application & Backend API)

Lumo is a production-ready AI Chat Platform built with a **React + Vite (JavaScript/JSX) + Tailwind CSS** frontend and a **Python + Django REST Framework + PostgreSQL** backend, powered by **Google Gemini** (default: `gemini-3.5-flash-lite`) and **Anthropic Claude** through a provider-agnostic AI abstraction layer (`BaseAIProvider`).

> **Project Phase:** Phase 10 — Complete Application Testing & Integration Readiness (**Completed**).
> **Scope Note:** This repository contains **only the user-facing web application and its supporting backend APIs**. The Admin Panel and Dashboard are developed independently by a separate team and integrate via [ADMIN_INTEGRATION.md](./ADMIN_INTEGRATION.md).

---

## Technology Stack

| Layer | Technology | Status |
| :--- | :--- | :--- |
| **Frontend** | React 19, Vite 7, JavaScript (JSX), Tailwind CSS, React Router, Axios, TanStack Query, Lucide React, React Hook Form, Zod, `react-markdown`, `rehype-sanitize`, `react-syntax-highlighter` | Implemented & tested (`17` Vitest specs) |
| **Backend** | Python 3.14, Django 5.2, Django REST Framework, `djangorestframework-simplejwt`, `django-cors-headers`, `drf-spectacular`, `psycopg` | Implemented & tested (`43` Django tests incl. 18-step E2E & Gemini) |
| **Database** | PostgreSQL 19 (`lumo_chatbot`) | Migrated (`CustomUser`, `UserSettings`, `Conversation`, `Message`, `UsageRecord`, `token_blacklist`) |
| **AI Providers** | Google Gemini (`google-genai`, default `gemini-3.5-flash-lite`) & Anthropic Claude (`anthropic`) | Integrated behind `BaseAIProvider` with SSE streaming |
| **Future AI Providers** | OpenAI API | Architecture prepared (`OpenAIProvider` stub) |

---

## Quick Start (Local Development)

See [DEVELOPMENT_GUIDE.md](./DEVELOPMENT_GUIDE.md) for full setup, linting, and migration commands.

### Backend (`backend/`)
Use the backend virtual environment inside `backend/.venv` (not a root `.venv`):

**PowerShell / Windows CMD:**
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 8000
```

**Git Bash (`MINGW64`):**
```bash
cd backend && ./.venv/Scripts/python.exe manage.py runserver 8000
```
- Health endpoint: `http://localhost:8000/api/v1/health/`
- OpenAPI docs: `http://localhost:8000/api/v1/docs/`

### Frontend (`frontend/`)
```bash
cd frontend
npm run dev
```
- Open the app at `http://localhost:5173/` *(use `localhost`, not `127.0.0.1`, so `SameSite=Lax` auth cookies match `VITE_API_BASE_URL=http://localhost:8000/api/v1`)*.
- Configure `GEMINI_API_KEY` (and/or `ANTHROPIC_API_KEY`) in `backend/.env` before sending live chat prompts.

---

## Documentation Index

| Document | Purpose |
| :--- | :--- |
| [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) | Vision, product scope, boundaries with the Admin Panel, and core user journeys |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | System architecture, frontend/backend folder structures, AI provider layer, and Admin integration plan |
| [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md) | PostgreSQL ER diagram, table definitions, constraints, indexes, and deletion policies |
| [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) | Versioned `/api/v1/` endpoint contracts, SSE streaming format, response envelopes, and error codes |
| [DEVELOPMENT_GUIDE.md](./DEVELOPMENT_GUIDE.md) | Environment setup, startup/migration commands, linting/formatting, and coding conventions |
| [SECURITY.md](./SECURITY.md) | Authentication, authorization, account status enforcement, secrets management, and AI safety controls |
| [TESTING.md](./TESTING.md) | Test suites, verification commands, observed results, and browser QA status |
| [ADMIN_INTEGRATION.md](./ADMIN_INTEGRATION.md) | Shared DB strategy, user/role/status contract, usage ledger, and `/api/admin/v1/` integration guide |
| [CURRENT_STATUS.md](./CURRENT_STATUS.md) | Observed repository/environment audit and phase deliverables tracker |
| [ROADMAP.md](./ROADMAP.md) | Completed Phases 1–10 milestones and post-handover roadmap |
