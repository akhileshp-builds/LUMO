# Security Architecture — Lumo AI Chat Platform

## 1. Authentication & Session Security

- **Password Storage:** Django's `PBKDF2PasswordHasher` (or `Argon2PasswordHasher` if `argon2-cffi` is added) with strict password complexity validation (`MinimumLengthValidator`, `CommonPasswordValidator`, `NumericPasswordValidator`).
- **JWT Lifecycle (HttpOnly Cookie + CSRF):**
  - Short-lived **Access Token** (`15 minutes`) stored in an `HttpOnly`, `SameSite=Lax` cookie (`lumo_access_token`, scoped to `/api/v1/`)—never exposed in JSON payloads or `localStorage`.
  - **Refresh Token** (`7 days`) stored in an `HttpOnly`, `SameSite=Lax` cookie (`lumo_refresh_token`, scoped to `/api/v1/auth/`) with rotation (`ROTATE_REFRESH_TOKENS=True`) and blacklisting (`BLACKLIST_AFTER_ROTATION=True`).
  - **CSRF Enforcement:** All cookie-authenticated unsafe requests and auth mutation endpoints enforce Django CSRF validation (`X-CSRFToken` header paired with `csrftoken` cookie via `/api/v1/auth/csrf/`).
  - **Session Revocation via `token_version`:** `CustomUser.token_version` is embedded in JWT claims. Password resets or Admin suspension increment `token_version`, immediately invalidating existing tokens.
- **Email Normalization:** All emails are normalized (`strip().lower()`) prior to lookup and storage, backed by a case-insensitive unique index on `LOWER(email)`.

---

## 2. Authorization & Account Status Enforcement

Every protected `/api/v1/` endpoint enforces three layers of authorization:

1. **Authenticated Identity (`IsAuthenticated`):** Valid, non-expired JWT whose `token_version` matches the database record.
2. **Account Status Gate (`IsActiveAccount`):**
   - `active` -> Permitted.
   - `suspended` -> Rejected with `403 Forbidden` (`ACCOUNT_SUSPENDED`).
   - `deactivated` -> Rejected with `403 Forbidden` (`ACCOUNT_DEACTIVATED`).
   - `pending_verification` -> Rejected with `403 Forbidden` (`ACCOUNT_PENDING_VERIFICATION`).
3. **Strict Resource Ownership (`IsOwner` / Queryset Scoping):**
   - All `Conversation`, `Message`, `UserSettings`, and `UsageRecord` queries are scoped strictly to `request.user` (`Conversation.objects.filter(user=request.user)`).
   - Accessing another user's UUID returns `404 Not Found` (preventing ID enumeration) or `403 Forbidden` per endpoint policy.
4. **Role Isolation:**
   - User-facing endpoints **never** accept `role` or `account_status` in registration or profile update serializers (prevents privilege escalation).
   - Admin endpoints reside outside this codebase under `/api/admin/v1/` and require `role IN ('admin', 'super_admin')`.

---

## 3. Secrets & Configuration Management

- **Zero Secrets in Repository:** `.env` files are strictly gitignored; only `.env.example` templates with placeholder keys are committed.
- **AI Provider Keys:** `GEMINI_API_KEY`, `GEMINI_FALLBACK_API_KEYS`, and `ANTHROPIC_API_KEY` (and future OpenAI keys) exist **only** on the backend server environment and are never exposed to the frontend bundle or logged in exception traces.
- **Production Django Hardening (`config/settings/production.py`):**
  - `DEBUG = False`
  - Explicit `ALLOWED_HOSTS` and strict `CORS_ALLOWED_ORIGINS`
  - `SECURE_SSL_REDIRECT = True`, `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`
  - `SECURE_HSTS_SECONDS` enabled

---

## 4. API & AI Security Controls

- **Rate Limiting & Abuse Guardrails:**
  - DRF `ScopedRateThrottle` & `UserRateThrottle` on auth (`auth_sensitive`, `password_reset`) and AI generation (`chat_generation`) endpoints.
  - Configurable 24-hour per-user request & token caps (`CHAT_DAILY_MAX_REQUESTS`, `CHAT_DAILY_MAX_TOKENS`) enforced via `enforce_daily_usage_quota` before invoking Claude.
- **Input Validation, Size Caps & Bounds:**
  - `DATA_UPLOAD_MAX_MEMORY_SIZE = 1048576` (1 MB) caps incoming JSON payloads.
  - NUL bytes (`\x00`) are stripped from user prompts, titles, profile names, and system prompts.
  - `temperature` (`0.00–1.00`) and `max_tokens` (clamped to the active model's `max_output_tokens`) are strictly bounded.
- **Prompt Injection & Residual Risk:**
  - User content is strictly isolated in the `user` message role, never concatenated into the top-level `system` parameter.
  - *Residual Risk:* Prompt injection is inherent to LLM interactions and cannot be completely eliminated; system prompts must never contain server secrets, and model outputs must always be treated as untrusted text (sanitized via `react-markdown` + `rehype-sanitize`).
- **Sensitive Data Redaction:**
  - `SensitiveDataFilter` scrubs Anthropic keys (`sk-ant-...`), Google/Gemini keys (`AIza...`, `AQ....`), Bearer tokens, and auth cookies from logs.
- **Error Sanitization:**
  - Upstream Anthropic SDK exceptions (which may contain request headers or internal URLs) are caught inside `apps/ai_providers/` and mapped to sanitized `AIProviderError` responses. Internal stack traces are logged server-side with `request_id` and never returned to clients.

---

## 5. Auditability & Data Retention

- `usage_records` are append-only and protected (`ON DELETE PROTECT` on `user_id`) so token consumption and cost records cannot be wiped by deleting conversations or accounts.
- Sensitive fields (`password`, `Authorization` headers, API keys) must be scrubbed by structured logging filters.
