# API Documentation — Lumo User-Facing API (`/api/v1/`)

**Base URL:** `/api/v1/`  
**Content-Type:** `application/json` (except SSE streaming responses: `text/event-stream`)  
**Authentication:** HttpOnly JWT Cookies (`lumo_access_token` / `lumo_refresh_token`) with CSRF protection (`X-CSRFToken`) unless marked **Public**.

> **Scope Note:** This specification covers **only** user-facing endpoints. Admin endpoints (`/api/admin/v1/*`) are specified and implemented by the Admin Team.

---

## 1. Standard Response Envelope

### 1.1 Success Response
```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "request_id": "req_01J..."
  }
}
```
Paginated list responses include pagination metadata inside `meta`:
```json
{
  "success": true,
  "data": [ ... ],
  "meta": {
    "request_id": "req_01J...",
    "pagination": {
      "count": 42,
      "next": "/api/v1/conversations/?page=2",
      "previous": null,
      "page": 1,
      "page_size": 20,
      "total_pages": 3
    }
  }
}
```

### 1.2 Error Response
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable error summary.",
    "details": {
      "email": ["Enter a valid email address."]
    },
    "request_id": "req_01J..."
  }
}
```

### 1.3 Standard Error Codes

| HTTP Status | Error Code | Meaning |
| :--- | :--- | :--- |
| `400` | `VALIDATION_ERROR` | Invalid payload or query parameters |
| `401` | `AUTHENTICATION_FAILED` | Missing, expired, or invalid JWT / credentials |
| `403` | `ACCOUNT_SUSPENDED` | User account has `account_status = 'suspended'` |
| `403` | `ACCOUNT_DEACTIVATED` | User account has `account_status = 'deactivated'` |
| `403` | `ACCOUNT_PENDING_VERIFICATION` | Email verification required before access |
| `403` | `PERMISSION_DENIED` | User does not own the requested resource |
| `404` | `NOT_FOUND` | Resource does not exist (or is not owned by user) |
| `409` | `CONFLICT` | Duplicate email or invalid state transition |
| `429` | `RATE_LIMIT_EXCEEDED` | Request or upstream AI provider rate limit hit |
| `502` | `AI_PROVIDER_ERROR` | Upstream AI provider returned an error |
| `503` | `AI_PROVIDER_UNAVAILABLE` | Upstream AI provider timed out or unreachable |
| `500` | `INTERNAL_SERVER_ERROR` | Unexpected server failure (details redacted) |

---

## 2. Endpoints Overview

| Domain | Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- | :--- |
| **System** | `GET` | `/api/v1/health/` | Public | Service & DB readiness check |
| **Auth** | `GET` | `/api/v1/auth/csrf/` | Public | Set CSRF cookie and return CSRF token |
| **Auth** | `POST` | `/api/v1/auth/register/` | Public + CSRF | Register a new user and set HttpOnly auth cookies |
| **Auth** | `POST` | `/api/v1/auth/login/` | Public + CSRF | Authenticate with email & password; set HttpOnly cookies |
| **Auth** | `POST` | `/api/v1/auth/refresh/` | Cookie + CSRF | Rotate refresh cookie & issue new access cookie |
| **Auth** | `POST` | `/api/v1/auth/logout/` | Cookie + CSRF | Blacklist refresh cookie & clear auth cookies |
| **Auth** | `GET` | `/api/v1/auth/me/` | Cookie | Get currently authenticated active user |
| **Auth** | `POST` | `/api/v1/auth/password-reset/` | Public + CSRF | Request password reset email (non-enumerating) |
| **Auth** | `POST` | `/api/v1/auth/password-reset/confirm/` | Public + CSRF | Confirm reset token, set new password, bump `token_version` |
| **Auth** | `POST` | `/api/v1/auth/password/change/` | Cookie + CSRF | Change current password, bump `token_version`, rotate cookies |
| **Profile** | `GET` | `/api/v1/users/me/` | Cookie | Get authenticated user profile |
| **Profile** | `PATCH` | `/api/v1/users/me/` | Cookie + CSRF | Update permitted profile fields (`full_name`) |
| **Settings** | `GET` | `/api/v1/settings/` | Cookie | Retrieve current user's `UserSettings` |
| **Settings** | `PATCH` | `/api/v1/settings/` | Cookie + CSRF | Update preferred model, temperature, max tokens, stream flag, theme, system prompt |
| **Models** | `GET` | `/api/v1/models/` | Cookie | List available AI models & capabilities from `ProviderRegistry` |
| **Conversations** | `GET` | `/api/v1/conversations/` | Cookie | List user's conversations (search, archived filter, pinned first, paginated) |
| **Conversations** | `POST` | `/api/v1/conversations/` | Cookie + CSRF | Create a new conversation |
| **Conversations** | `GET` | `/api/v1/conversations/{id}/` | Cookie | Get conversation details |
| **Conversations** | `PATCH` | `/api/v1/conversations/{id}/` | Cookie + CSRF | Rename, pin/unpin, archive/unarchive, or update model/prompt |
| **Conversations** | `DELETE` | `/api/v1/conversations/{id}/` | Cookie + CSRF | Permanently delete conversation (`CASCADE` messages, `SET NULL` usage) |
| **Messages** | `GET` | `/api/v1/conversations/{id}/messages/` | Cookie | List ordered messages in a conversation (paginated, default `page_size=50`) |
| **Messages** | `POST` | `/api/v1/conversations/{id}/messages/` | Cookie + CSRF | Send user message & receive complete assistant response (non-streaming) |
| **Messages** | `POST` | `/api/v1/conversations/{id}/messages/stream/` | Cookie + CSRF | Send user message & stream assistant response via SSE |
| **Messages** | `POST` | `/api/v1/conversations/{id}/messages/regenerate/` | Cookie + CSRF | Regenerate assistant response via SSE |
| **Messages** | `POST` | `/api/v1/conversations/{id}/messages/{message_id}/edit/` | Cookie + CSRF | Edit user message, truncate subsequent turns, and stream new response via SSE |
| **Usage** | `GET` | `/api/v1/usage/summary/` | Cookie | Retrieve authenticated user's token & cost summary (`period=7d\|30d\|all`) |

---

## 3. Detailed Endpoint Contracts

### 3.1 Authentication

#### `POST /api/v1/auth/register/`
**Request:**
```json
{
  "email": "user@example.com",
  "password": "StrongPassword123!",
  "full_name": "Alex Rivera"
}
```
**Response (`201 Created`):**
Sets `HttpOnly` `lumo_access_token` and `lumo_refresh_token` cookies and returns user profile JSON:
```json
{
  "success": true,
  "data": {
    "user": {
      "id": "b1a7e2c0-...",
      "email": "user@example.com",
      "full_name": "Alex Rivera",
      "role": "user",
      "account_status": "active",
      "created_at": "2026-12-17T10:00:00Z"
    }
  },
  "meta": { "request_id": "req_01J..." }
}
```

#### `POST /api/v1/auth/login/`
**Request:**
```json
{
  "email": "user@example.com",
  "password": "StrongPassword123!"
}
```
**Behavior:** Validates credentials AND checks `account_status == 'active'`. Returns `403` with `ACCOUNT_SUSPENDED` / `ACCOUNT_DEACTIVATED` if blocked.

---

### 3.2 User Profile & Settings

#### `GET /api/v1/settings/` & `PATCH /api/v1/settings/`
**`PATCH` Request (partial update):**
```json
{
  "preferred_model": "claude-sonnet-4-...",
  "temperature": 0.5,
  "max_tokens": 4096,
  "system_prompt": "Be concise and cite edge cases.",
  "theme": "dark",
  "stream_responses": true
}
```
**Validation:**
- `preferred_model` must exist and be active in `ProviderRegistry`.
- `temperature`: `0.00` to `1.00`.
- `max_tokens`: `1` to model maximum output limit.

---

### 3.3 Conversations

#### `GET /api/v1/conversations/`
**Query Parameters:**
- `search` (string): case-insensitive match on `title`
- `archived` (`false` | `true` | `all`, default `false`)
- `page` (int, default `1`), `page_size` (int, default `20`, max `100`)

**Ordering:** `is_pinned DESC`, `last_message_at DESC NULLS LAST`, `created_at DESC`.  
**Response:** Paginated envelope with `meta.pagination` (`count`, `next`, `previous`, `page`, `page_size`, `total_pages`).

#### `POST /api/v1/conversations/`
**Request (all fields optional; defaults pulled from `UserSettings`):**
```json
{
  "title": "PostgreSQL Indexing Strategy",
  "model": "claude-sonnet-4-...",
  "system_prompt_override": null
}
```

---

### 3.4 Messages & AI Streaming

#### `GET /api/v1/conversations/{id}/messages/`
**Query Parameters:** `page`, `page_size` (default `50`, ordered by `sequence_number ASC`).

#### `POST /api/v1/conversations/{id}/messages/` (Non-Streaming)
**Request:**
```json
{
  "content": "Explain B-tree vs GIN indexes in PostgreSQL."
}
```
**Response (`201 Created`):**
```json
{
  "success": true,
  "data": {
    "user_message": {
      "id": "...",
      "role": "user",
      "content": "Explain B-tree vs GIN indexes in PostgreSQL.",
      "sequence_number": 1,
      "status": "completed",
      "created_at": "2026-12-17T10:15:00Z"
    },
    "assistant_message": {
      "id": "...",
      "role": "assistant",
      "content": "...",
      "model": "claude-sonnet-4-...",
      "sequence_number": 2,
      "status": "completed",
      "created_at": "2026-12-17T10:15:02Z"
    },
    "usage": {
      "input_tokens": 124,
      "output_tokens": 410,
      "total_tokens": 534
    }
  },
  "meta": { "request_id": "req_01J..." }
}
```

#### `POST /api/v1/conversations/{id}/messages/stream/` (SSE Streaming)
**Request:** Same JSON payload as non-streaming `{ "content": "..." }`.  
**Response Headers:**
- `Content-Type: text/event-stream`
- `Cache-Control: no-cache`
- `X-Accel-Buffering: no`

**SSE Event Stream Protocol:**
```text
event: message.start
data: {"user_message_id":"...","assistant_message_id":"...","model":"claude-sonnet-4-...","sequence_number":2}

event: message.delta
data: {"delta":"B-tree indexes "}

event: message.delta
data: {"delta":"are best suited for..."}

event: message.completed
data: {"assistant_message_id":"...","status":"completed","stop_reason":"end_turn","usage":{"input_tokens":124,"output_tokens":410,"total_tokens":534}}
```
On upstream failure mid-stream:
```text
event: error
data: {"code":"AI_PROVIDER_UNAVAILABLE","message":"The AI service was interrupted. Please retry.","assistant_message_id":"..."}
```

---

### 3.5 Personal Usage Summary

#### `GET /api/v1/usage/summary/`
**Query Parameters:** `period` (`7d` | `30d` | `all`, default `30d`).  
**Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "period": "30d",
    "total_requests": 48,
    "total_input_tokens": 18240,
    "total_output_tokens": 31020,
    "total_tokens": 49260,
    "estimated_cost_usd": "0.520020",
    "by_model": [
      {
        "provider": "anthropic",
        "model": "claude-sonnet-4-...",
        "requests": 48,
        "total_tokens": 49260
      }
    ]
  },
  "meta": { "request_id": "req_01J..." }
}
```
