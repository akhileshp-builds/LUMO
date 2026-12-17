# Architecture Design — Lumo AI Chat Platform

## 1. High-Level System Architecture

```mermaid
flowchart LR
    Browser["React + Vite SPA (JSX + Tailwind)"]
    API["Django REST Framework API (/api/v1/)"]
    Auth["Auth & Permissions (JWT + Account Status)"]
    Services["Domain Services (Conversations, Messages, Usage)"]
    ProviderLayer["AI Provider Abstraction (BaseAIProvider)"]
    Claude["AnthropicProvider & GeminiProvider"]
    Future["Future: OpenAIProvider"]
    DB[("PostgreSQL (Core Schema)")]
    AdminTeam["Admin Panel & API (Separate Team)"]

    Browser -- "HTTPS JSON / SSE" --> API
    API --> Auth --> Services
    Services --> DB
    Services --> ProviderLayer
    ProviderLayer --> Claude
    ProviderLayer -. "Pluggable" .-> Future
    AdminTeam -. "Shared User/Usage Contract" .-> DB
```

### Design Pillars
1. **Feature-Based Frontend:** Code is organized by product domain (`auth`, `chat`, `conversations`, `settings`, `profile`) rather than file type alone, minimizing cross-feature coupling.
2. **Domain-Based Backend:** Django apps map cleanly to bounded domains (`users`, `authentication`, `conversations`, `messages`, `ai_providers`, `usage`, `common`).
3. **Business vs. Presentation Separation:**
   - **Frontend:** Components render props and trigger hook callbacks; hooks manage state; services handle HTTP/SSE transport and DTO mapping.
   - **Backend:** Views/Serializers handle HTTP validation and serialization; `services.py` encapsulates domain rules and transactions; `selectors.py` handles complex read queries.
4. **Centralized Error Handling:** All backend exceptions funnel through a single DRF exception handler producing a standardized JSON error envelope; the frontend API client normalizes HTTP/network errors into typed UI-friendly error objects.

---

## 2. Frontend Architecture & Folder Structure

**Stack:** React 19, Vite 7, JavaScript (JSX), Tailwind CSS  
**Naming Conventions:**
- `PascalCase.jsx` for all React components, context providers, and route pages (`MessageBubble.jsx`, `AuthContext.jsx`, `LoginPage.jsx`).
- `camelCase.js` for hooks (`useChat.js`), services (`messageService.js`), and utilities (`formatDate.js`).

```text
frontend/
├── index.html                      # Vite HTML entry point
├── package.json                    # Dependencies and npm scripts (dev, build, lint, format, test)
├── vite.config.js                  # Vite build & manualChunks bundle splitting + Vitest config
├── tailwind.config.js              # Tailwind theme tokens, darkMode: 'class', and content paths
├── postcss.config.js               # PostCSS pipeline for Tailwind
├── eslint.config.js                # ESLint flat config
├── .prettierrc                     # Prettier formatting config
├── .env.example                    # Documented frontend env vars (VITE_API_BASE_URL)
└── src/
    ├── main.jsx                    # React root mount & providers
    ├── App.jsx                     # Top-level Router, QueryClient, AuthProvider, ThemeProvider, ErrorBoundary
    ├── styles/
    │   └── index.css               # Tailwind directives & light/dark CSS design tokens
    ├── constants/
    │   ├── apiRoutes.js            # Centralized /api/v1/ endpoint builders
    │   ├── errorCodes.js           # Backend error code -> user-friendly message mapping
    │   └── models.js               # Fallback model metadata defaults
    ├── test/
    │   └── setupTests.js           # Vitest DOM/test setup
    ├── utils/
    │   ├── formatDate.js           # Timestamp & relative time formatting helpers
    │   └── validators.js           # Client-side Zod/form validation helpers
    ├── services/
    │   ├── apiClient.js            # Axios client (withCredentials, CSRF injection, single-flight refresh, error normalization)
    │   └── sseClient.js            # Fetch-based SSE stream reader with CSRF, AbortController & single-flight refresh
    ├── context/
    │   ├── AuthContext.jsx         # Authenticated session state, cookie check, login/signup/logout actions
    │   ├── ThemeContext.jsx        # Light/dark/system theme state synced with UserSettings
    │   └── ToastContext.jsx        # Global toast notification state
    ├── hooks/
    │   ├── useDebounce.js          # Generic debounce hook
    │   └── useClickOutside.js      # Generic click-outside hook
    ├── components/
    │   ├── ui/                     # Reusable UI primitives (Avatar, Badge, Button, Card, ConfirmDialog, Dropdown, Input, Modal, PasswordInput, Skeleton, Spinner, Textarea)
    │   ├── layout/                 # App shell (AppLayout.jsx, Header.jsx, WorkspaceLayout.jsx, TopBar.jsx)
    │   └── feedback/               # ErrorBoundary.jsx, EmptyState.jsx, ToastContainer.jsx
    ├── routes/
    │   ├── AppRoutes.jsx           # Route definitions (/login, /signup, /chat/:id, /history, /profile, /settings, etc.)
    │   ├── ProtectedRoute.jsx      # Redirects unauthenticated users to /login
    │   └── PublicOnlyRoute.jsx     # Redirects authenticated users away from auth pages
    ├── pages/
    │   ├── LoginPage.jsx
    │   ├── SignupPage.jsx
    │   ├── ForgotPasswordPage.jsx
    │   ├── ResetPasswordPage.jsx
    │   ├── ChatPage.jsx            # Welcome screen & active streaming conversation view
    │   ├── HistoryPage.jsx         # Searchable, paginated conversation history management
    │   ├── ProfilePage.jsx         # Profile details & usage summary view
    │   ├── SettingsPage.jsx        # Appearance theme, model defaults, password change, logout
    │   └── NotFoundPage.jsx
    └── features/
        ├── auth/                   # AuthCardLayout, LoginForm, SignupForm, ForgotPasswordForm, ResetPasswordForm, useAuth, authService, tests
        ├── chat/                   # WelcomeScreen, ChatWindow, MessageList, MessageBubble, MessageActions, ChatComposer, ChatErrorBanner, CodeBlock, MarkdownRenderer, StreamingIndicator, useChat, messageService, tests
        ├── conversations/          # Sidebar, ConversationList, ConversationItem, ConversationSearch, useConversations, groupConversations, conversationService, tests
        ├── profile/                # ProfileForm, profileService
        └── settings/               # AppearanceSettings, ModelSettingsForm, ChangePasswordForm, AccountActionsCard, settingsService, tests
```

### Directory Responsibilities & Boundaries

| Directory | Responsibility | Belongs Here | Must NOT Be Placed Here |
| :--- | :--- | :--- | :--- |
| `src/components/ui/` | Pure reusable UI primitives | `Button.jsx`, `Modal.jsx`, `Badge.jsx` | API calls, feature-specific state, `AuthContext` imports |
| `src/services/` | Core HTTP & SSE transport | `apiClient.js`, `sseClient.js`, refresh-token queue | React hooks, JSX, UI toast rendering |
| `src/features/<domain>/services/` | Domain API calls & response mapping | `chatService` methods calling `apiClient` | JSX, Tailwind classes, React state |
| `src/features/<domain>/hooks/` | Feature state, caching, side effects | `useChat.js`, `useConversations.js`, `useAuth.js` | Direct `fetch`/`axios` calls, raw markup |
| `src/features/<domain>/components/` | Feature presentation components | `MessageBubble.jsx`, `ChatComposer.jsx` | Direct API calls, token storage access |
| `src/pages/` | Route entry points | Composition of layout + feature components | Heavy business logic or inline API requests |
| `src/utils/` | Pure stateless JS functions | Date formatting, string truncation, validators | React components, API requests, side effects |

---

## 3. Backend Architecture & Folder Structure

**Stack:** Python, Django, Django REST Framework, PostgreSQL  
**Naming Conventions:**
- `snake_case.py` for all Python modules, packages, functions, and variables.
- `PascalCase` for classes, models, serializers, exceptions, and views.
- Clear Django app boundaries; cross-app mutations occur through exposed service functions rather than ad-hoc cross-app ORM writes.

```text
backend/
├── manage.py                       # Django CLI entry point
├── pyproject.toml                  # Ruff lint/format configuration & Python project metadata
├── requirements/                   # Pinned dependencies (base.txt, dev.txt)
├── .env.example                    # Documented backend env vars (no secrets committed)
├── config/
│   ├── __init__.py
│   ├── asgi.py                     # ASGI entry point
│   ├── wsgi.py                     # WSGI entry point
│   ├── urls.py                     # Root URL router (/api/v1/...)
│   └── settings/
│       ├── __init__.py
│       ├── base.py                 # Shared settings (installed apps, DRF, logging, JWT cookies, quotas)
│       ├── development.py          # Local debug, dev CORS, console logging
│       └── production.py           # Strict SSL, HSTS, production logging, locked CORS
└── apps/
    ├── __init__.py
    ├── common/                     # Shared infrastructure (no domain models)
    │   ├── exceptions.py           # Base AppException hierarchy + centralized DRF custom_exception_handler
    │   ├── responses.py            # success_response() and error_response() envelope builders
    │   ├── pagination.py           # StandardPagePagination
    │   ├── permissions.py          # ensure_user_active, IsActiveAccount
    │   ├── mixins.py               # UUIDPrimaryKeyMixin, TimestampMixin
    │   ├── middleware.py           # RequestIDMiddleware (attaches X-Request-ID)
    │   ├── logging.py              # SensitiveDataFilter log redaction
    │   ├── validators.py           # strip_nul_bytes and input helpers
    │   ├── views.py                # HealthCheckView (/api/v1/health/)
    │   ├── tests.py                # Security & performance integration tests
    │   └── tests_e2e.py            # Complete 18-step E2E & cross-user isolation tests
    ├── users/
    │   ├── models.py               # CustomUser, UserSettings
    │   ├── managers.py             # CustomUserManager
    │   ├── serializers.py          # UserMeSerializer, UserSettingsSerializer
    │   ├── services.py             # Profile updates, settings defaults & updates
    │   ├── views.py                # UserMeView, UserSettingsView, ModelCatalogView
    │   ├── urls.py                 # /api/v1/users/me/, /api/v1/settings/, /api/v1/models/
    │   └── migrations/
    ├── authentication/
    │   ├── cookies.py              # HttpOnly cookie setters/clearers
    │   ├── backends.py             # CookieJWTAuthentication + CSRF validation + token_version check
    │   ├── serializers.py          # Register, Login, ChangePassword, PasswordReset serializers
    │   ├── services.py             # Registration, password reset/change, token_version bumping, logout blacklisting
    │   ├── views.py                # CSRFTokenView, RegisterView, LoginView, RefreshTokenView, LogoutView, CurrentUserView, ChangePasswordView, PasswordReset views
    │   └── urls.py                 # /api/v1/auth/...
    ├── conversations/
    │   ├── models.py               # Conversation
    │   ├── selectors.py            # User-scoped conversation queries, search, archive filtering
    │   ├── serializers.py          # Conversation serializers
    │   ├── services.py             # Create, update, hard-delete conversations
    │   ├── title_generator.py      # Configurable title generation (first_prompt strategy)
    │   ├── views.py                # ConversationListCreateView, ConversationDetailView
    │   ├── urls.py                 # /api/v1/conversations/...
    │   └── migrations/
    ├── messages/                   # Django app label: chat_messages
    │   ├── models.py               # Message (pending, streaming, completed, failed, cancelled)
    │   ├── selectors.py            # Ordered message queries
    │   ├── context_service.py      # ContextManagementService (history budget & system prompt separation)
    │   ├── serializers.py          # SendMessageSerializer, EditMessageSerializer, RegenerateMessageSerializer, MessageSerializer
    │   ├── services.py             # ChatService (sync generation, edit/truncate, regenerate, UsageRecord logging)
    │   ├── streaming_service.py    # StreamingService (SSE events, GeneratorExit cancellation handling)
    │   ├── views.py                # MessageListCreateView, StreamMessageView, RegenerateMessageStreamView, EditMessageStreamView
    │   ├── urls.py                 # /api/v1/conversations/<uuid>/messages/...
    │   └── migrations/
    ├── ai_providers/               # Pure AI abstraction (zero dependency on HTTP/DRF views)
    │   ├── base.py                 # BaseAIProvider ABC
    │   ├── dto.py                  # AIRequest, AIMessage, AIResponse, AIStreamChunk, AIUsage, ModelSpec
    │   ├── exceptions.py           # Normalized AIProviderError hierarchy
    │   ├── registry.py             # ProviderRegistry & ModelCatalog
    │   ├── pricing.py              # Model pricing table for estimated_cost_usd calculation
    │   └── providers/
    │       ├── anthropic_provider.py  # Anthropic Claude SDK implementation
    │       ├── gemini_provider.py     # Google Gemini SDK implementation (`google-genai`)
    │       └── openai_provider.py     # Reserved stub (NotImplementedError)
    └── usage/
        ├── models.py               # UsageRecord
        ├── selectors.py            # Personal usage summaries & enforce_daily_usage_quota
        ├── services.py             # record_usage() atomic ledger writer
        ├── views.py                # UserUsageSummaryView (/api/v1/usage/summary/)
        └── migrations/
```

### Backend Directory Responsibilities & Boundaries

| Directory | Responsibility | Belongs Here | Must NOT Be Placed Here |
| :--- | :--- | :--- | :--- |
| `config/settings/` | Environment-specific configuration | DB config, JWT settings, middleware, logging | Business logic, model definitions |
| `apps/common/` | Cross-cutting API infrastructure | Error handler, response envelope, mixins, pagination | Domain models (`Conversation`, `Message`) |
| `apps/*/views.py` | HTTP transport adapter | Request parsing, permission checks, serializer invocation, calling `services.py` | Direct AI SDK calls, complex ORM transactions, raw SQL |
| `apps/*/serializers.py` | Input validation & output shaping | DRF field validation, read/write DTO schemas | External HTTP calls, token counting, business orchestration |
| `apps/*/services.py` | Domain business logic & transactions | `@transaction.atomic` workflows, invariant enforcement | `Request`/`Response` HTTP objects |
| `apps/*/selectors.py` | Read-only database queries | `select_related`/`prefetch_related`, filtering | Database writes (`create`, `update`, `delete`) |
| `apps/ai_providers/` | Vendor-neutral AI integration | `BaseAIProvider`, provider adapters, error mapping | Django models, DRF views, user/conversation logic |

---

## 4. Request Lifecycle & Separation of Concerns

### Non-Streaming / Streaming Message Flow
1. **HTTP Layer (`apps/messages/views.py`):** Authenticates JWT, verifies `IsActiveAccount`, validates payload via `SendMessageSerializer`, verifies user owns `Conversation`.
2. **Service Layer (`apps/messages/services.py`):**
   - Persists the user `Message` (`role='user'`, `status='completed'`, next `sequence_number`).
   - Loads `UserSettings` + `Conversation` settings (`model`, `temperature`, `max_tokens`, `system_prompt`).
   - Loads recent conversation history via `selectors.py` within context budget.
   - Creates a placeholder assistant `Message` (`status='streaming'` or `'pending'`).
   - Builds a provider-agnostic `AIRequest` DTO.
3. **AI Provider Layer (`apps/ai_providers/`):**
   - `ProviderRegistry` resolves the provider for the requested `model`.
   - `GeminiProvider` / `AnthropicProvider` translates `AIRequest` into vendor SDK format, streams or awaits response, and yields `AIStreamChunk` / returns `AIResponse`. (`EventStreamRenderer` allows DRF `Accept: text/event-stream` negotiation on SSE endpoints.)
   - Any vendor error is translated into an internal `AIProviderError` subclass.
4. **Completion & Accounting:**
   - Assistant `Message` is updated to `status='completed'` (or `'failed'` on error) with final content and metadata.
   - `Conversation.last_message_at` is updated.
   - `apps/usage/services.py` writes an immutable `UsageRecord` with token counts, latency, and estimated cost.

---

## 5. API Versioning Strategy

- **URI Path Versioning:** All endpoints are prefixed with `/api/v1/`.
- **Namespace Isolation:** DRF's `NamespaceVersioning` or explicit URL prefixing ensures `v1` contracts remain stable. Breaking schema changes in the future will introduce `/api/v2/` alongside a deprecation window for `v1`.
- **No Unversioned Business Endpoints:** Only `/api/v1/health/` (and optional root `/health/` for load balancers if needed) exists outside business routes.

---

## 6. AI Provider Abstraction Design

```mermaid
classDiagram
    class BaseAIProvider {
        <<abstract>>
        +provider_name: str
        +generate(request: AIRequest) AIResponse
        +stream(request: AIRequest) Iterator~AIStreamChunk~
        +validate_model(model_id: str) bool
        +list_models() list~ModelSpec~
    }
    class AnthropicProvider {
        +provider_name = "anthropic"
        +generate(request: AIRequest) AIResponse
        +stream(request: AIRequest) Iterator~AIStreamChunk~
    }
    class GeminiProvider {
        +provider_name = "gemini"
        +generate(request: AIRequest) AIResponse
        +stream(request: AIRequest) Iterator~AIStreamChunk~
    }
    class OpenAIProvider {
        <<future>>
    }
    BaseAIProvider <|-- AnthropicProvider
    BaseAIProvider <|-- OpenAIProvider
    BaseAIProvider <|-- GeminiProvider
```

### Core Contracts (`apps/ai_providers/dto.py`)
- **`AIMessage`**: `role` (`user` | `assistant`), `content` (`str`).
- **`AIRequest`**: `model` (`str`), `messages` (`list[AIMessage]`), `system_prompt` (`str | None`), `temperature` (`float`), `max_tokens` (`int`), `metadata` (`dict`).
- **`AIUsage`**: `input_tokens` (`int`), `output_tokens` (`int`), `total_tokens` (`int`).
- **`AIResponse`**: `content` (`str`), `model` (`str`), `provider` (`str`), `stop_reason` (`str | None`), `usage` (`AIUsage`), `latency_ms` (`int`).
- **`AIStreamChunk`**: `delta_text` (`str`), `is_final` (`bool`), `stop_reason` (`str | None`), `usage` (`AIUsage | None`).

### Why This Scales to Additional Providers (e.g., OpenAI)
- **Vendor-specific details stay inside each adapter:** e.g., Anthropic top-level `system` parameter vs. Gemini `system_instruction` + `model` role vs. OpenAI `role: "system"` message.
- **Model Registry (`ProviderRegistry`):** Maps canonical model identifiers (`gemini-3.5-flash-lite`, `claude-sonnet-4-20250514`, etc.) to their provider instance and pricing metadata. Adding OpenAI later requires only:
  1. Implementing `OpenAIProvider(BaseAIProvider)`.
  2. Registering supported model specs in `ProviderRegistry` and `pricing.py`.
  3. Zero changes to `apps/messages`, `apps/conversations`, `apps/usage`, or the React frontend.

---

## 7. Centralized Error Handling Strategy

### Backend (`apps/common/exceptions.py`)
- Custom domain exception hierarchy inheriting from `AppException`:
  - `ValidationError` (400)
  - `AuthenticationFailedError` (401)
  - `AccountStatusError` (403 — e.g., `ACCOUNT_SUSPENDED`, `ACCOUNT_DEACTIVATED`)
  - `PermissionDeniedError` (403)
  - `ResourceNotFoundError` (404)
  - `ConflictError` (409)
  - `RateLimitExceededError` (429)
  - `AIProviderUnavailableError` (502 / 503)
- A single DRF `custom_exception_handler` catches both DRF exceptions and `AppException`, logs unhandled 500s with `request_id` (stripping sensitive payloads/API keys), and returns the standardized error JSON envelope.

### Frontend (`src/services/apiClient.js` & `ErrorBoundary.jsx`)
- `apiClient.js` intercepts non-2xx responses, parses `{ error: { code, message, details, request_id } }`, handles transparent `401` token refresh once per concurrent batch, and throws a normalized `ApiError`.
- Global `ErrorBoundary.jsx` catches unexpected React render crashes with a recovery UI.

---

## 8. Admin Panel Integration Plan

Because our team is developing the **Admin Panel & Dashboard independently**, both teams must adhere to a strict integration contract without duplicating core tables or creating migration conflicts.

### 8.1 Database Integration Strategy (Recommended: Shared PostgreSQL Database, Single Migration Owner)
- **Single Migration Owner:** The User-Facing Django Backend owns and runs all migrations for the 5 core tables (`users`, `user_settings`, `conversations`, `messages`, `usage_records`).
- **Admin Team Access Pattern:**
  - If the Admin Panel uses Django, it maps to the same tables using `Meta: managed = False` (or reads/writes via approved columns/services), ensuring two codebases never run competing `ALTER TABLE` migrations on `users` or `usage_records`.
  - Admin-specific tables created by the Admin Team (e.g., `admin_audit_logs`, `system_announcements`, `quota_policies`) must use a distinct prefix (e.g., `admin_*`) so they never collide with core user-facing tables.

### 8.2 Shared User Model & Role/Status Contract
- **`CustomUser` (`users` table)** is the single identity source:
  - `role`: `'user'` | `'admin'` | `'super_admin'`
  - `account_status`: `'active'` | `'suspended'` | `'pending_verification'` | `'deactivated'`
  - `token_version`: Integer incremented whenever an Admin suspends/deactivates a user or forces session revocation.
- **Enforcement in User-Facing Backend:**
  - Login checks `account_status == 'active'`; suspended/deactivated users receive `403 Forbidden` with `ACCOUNT_SUSPENDED` or `ACCOUNT_DEACTIVATED`.
  - Every authenticated request validates `IsActiveAccount` and (via short-lived JWT + `token_version` or fast cache/DB lookup) ensures newly suspended users are blocked promptly.

### 8.3 Usage Records Contract
- The User-Facing Backend is the **sole writer** to `usage_records` (append-only on every AI invocation, whether `success`, `error`, or `cancelled`).
- The Admin Panel is a **reader/aggregator** of `usage_records` for cost tracking, user quotas, model analytics, and billing dashboards.
- Required fields guaranteed on every record: `user_id`, `provider`, `model`, `input_tokens`, `output_tokens`, `total_tokens`, `estimated_cost_usd`, `latency_ms`, `status`, `created_at`.

### 8.4 API Compatibility & Namespace Isolation
- **User-Facing API:** `/api/v1/*` (owned by this repo).
- **Admin API:** `/api/admin/v1/*` (owned by the Admin Team, behind admin role checks and separate CORS/origin policies).
- Both APIs share the same JWT signing secret / public key (or auth service) if single sign-on across `users` is desired, while strictly rejecting `role == 'user'` on `/api/admin/v1/*`.

---

## 9. Testing Strategy & Verification

See [TESTING.md](./TESTING.md) for exact commands, suite inventory, and latest observed results (`43` Django tests including the full 18-step E2E & cross-user isolation suite plus `GeminiProvider` coverage, and `17` Vitest component/integration tests across `5` files).

---

## 10. Resolved Architectural Decisions

All Phase 1 architectural open questions have been resolved and implemented:

1. **Refresh & Access Token Delivery:** HttpOnly cookies (`lumo_access_token`, `lumo_refresh_token`) paired with Django CSRF (`X-CSRFToken`) and `token_blacklist` rotation, zero `localStorage` secret storage.
2. **SSE Streaming Runtime:** Sync DRF `StreamingHttpResponse` (`X-Accel-Buffering: no`, `Cache-Control: no-cache`) using `StreamingService` with `GeneratorExit` cancellation handling.
3. **Admin Panel Integration Mode:** Documented in [ADMIN_INTEGRATION.md](./ADMIN_INTEGRATION.md) — shared PostgreSQL schema owned by `backend/` migrations (`managed = False` in Admin models if using Django) with `/api/v1/*` vs `/api/admin/v1/*` namespace separation.
4. **Python 3.14 Compatibility:** Verified working locally on Python `3.14.8` (`Django 5.2.20`, `psycopg 3.3.10`, `anthropic 0.125.0`, `djangorestframework 3.18.3`).
5. **Conversation Deletion Policy:** Immediate hard delete (`Conversation` delete cascades to `Message` and sets `UsageRecord.conversation` / `UsageRecord.message` to `NULL`).
6. **Quota & Rate Limit Ownership:** Enforced on user-facing endpoints via DRF `ScopedRateThrottle` / `UserRateThrottle` plus `enforce_daily_usage_quota` (`CHAT_DAILY_MAX_REQUESTS`, `CHAT_DAILY_MAX_TOKENS`).
7. **Frontend Performance:** `PrismLight` syntax highlighting with selective language registration and Vite `manualChunks` vendor bundle splitting (no route `React.lazy` splits so router transitions and test runners remain synchronous and responsive).
