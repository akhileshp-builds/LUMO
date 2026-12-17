# Database Schema Design — Lumo AI Chat Platform

**Database Engine:** PostgreSQL (`postgresql-x64-19`)  
**Scope:** Strictly limited to the 5 core domain entities (`users`, `user_settings`, `conversations`, `messages`, `usage_records`), plus standard Django migration metadata (`django_migrations`) and active `rest_framework_simplejwt.token_blacklist` tables (`token_blacklist_outstandingtoken`, `token_blacklist_blacklistedtoken`).

---

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--|| USER_SETTINGS : "has one (1:1)"
    USERS ||--o{ CONVERSATIONS : "owns (1:N)"
    CONVERSATIONS ||--o{ MESSAGES : "contains (1:N)"
    USERS ||--o{ USAGE_RECORDS : "incurs (1:N)"
    CONVERSATIONS ||--o{ USAGE_RECORDS : "tracks (1:N, nullable)"
    MESSAGES ||--o{ USAGE_RECORDS : "generates (1:N, nullable)"

    USERS {
        uuid id PK
        varchar email UK
        varchar password
        varchar full_name
        varchar role
        varchar account_status
        int token_version
        boolean is_active
        boolean is_staff
        boolean is_superuser
        timestamptz email_verified_at
        timestamptz last_login
        timestamptz created_at
        timestamptz updated_at
    }

    USER_SETTINGS {
        uuid id PK
        uuid user_id FK,UK
        varchar preferred_model
        numeric temperature
        int max_tokens
        text system_prompt
        varchar theme
        boolean stream_responses
        timestamptz created_at
        timestamptz updated_at
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        varchar title
        varchar model
        text system_prompt_override
        boolean is_archived
        boolean is_pinned
        timestamptz last_message_at
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        int sequence_number
        varchar role
        text content
        varchar model
        varchar status
        jsonb metadata
        timestamptz created_at
        timestamptz updated_at
    }

    USAGE_RECORDS {
        uuid id PK
        uuid user_id FK
        uuid conversation_id FK
        uuid message_id FK
        varchar provider
        varchar model
        int input_tokens
        int output_tokens
        int total_tokens
        numeric estimated_cost_usd
        int latency_ms
        varchar status
        timestamptz created_at
    }
```

---

## 2. Table Specifications

### 2.1 `users` (`CustomUser` — `apps.users.models.CustomUser`)
Primary identity table shared conceptually with the Admin Panel. Uses email as `USERNAME_FIELD`.

| Column | PostgreSQL Type | Nullable | Default | Constraints & Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | `uuid4()` | Primary Key |
| `email` | `VARCHAR(255)` | NO | — | `UNIQUE`; normalized lowercase in manager/clean |
| `password` | `VARCHAR(128)` | NO | — | Django PBKDF2/Argon2 password hash |
| `full_name` | `VARCHAR(150)` | NO | `''` | Display name |
| `role` | `VARCHAR(20)` | NO | `'user'` | `CHECK (role IN ('user', 'admin', 'super_admin'))` |
| `account_status` | `VARCHAR(30)` | NO | `'active'` | `CHECK (account_status IN ('active', 'suspended', 'pending_verification', 'deactivated'))` |
| `token_version` | `INTEGER` | NO | `1` | Incremented on password change / admin revocation (`CHECK >= 1`) |
| `is_active` | `BOOLEAN` | NO | `TRUE` | Synced with `account_status == 'active'` for Django auth compatibility |
| `is_staff` | `BOOLEAN` | NO | `FALSE` | Django staff flag (`role IN ('admin', 'super_admin')`) |
| `is_superuser` | `BOOLEAN` | NO | `FALSE` | Django superuser flag |
| `email_verified_at` | `TIMESTAMPTZ` | YES | `NULL` | Timestamp of email verification |
| `last_login` | `TIMESTAMPTZ` | YES | `NULL` | Managed by Django auth |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-set on creation |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-updated on save |

**Indexes:**
- `UNIQUE (LOWER(email))` functional index (prevents duplicate emails differing only by case).
- `INDEX (account_status, role)` for Admin Panel filtering and status queries.

---

### 2.2 `user_settings` (`UserSettings` — `apps.users.models.UserSettings`)
1:1 personal defaults created automatically upon user registration.

| Column | PostgreSQL Type | Nullable | Default | Constraints & Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | `uuid4()` | Primary Key |
| `user_id` | `UUID` | NO | — | `UNIQUE`, FK -> `users.id`, **`ON DELETE CASCADE`** |
| `preferred_model` | `VARCHAR(100)` | NO | Default Claude model ID | Active default model |
| `temperature` | `NUMERIC(3, 2)` | NO | `0.70` | `CHECK (temperature >= 0.00 AND temperature <= 1.00)` |
| `max_tokens` | `INTEGER` | NO | `4096` | `CHECK (max_tokens >= 1 AND max_tokens <= 32768)` |
| `system_prompt` | `TEXT` | NO | `''` | Personal default system instruction |
| `theme` | `VARCHAR(15)` | NO | `'system'` | `CHECK (theme IN ('system', 'light', 'dark'))` |
| `stream_responses` | `BOOLEAN` | NO | `TRUE` | Enables/disables SSE streaming in UI |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-set on creation |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-updated on save |

---

### 2.3 `conversations` (`Conversation` — `apps.conversations.models.Conversation`)
Represents a user-owned chat thread.

| Column | PostgreSQL Type | Nullable | Default | Constraints & Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | `uuid4()` | Primary Key |
| `user_id` | `UUID` | NO | — | FK -> `users.id`, **`ON DELETE CASCADE`** |
| `title` | `VARCHAR(255)` | NO | `'New Chat'` | Auto-generated or user-renamed |
| `model` | `VARCHAR(100)` | NO | — | Model assigned to this conversation |
| `system_prompt_override` | `TEXT` | YES | `NULL` | Optional per-conversation system prompt |
| `is_archived` | `BOOLEAN` | NO | `FALSE` | Hides from primary sidebar when `TRUE` |
| `is_pinned` | `BOOLEAN` | NO | `FALSE` | Pins conversation to top of sidebar |
| `last_message_at` | `TIMESTAMPTZ` | YES | `NULL` | Updated whenever a message is added |
| `deleted_at` | `TIMESTAMPTZ` | YES | `NULL` | Supports soft-delete if confirmed (see Deletion Strategy) |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-set on creation |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-updated on save |

**Indexes:**
- `INDEX (user_id, is_archived, is_pinned DESC, last_message_at DESC)` — powers fast sidebar listing.
- `INDEX (user_id, deleted_at)` — filters active conversations efficiently.

---

### 2.4 `messages` (`Message` — `apps.messages.models.Message`)
Normalized, strictly ordered turns within a `Conversation`.

| Column | PostgreSQL Type | Nullable | Default | Constraints & Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | `uuid4()` | Primary Key |
| `conversation_id` | `UUID` | NO | — | FK -> `conversations.id`, **`ON DELETE CASCADE`** |
| `sequence_number` | `INTEGER` | NO | — | Monotonic per conversation (`CHECK (sequence_number >= 1)`) |
| `role` | `VARCHAR(20)` | NO | — | `CHECK (role IN ('user', 'assistant', 'system'))` |
| `content` | `TEXT` | NO | `''` | Message body (Markdown/plain text) |
| `model` | `VARCHAR(100)` | YES | `NULL` | Model that generated assistant message (`NULL` for user messages) |
| `status` | `VARCHAR(20)` | NO | `'completed'` | `CHECK (status IN ('pending', 'streaming', 'completed', 'failed', 'cancelled'))` |
| `metadata` | `JSONB` | NO | `'{}'` | Non-relational attributes (`stop_reason`, `error_code`, etc.) |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-set on creation |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-updated on save |

**Constraints & Indexes:**
- `UNIQUE (conversation_id, sequence_number)` — guarantees deterministic message ordering even when timestamps collide within the same millisecond.
- `INDEX (conversation_id, created_at)` — supports chronological inspection.

---

### 2.5 `usage_records` (`UsageRecord` — `apps.usage.models.UsageRecord`)
Immutable, append-only AI usage and cost ledger used by both personal usage summaries and the Admin Panel.

| Column | PostgreSQL Type | Nullable | Default | Constraints & Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | `uuid4()` | Primary Key |
| `user_id` | `UUID` | NO | — | FK -> `users.id`, **`ON DELETE PROTECT`** (prevents losing audit/billing history) |
| `conversation_id` | `UUID` | YES | `NULL` | FK -> `conversations.id`, **`ON DELETE SET NULL`** |
| `message_id` | `UUID` | YES | `NULL` | FK -> `messages.id`, **`ON DELETE SET NULL`** |
| `provider` | `VARCHAR(30)` | NO | — | `CHECK (provider IN ('anthropic', 'openai', 'gemini'))` |
| `model` | `VARCHAR(100)` | NO | — | Exact model ID invoked |
| `input_tokens` | `INTEGER` | NO | `0` | `CHECK (input_tokens >= 0)` |
| `output_tokens` | `INTEGER` | NO | `0` | `CHECK (output_tokens >= 0)` |
| `total_tokens` | `INTEGER` | NO | `0` | `CHECK (total_tokens >= 0 AND total_tokens = input_tokens + output_tokens)` |
| `estimated_cost_usd` | `NUMERIC(12, 6)` | NO | `0.000000` | Snapshot cost at invocation time (`CHECK >= 0`) |
| `latency_ms` | `INTEGER` | NO | `0` | End-to-end provider call duration (`CHECK >= 0`) |
| `status` | `VARCHAR(20)` | NO | `'success'` | `CHECK (status IN ('success', 'error', 'cancelled'))` |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Auto-set on creation |

**Indexes:**
- `INDEX (user_id, created_at DESC)` — powers user usage summary and Admin per-user analytics.
- `INDEX (provider, model, created_at DESC)` — powers Admin platform-wide cost/model breakdowns.
- `INDEX (created_at DESC)` — powers time-windowed Admin aggregations.

---

## 3. Foreign Key & Deletion Behavior Summary

| Relationship | `ON DELETE` Behavior | Architectural Rationale |
| :--- | :--- | :--- |
| `UserSettings.user` -> `CustomUser` | `CASCADE` | Settings have no meaning without the user account. |
| `Conversation.user` -> `CustomUser` | `CASCADE` | Owned conversation history belongs to the user. |
| `Message.conversation` -> `Conversation` | `CASCADE` | Messages belong strictly to their parent conversation. |
| `UsageRecord.user` -> `CustomUser` | `PROTECT` (Django) / `RESTRICT` (SQL) | Users should be **deactivated** (`account_status = 'deactivated'`) rather than hard-deleted so financial/token audit records remain intact. |
| `UsageRecord.conversation` -> `Conversation` | `SET NULL` | Deleting a conversation removes chat content without erasing billing/usage telemetry. |
| `UsageRecord.message` -> `Message` | `SET NULL` | Same audit preservation guarantee if a message or conversation is removed. |

---

## 4. Normalization & Data Integrity Notes

- **3NF Compliance:** Provider pricing and model metadata are **not** duplicated into `Conversation` or `Message`; only `UsageRecord` stores a point-in-time `estimated_cost_usd` snapshot because historical pricing changes must never retroactively alter past billing records.
- **No Unnecessary Tables:** Prompt templates, folders, file attachments, or multi-workspace billing tables are intentionally excluded from Phase 1–2.
- **Concurrency Safety:** Generating `Message.sequence_number` must acquire a row-level lock (`SELECT ... FOR UPDATE` on the parent `Conversation`) inside a transaction to prevent race conditions when concurrent requests hit the same conversation.
