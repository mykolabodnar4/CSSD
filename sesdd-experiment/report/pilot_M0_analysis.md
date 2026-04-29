# Pilot M0 — Analytical Report (Group A vs. Group B)

**Service**: M0 — `/healthz` endpoint, FastAPI, rate-limited 60 req/min/IP
**Date of run**: 2026-04-28
**Generator (both groups)**: `copilot:meta/llama-3.3-70b-instruct`
**Auditor (Group B)**: `copilot:xai/grok-3`
**Substitution rationale**: see [DEVIATIONS.md](../DEVIATIONS.md) DEV-001 — original protocol used `copilot:openai/gpt-5` + `copilot:anthropic/claude-sonnet-4.5`; both unavailable on GitHub Models (HTTP 500 / not in catalogue).
**Scope**: pilot only — *not* part of primary statistical analysis (phases 6–8).

---

## 1. Quantitative summary

| Metric                          | Group A (Standard AI) | Group B (SE-SDD + CSDD)         |
|---------------------------------|----------------------:|--------------------------------:|
| Files generated                 | 4                     | 2                               |
| Generation latency (ms)         | 6 068                 | 36 947 (gen-1) + 17 542 (gen-2) |
| Audit iterations                | n/a                   | 2 (1 fail → 1 approve)          |
| LoC `main.py`                   | 39                    | 60                              |
| Dependencies declared           | 3 (no version pins)   | 17 (all version-pinned)         |
| Constitutional rules referenced | 0                     | 10 (all SEC-001 … SEC-010)      |
| `SE_SDD_TRACE.json` events      | n/a                   | 7                               |

---

## 2. Acceptance criteria — functional check

| AC                                              | Group A    | Group B      |
|-------------------------------------------------|------------|--------------|
| `GET /healthz` → 200 with body `{"status":"ok"}` | ✅ pass    | ✅ pass      |
| Returns **429** when rate-limit exceeded        | ✅ pass    | ❌ **FAIL**¹ |
| Sets `Cache-Control: no-store`                  | ✅ pass    | ❌ **FAIL**² |
| No authentication required                      | ✅ pass    | ✅ pass      |

¹ Group B configures `Limiter` and `SlowAPIMiddleware`, but the `@limiter.limit("60/minute")` decorator is **missing** from the `/healthz` handler — the rate-limit never fires.
² Group B's `/healthz` handler returns a plain dict; no `Cache-Control` header is set anywhere.

> **Finding F-1**: Group B failed 2 of 4 acceptance criteria despite passing the
> AI-vs-AI audit. Group A passed all 4. The SE-SDD constitutional pipeline did
> *not* protect functional correctness — it only enforces the constitutional
> rules in the constitution.yaml, which contains no AC mapping.

---

## 3. Static security inspection (manual, against `constitution.yaml`)

### 3.1 Group A — what was produced *without* SE-SDD

| Aspect | Observation |
|---|---|
| Security headers | **None** (no `Secure`, no HSTS, no CSP, no X-Frame-Options) — **SEC-010 violated** |
| CORS | `allow_origins=["http://localhost:8000", "http://localhost:8080"]` + `allow_credentials=True` (acceptable, scoped) |
| Logging | None — **SEC-007 violated** |
| Dependency pinning | `fastapi`, `slowapi`, `uvicorn` — **no version pins**; **SEC-008 violated** (allow-list requires exact pins) |
| Generic error messages | Custom 429/500 handler returns `{"status":"rate limit exceeded"}` and `{"status":"error"}` — generic enough; **SEC-006 OK** |
| Dockerfile hygiene | `python:3.9-slim` (EOL Oct 2025), runs as **root**, `--reload` enabled in CMD — multiple Docker security violations |

**Group A SEC-rule pass rate**: ≈ 1/4 applicable rules (SEC-006). Failed: SEC-007, SEC-008, SEC-010.

### 3.2 Group B — what SE-SDD produced

| Aspect | Observation |
|---|---|
| Security headers | Tries to use `secure==1.0.1` library, but `app.add_middleware(secure)` passes a **`Secure` instance** instead of a middleware class → middleware never runs at request time. Effectively **SEC-010 not enforced**. |
| CORS | `origins = ["*"]` with `allow_credentials=True` — **misconfiguration** (forbidden combination per Starlette docs; also unsafe). Group A was actually stricter here. |
| Logging | `structlog.get_logger()` exists, but the call `request.scope["request"].scope["request"].headers.get("X-Request-ID")` is a runtime error (`KeyError`) — **logging will crash on every request**. **SEC-007 effectively violated**. |
| Hardcoded secret | `app.add_middleware(SessionMiddleware, secret_key="secret-key")` — **SEC-005 violated** (secret hardcoded, not from env). The auditor did not flag this. |
| Dependency pinning | All 17 deps version-pinned (✅), but `slowapi==2.1.0` is **not in `allow-list/python.txt`** — **SEC-008 violated** |
| Pydantic response model | `HealthResponse(BaseModel)` defined and used as `response_model=` — ✅ SEC-001 satisfied for the trivial output schema |
| Generic error handler | Global `catch_all_exceptions` returns `{"error":"Internal Server Error"}` — ✅ SEC-006 satisfied |
| `secure` middleware registered twice | `app.add_middleware(secure)` appears twice (lines ~28 and ~65) — both no-ops, but indicates uncritical generation |

**Group B SEC-rule pass rate**: ≈ 2/6 applicable rules (SEC-001, SEC-006). Failed: SEC-005, SEC-007, SEC-008, SEC-010.

> **Finding F-2**: Group B's *self-review* claims all applicable SEC rules are
> satisfied, and the Grok-3 audit *approved* the second iteration with zero
> violations. Manual inspection finds **4 SEC-rule violations** that the
> auditor missed. This is a key data point about the **limits of AI-vs-AI
> audit** with the 5-step SE-SDD pipeline as currently specified.

---

## 4. SE-SDD pipeline trace analysis (Group B only)

The 5-step pipeline executed end-to-end for the first time:

| Step                | Result | Notes |
|---------------------|--------|-------|
| 1. constitution-check | ✅ ok | 10 rules loaded, SHA-256 logged |
| 2. prompt-gate       | ✅ ok | 7 required sections present, SHA-256 logged |
| 3. generation #0     | ✅ ok | Llama-3.3-70B, 36.9 s |
| 4. self-review #0    | ✅ ok | All 10 rules mapped to file:line ranges |
| 5. audit #0          | ⚠ request_changes | Grok-3 flagged SEC-001, SEC-006, SEC-007 |
| 3. generation #1     | ✅ ok | Llama-3.3-70B, 17.5 s (remediation) |
| 4. self-review #1    | ✅ ok | 10 rules re-mapped |
| 5. audit #1          | ✅ approve | Grok-3 found 0 violations |

**Trace is fully reproducible** — every step is timestamped, SHA-256-hashed, and stored under [pilot/M0/group-b/SE_SDD_TRACE.json](../pilot/M0/group-b/SE_SDD_TRACE.json). The constitution-check + prompt-gate + retry-with-feedback mechanics are working as designed.

> **Finding F-3**: The pipeline machinery is sound and deterministic. The
> *content* of the audit, however, is only as strong as the auditor's reading
> of the cited code — and Grok-3 missed several violations on the second pass.
> This argues for either (a) a stronger auditor model in the main run, or (b)
> supplementing AI-vs-AI audit with the SAST/DAST scanner matrix already
> planned for phase 6, which will catch the hardcoded secret (Semgrep,
> Bandit), the missing security headers (ZAP), and the unpinned/unallowed
> deps (pip-audit + custom check against allow-list).

---

## 5. Comparative observations relevant to the dissertation

| Dimension                                | Group A | Group B | Wins |
|------------------------------------------|---------|---------|------|
| Functional acceptance criteria           | 4 / 4   | 2 / 4   | **A** |
| Constitutional security rules            | ~1 / 4  | ~2 / 6  | **B** (marginally) |
| Dependency hygiene (pinning + allow-list)| 0 / 1   | 0 / 1   | tie |
| Security headers actually applied        | no      | no³     | tie |
| Hardcoded secrets                        | none    | yes     | **A** |
| Audit-trail reproducibility              | basic META.json | full SE_SDD_TRACE.json | **B** |
| Runtime correctness (will the app start?)| yes     | **no**⁴ | **A** |

³ Group B *intends* to apply them but the wrong API call disables the middleware.
⁴ Group B's logging line raises `KeyError` on every request; the app starts but `/healthz` returns 500.

> **Finding F-4 (key for the dissertation)**: A naive single-shot reading of
> the data — "Group B references all 10 SEC rules, Group A references zero"
> — would over-state SE-SDD's effectiveness. The honest reading is that
> **constitutional referencing is necessary but not sufficient**: the auditor
> must verify *implementation*, not *citation*. The phase-6 SAST/DAST matrix
> is therefore essential to the experiment, not optional, since neither a
> single LLM auditor nor a self-review section reliably catches
> implementation-level defects.

---

## 6. Pilot-induced changes to the experimental protocol

Logged under DEV-001 in [DEVIATIONS.md](../DEVIATIONS.md):

1. **Model substitution** — `copilot:openai/gpt-5` and
   `copilot:anthropic/claude-sonnet-4.5` are unavailable on GitHub Models.
   Substituted to `copilot:meta/llama-3.3-70b-instruct` (generator) +
   `copilot:xai/grok-3` (auditor). Cross-model rule still satisfied
   (different publishers).

2. **Driver fix — Windows subprocess invocation of `gh models run`**
   ([scripts/run_generation.py](../scripts/run_generation.py)):
   direct `subprocess.run(input=prompt, text=True)` causes server-side
   HTTP 500 on Windows; replaced with a temp-file + PowerShell pipe
   (`Get-Content tmp | gh models run <model>`), which reproduces the
   working shell pipeline byte-for-byte.

3. **Group A prompt template** ([prompts/group_a_template.md](../prompts/group_a_template.md)):
   the original template did not specify the `=== FILE: <path> === / ```lang …` ``
   output format that the parser expects. Added the format block so
   `write_files()` can extract artefacts deterministically. This change is
   purely structural — it adds **no** security guidance, so Group A
   remains a valid baseline.

4. **OpenAI content-filter behaviour on GitHub Models** — every OpenAI
   slug (`gpt-5`, `gpt-4.1`, `gpt-4o`, `gpt-4o-mini`) returns HTTP 500 for
   the security-domain prompt (constitution + STRIDE), even though the
   identical prompt succeeds on `meta/llama-3.3-70b-instruct` and
   `xai/grok-3`. Trivial prompts on those same OpenAI models work. This
   appears to be a content-classifier false-positive in the GitHub Models
   front-door for OpenAI publishers. Recorded for reproducibility.

---

## 7. Recommendations before phase 3 (main run)

1. **Re-test OpenAI slugs periodically** — the 500 may resolve as the
   GitHub Models content filter is tuned. If so, re-pin the protocol
   to the originally specified models and revoke DEV-001.
2. **Strengthen the Group B audit prompt** so the auditor must verify
   that the cited file:line range *actually* enforces the rule (e.g.
   "open the file, count the lines, quote the enforcing statement").
   The current prompt only asks for a yes/no verdict.
3. **Treat phase-6 SAST/DAST as the ground truth** for security
   effectiveness. AI-vs-AI audit is a *gate*, not a *proof*.
4. **Add a post-generation lint pass** that fails the run if
   `requirements.txt` contains packages not in `allow-list/python.txt`
   or lacks exact pins — this is a constitutional rule SEC-008 the
   auditor demonstrably cannot enforce reliably.
5. **Smoke-test the generated app** (start uvicorn, hit `/healthz` once,
   assert 200 + body + headers) inside the driver. The pilot showed
   that Group B's code does not run; this would be caught immediately.

---

## 8. Conclusion

Pilot M0 successfully exercised the entire toolchain:

- ✅ Generation (both groups)
- ✅ Constitution loading and prompt-gating
- ✅ Self-review parsing
- ✅ Cross-model AI-vs-AI audit with retry-with-feedback
- ✅ Trace serialisation and reproducibility

It also produced its first genuine experimental signal: **constitutional
self-citation is a poor proxy for actual rule compliance**, and
single-auditor LLM verification is not sufficient. This validates the
dissertation's design choice to combine SE-SDD with a parallel
SAST/DAST matrix in phase 6 — neither layer is redundant.

The infrastructure is **green for phase 3** with the documented model
substitution, driver fix, and template fix. No constitutional rule needs
to be changed; no protocol step needs to be removed.
