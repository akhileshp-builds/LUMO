# Admin Panel Integration Readiness — Lumo AI Chat Platform

> **Scope Boundary:** This repository contains **only** the user-facing Lumo web application (`frontend/`) and REST API (`backend/`). The Admin Panel and Dashboard are developed independently by a separate team. **No Admin Panel routes or UI components are implemented in this repository.**

---

## 1. Shared Database Strategy (Single Migration Owner)

Both services target the same PostgreSQL database (`lumo_chatbot` in local development).

1. **Migration Ownership:** The User-Facing Django Backend (`backend/`) is the **sole migration owner** for the 5 core domain tables plus SimpleJWT blacklist tables:
   - `users` (`apps.users.models.CustomUser`)
   - `user_settings` (`apps.users.models.UserSettings`)
   - `conversations` (`apps.conversations.models.Conversation`)
   - `messages` (`apps.messages.models.Message`, app label `chat_messages`)
   - `usage_records` (`apps.usage.models.UsageRecord`)
   - `token_blacklist_outstandingtoken` / `token_blacklist_blacklistedtoken` (`rest_framework_simplejwt.token_blacklist`)
2. **Admin Service ORM Mapping (`managed = False`):**
   - If the Admin backend uses Django ORM, it MUST declare `class Meta: managed = False` and matching `db_table` names for shared core tables (`users`, `user_settings`, `conversations`, `messages`, `usage_records`) so it never runs competing `ALTER TABLE` migrations.
   - Any Admin-specific tables (audit logs, announcements, quota policies) MUST live in dedicated `admin_*` tables managed exclusively by the Admin service migrations.
3. **Zero-Destructive-Delete Policy:**
   - Because `UsageRecord.user` uses `on_delete=models.PROTECT`, the Admin Panel MUST **deactivate** or **suspend** accounts via `CustomUser.account_status` (`suspended`, `deactivated`, `pending_verification`) rather than executing SQL `DELETE` on `users`.

---

## 2. User Model Contract (`users` / `CustomUser`)

Defined in [models.py](file:///C:/Users/AKHILESH/Desktop/Lumo-chatbot/backend/apps/users/models.py):

| Column | Type | Constraint / Choices | User-Facing Backend Behavior | Admin Panel Responsibilities |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` PK | `uuid4()` | Primary FK everywhere; embedded in JWT `user_id` claim | Read/filter target user |
| `email` | `VARCHAR(255)` | Unique + `UNIQUE(LOWER(email))` | Normalized `strip().lower()`; `USERNAME_FIELD` | Read / search user accounts |
| `full_name` | `VARCHAR(150)` | Optional (`''` default) | Editable via `PATCH /api/v1/users/me/` | Read-only display or admin moderation |
| `role` | `VARCHAR(20)` | `'user' \| 'admin' \| 'super_admin'` (default `'user'`) | Never exposed as writable on registration/profile endpoints | Assign/revoke `'admin'` / `'super_admin'` roles |
| `account_status` | `VARCHAR(30)` | `'active' \| 'suspended' \| 'pending_verification' \| 'deactivated'` | Checked on login, refresh, cookie auth (`CookieJWTAuthentication`), and DRF `IsActiveAccount` | Update status to suspend/reactivate/deactivate accounts |
| `token_version` | `INTEGER` | `>= 1` (default `1`) | Embedded in JWT claims; mismatch immediately returns `401` | Increment (`token_version += 1`) when suspending/revoking sessions |
| `is_active` | `BOOLEAN` | Default `True` | Automatically synced in `CustomUser.save()` (`account_status == 'active'`) | Keep synchronized if updating via raw SQL instead of ORM `.save()` |
| `is_staff` | `BOOLEAN` | Default `False` | Standard Django flag | Gate Django/Admin staff access |
| `is_superuser` | `BOOLEAN` | Default `False` | Standard Django superuser flag | Gate `super_admin` elevated controls |
| `email_verified_at` | `TIMESTAMPTZ` | Nullable | Null until verification workflow populates it | View/verify email verification state |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | Managed timestamps | Returned in `/api/v1/auth/me/` & `/api/v1/users/me/` | Audit/reporting |

> **Important Note on Raw SQL Updates by Admin:** `CustomUser.save()` automatically enforces `self.is_active = self.account_status == "active"`. If the Admin backend updates `users.account_status` via bulk `.update()` or SQL, it MUST also set `is_active = (account_status = 'active')` **and** increment `token_version = token_version + 1` to invalidate active `15-minute` access cookies and `7-day` refresh cookies immediately.

---

## 3. Roles, Permissions & Access Boundaries

| Capability | `'user'` | `'admin'` | `'super_admin'` |
| :--- | :--- | :--- | :--- |
| Register / Login / Use `/api/v1/*` | Allowed (`account_status == 'active'`) | Allowed (`account_status == 'active'`) | Allowed (`account_status == 'active'`) |
| Read/Edit own profile, settings, conversations, messages | Allowed (strict `user=request.user` scope) | Allowed (strict `user=request.user` scope on `/api/v1/*`) | Allowed (strict `user=request.user` scope on `/api/v1/*`) |
| Read/Edit other users' `/api/v1/*` data | **Forbidden** (`404`/`403`) | **Forbidden** on `/api/v1/*` | **Forbidden** on `/api/v1/*` |
| Admin Dashboard `/api/admin/v1/*` | **Forbidden (`403`)** | Allowed (per Admin team RBAC) | Allowed (full Admin access) |

### User-Facing Privilege Escalation Protections
- `RegisterSerializer`, `UserMeSerializer`, and `UserSettingsSerializer` **never** accept `role`, `account_status`, `is_staff`, `is_superuser`, `is_active`, or `token_version`.
- `CookieJWTAuthentication` and `IsActiveAccount` execute on every protected `/api/v1/*` request and reject non-active accounts with standardized `403` error codes (`ACCOUNT_SUSPENDED`, `ACCOUNT_DEACTIVATED`, `ACCOUNT_PENDING_VERIFICATION`).

---

## 4. Usage Records Contract (`usage_records` / `UsageRecord`)

Defined in [models.py](file:///C:/Users/AKHILESH/Desktop/Lumo-chatbot/backend/apps/usage/models.py):

- **Write Ownership:** The User-Facing Backend (`apps.usage.services.record_usage`) is the **sole writer** of `usage_records`. Records are append-only and written for every completed, failed, or cancelled AI invocation.
- **Admin Panel Role:** Read/aggregate only for dashboards, tenant/user cost tracking, and model analytics.
- **Schema Guarantees:**
  - `provider`: `'anthropic' | 'openai' | 'gemini'`
  - `model`: canonical model ID (e.g., `'gemini-3.5-flash-lite'`, `'claude-sonnet-4-20250514'`)
  - `input_tokens`, `output_tokens`, `total_tokens` (`total_tokens == input_tokens + output_tokens` enforced by DB constraint)
  - `estimated_cost_usd` (`NUMERIC(12, 6) >= 0.000000`, calculated using snapshot pricing in `apps.ai_providers.pricing`)
  - `latency_ms` (`INTEGER >= 0`)
  - `status`: `'success' | 'error' | 'cancelled'`
  - `conversation_id`, `message_id`: nullable FKs (`ON DELETE SET NULL`) so deleting a conversation preserves financial/usage history.
- **Pre-Built Indexes for Admin Queries:**
  - `usage_user_created_idx` (`user_id`, `-created_at`)
  - `usage_provider_model_idx` (`provider`, `model`, `-created_at`)
  - `usage_created_idx` (`-created_at`)

---

## 5. API Compatibility & Namespace Isolation

| Service | Route Prefix | Auth Strategy | CORS / Origin Policy |
| :--- | :--- | :--- | :--- |
| **User-Facing API (This Repo)** | `/api/v1/*` | HttpOnly cookies (`lumo_access_token`, `lumo_refresh_token`) + `X-CSRFToken` | `CORS_ALLOWED_ORIGINS` (`http://localhost:5173` in dev; user web origin in prod) |
| **Admin API (Admin Team)** | `/api/admin/v1/*` | Admin team choice (can share JWT signing secret & `CustomUser` table) | Separate origin / VPN / Admin SPA domain |

### Standard User-Facing API Envelope & Status Codes
- Success envelope: `{ "success": true, "data": ..., "meta": { "request_id": "..." } }` (plus `"pagination"` in `meta` on paginated `/conversations/` and `/messages/`).
- Error envelope: `{ "success": false, "error": { "code": "...", "message": "...", "details": {...}, "request_id": "..." } }`.
- Admin team should preserve consistent `account_status` values (`active`, `suspended`, `pending_verification`, `deactivated`) and increment `token_version` + blacklist active refresh tokens when revoking user access.

---

## 6. Administrative Access & Operational Requirements

1. **Secrets Isolation:** `GEMINI_API_KEY` and `ANTHROPIC_API_KEY` belong only to the AI-serving user backend (or secrets vault); the Admin frontend/backend only needs read access to `usage_records` for cost reporting.
2. **Quota Enforcement Hook:** Today the user backend enforces `CHAT_DAILY_MAX_REQUESTS` and `CHAT_DAILY_MAX_TOKENS` from environment config via `apps.usage.selectors.enforce_daily_usage_quota`. When the Admin Panel introduces per-user or per-tier dynamic quotas (`admin_quota_policies`), `enforce_daily_usage_quota` can read those policies with minimal change.
3. **Database Backups & Connection Pooling:** Deploy both backends against PostgreSQL using separate DB roles if stricter least-privilege separation is desired (e.g., Admin role gets `SELECT` on `conversations`/`messages`/`usage_records` and controlled `UPDATE(account_status, is_active, role, token_version)` on `users`).
