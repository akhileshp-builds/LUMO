# Development Guide — Lumo AI Chat Platform

> **Current State:** Phases 1–10 complete + Google Gemini (`gemini-3.5-flash-lite`) & Anthropic Claude SSE streaming active (`43` backend tests, `17` frontend Vitest specs).

---

## 1. Local Environment Audit (Observed)

| Tool / Service | Observed State | Notes |
| :--- | :--- | :--- |
| **Node.js / npm** | `v24.13.1` / `11.8.0` | Installed globally |
| **Python** | `3.14.8` | Virtual environment created at `backend/.venv` |
| **PostgreSQL** | `PostgreSQL 19.0` (`postgresql-x64-19` Running) | Database `lumo_chatbot` created on `localhost:5432` |
| **Git** | `2.53.0.windows.1` | Root `.gitignore` configured |

> **Note on Docker Compose:** Docker Compose was intentionally omitted in Phase 2 because PostgreSQL 19, Python 3.14, and Node.js 24 are running natively on the local development machine with zero container overhead.

---

## 2. Environment Files

Never commit `.env` files containing real secrets. Templates are provided:

- **Backend:** Copy `backend/.env.example` to `backend/.env` and configure `DJANGO_SECRET_KEY`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `DEFAULT_AI_MODEL`, `GEMINI_API_KEY`, optional comma-separated `GEMINI_FALLBACK_API_KEYS`, `GEMINI_MODEL`, and optional `ANTHROPIC_API_KEY`.
- **Frontend:** Copy `frontend/.env.example` to `frontend/.env` and configure `VITE_API_BASE_URL=http://localhost:8000/api/v1`.

---

## 3. Dependency Installation Commands

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements\dev.txt
```

### Frontend
```powershell
cd frontend
npm install
```

---

## 4. Database & Migration Commands

Ensure PostgreSQL is running and `lumo_chatbot` exists:

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations
.\.venv\Scripts\python.exe manage.py migrate
```

> **Note on `apps.messages`:** `apps.messages.apps.ChatMessagesConfig` defines `label = "chat_messages"` so it never collides with `django.contrib.messages`.

---

## 5. Development Startup Commands

### Backend Server (Port 8000)
Always run from `backend/` using `backend/.venv`:

**PowerShell / CMD:**
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py runserver 8000
```

**Git Bash (`MINGW64`):**
```bash
cd backend && ./.venv/Scripts/python.exe manage.py runserver 8000
```
Key backend endpoints:
- `GET http://localhost:8000/api/v1/health/`
- `GET http://localhost:8000/api/v1/schema/`
- `GET http://localhost:8000/api/v1/docs/`

### Frontend Dev Server (Port 5173)
```bash
cd frontend
npm run dev
```
Open `http://localhost:5173/` (match `localhost` with `VITE_API_BASE_URL=http://localhost:8000/api/v1` so cookies remain first-party).

### Production Build Preview (Frontend)
```powershell
cd frontend
npm run build
npm run preview
```

---

## 6. Linting & Formatting Configuration

### Backend (`ruff` via `backend/pyproject.toml`)
```powershell
cd backend
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```
Auto-format:
```powershell
.\.venv\Scripts\ruff.exe format .
```

### Frontend (`eslint` + `prettier` + `vitest`)
```powershell
cd frontend
npm run lint
npm run format:check
npm run test
```
### Backend Tests (`Django APITestCase`)
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py test
```
Auto-format:
```powershell
npm run format
```

---

## 7. Coding & Naming Conventions

### Frontend (React + JavaScript JSX + Tailwind)
- **Components & Pages:** `PascalCase.jsx` (`Button.jsx`, `ChatPage.jsx`, `HistoryPage.jsx`).
- **Hooks, Services, Utilities, Constants:** `camelCase.js` (`apiClient.js`, `useDebounce.js`, `formatDate.js`).
- **Styling:** Tailwind utility classes backed by CSS RGB variables in `src/styles/index.css` and design tokens in `tailwind.config.js`.
- **Layer Rule:** Components must not call `apiClient` directly—use feature hooks/services or TanStack Query query functions.

### Backend (Python + Django REST Framework)
- **Modules, Functions, Variables:** `snake_case`.
- **Classes, Models, Serializers, Exceptions:** `PascalCase`.
- **Layer Rule:** Views handle HTTP parsing/permissions and return `apps.common.responses` envelopes; business logic belongs in `services.py`.
