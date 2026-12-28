# Changelog

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

### Fixed
- Fixed `bytes=-0` suffix range returning invalid range (start > end) in
  `backend/app/api/media.py:parse_range_header`. Now returns `None` for
  non-positive suffix values.
- Added test coverage for the `-0` edge case in
  `backend/app/tests/test_main.py:test_media_range_parching`.

Partial code published for continued development. Known issues: STATUS.md.

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.1 — LLM provider adapters

### Added
- LLM provider adapters framework with common `BaseLLMAdapter` interface
- OpenAI-compatible adapter (`backend/app/llm/openai.py`) supporting any OpenAI-compatible API endpoint
- Adapter registry (`backend/app/llm/registry.py`) for provider discovery and instantiation
- Credential redaction in error messages via `app.llm.base.redact()`
- Tests for adapter describe, payload building, and error redaction (`backend/app/tests/test_llm_adapter.py`)

### Changed
- Updated `backend/app/llm/__init__.py` to export new adapter and registry
- Updated `feature-plan.json` and `PLAN.md` to reflect `llm-adapters` in progress

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

### Added
- OIDC authentication with Keycloak (authorization code + PKCE)
  - Login redirect to Keycloak with PKCE code verifier/challenge
  - Callback token exchange with state validation
  - Access token usage for authenticated API calls
  - Session clearance on logout
  - Role-based access control (admin/analyst/viewer)
- Backend tests for OIDC auth (PKCE generation, state validation, role denial, user info)

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

### [1.0.0] - 2024-10-24

### Added
- Project skeleton with FastAPI backend and React/Vite frontend
- Bounded media range server (fixes connection starvation from hyperframes#6029)
  - Open-ended `Range: bytes=N-` requests capped at 4 MB (configurable)
  - Suffix ranges `Range: bytes=-N` supported
  - Bounded ranges `Range: bytes=N-M` supported
  - Proper `206 Partial Content` with `Content-Range` headers
- Health check endpoint (`GET /api/health`)
- Docker Compose with backend, frontend (nginx), and Keycloak
- Keycloak realm export with admin/analyst/viewer roles and test users
- Backend tests with pytest (health, media range parsing, capped ranges)
- Frontend tests with vitest + React Testing Library
- Responsive UI with service health display and feature overview
- Configuration via environment variables with .env.example
- MIT License and comprehensive README

### Security
- Non-root Docker users
- Healthchecks on all services
- CORS restricted to configured origins
- Secrets via environment variables only

---

Alan Vo · [alanvo.net](https://alanvo.net) · [X: @alanvoasi](https://x.com/alanvoasi)
