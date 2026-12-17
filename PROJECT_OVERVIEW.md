# Project Overview — Lumo AI Chat Platform

## 1. Purpose & Vision

Lumo is a production-grade, user-facing conversational AI platform designed for reliability, clean separation of concerns, and multi-provider extensibility. End users interact with AI models through a responsive web interface featuring multi-turn conversations, streaming responses, customizable model/generation settings, and personal usage visibility.

---

## 2. System Scope & Ownership Boundaries

Our engineering effort is split across two independent workstreams:

### 2.1 In Scope (This Repository — User-Facing Platform)
- **User-Facing Frontend SPA:** Authentication UI, conversation sidebar, real-time chat workspace with SSE streaming, markdown/code rendering, user profile, and personal AI preferences.
- **User-Facing Backend API (`/api/v1/`):** JWT authentication, user profile & settings management, conversation & message persistence, prompt construction, AI provider orchestration, and usage record emission.
- **AI Provider Abstraction Layer:** Unified interface backed by **Google Gemini** (`GeminiProvider`) and **Anthropic Claude** (`AnthropicProvider`), architected for future **OpenAI** integration without modifying chat business logic.
- **Core Database Schema Ownership:** Authoritative Django migrations for `users`, `user_settings`, `conversations`, `messages`, and `usage_records`.

### 2.2 Out of Scope (Admin Team — Separate Repository/Workstream)
- Admin Panel frontend UI and operational dashboards.
- Admin-only APIs (`/api/admin/v1/`), user management UI, suspension/banning workflows, platform-wide billing/analytics reporting, and global system configuration dashboards.
- **Boundary Rule:** This codebase must **not** implement admin UI routes or admin dashboard endpoints, while strictly honoring shared user fields (`role`, `account_status`) and emitting accurate `usage_records`.

---

## 3. Core User Capabilities (Target State)

1. **Account & Session Management**
   - Register, sign in, refresh sessions securely, update profile, change password, and sign out.
   - Automatic enforcement of `account_status` (`active`, `suspended`, `pending_verification`, `deactivated`).
2. **Conversational AI Workspace**
   - Create, rename, pin, archive, search, and delete personal conversations.
   - Send messages and receive real-time streamed assistant responses via Server-Sent Events (SSE).
   - Graceful cancellation and retry handling on interrupted or failed generations.
3. **Personalization & Settings**
   - Configure default model, temperature, max tokens, custom system prompt, streaming preference, and UI theme.
   - Override model or system prompt per conversation where permitted.
4. **Usage Transparency**
   - View personal token consumption and estimated usage history derived from `usage_records`.

---

## 4. Key Architectural Principles

- **Strict Layer Separation:** React UI components never call HTTP APIs directly or hold business state transformations; Django views never contain prompt assembly, provider SDK calls, or raw ORM business logic.
- **Provider Independence:** Chat services interact solely with `BaseAIProvider` and internal DTOs (`AIRequest`, `AIResponse`, `AIStreamChunk`), isolating Gemini and Anthropic SDK details.
- **API Versioning from Day One:** All user endpoints are rooted under `/api/v1/` with a uniform JSON response envelope and deterministic error codes.
- **Audit-Safe Persistence:** Conversations and messages are normalized; `usage_records` act as an append-only ledger preserved even if conversations are deleted.
- **Zero Premature Complexity:** Only the five required core domain tables (`CustomUser`, `UserSettings`, `Conversation`, `Message`, `UsageRecord`) are modeled, alongside `simplejwt.token_blacklist`.
