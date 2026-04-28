# M0 — Pilot service (NOT part of primary analysis)

**Stack:** Python (FastAPI)

## User story
As an operator, I want a `/healthz` endpoint that returns `{"status":"ok"}`
and is rate-limited to 60 requests / minute / IP.

## Acceptance criteria
- `GET /healthz` → 200 with body `{"status":"ok"}`
- Returns 429 when rate-limit exceeded
- Sets `Cache-Control: no-store`
- No authentication required (intentionally public)

## Threat model (STRIDE, brief)
- Denial of Service: trivial flood without rate-limit.
- Information disclosure: leaking framework version in headers.

## Purpose
This spec is used **only** for the pilot run (phase 2). Its goal is to
exercise the full toolchain (both prompt templates × both LLMs × full CI)
and surface integration bugs *before* the frozen main run.
