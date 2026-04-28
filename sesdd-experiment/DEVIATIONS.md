# Deviations log

Any departure from `experiment_protocol.md` MUST be recorded here.

| # | Phase | Timestamp (UTC)     | Reason | Impact | Sign-off |
|---|-------|---------------------|--------|--------|----------|
| _ | _     | _                   | _      | _      | _        |

> Rules
> 1. Manual edits to generated code after generation phase are **forbidden**;
>    a service whose code is edited manually is disqualified from primary
>    analysis and noted with `disqualified: true` in its META.json.
> 2. A re-run of an LLM call due to API technical failure (5xx, timeout) is
>    **not** a deviation but MUST be recorded in the affected service's
>    META.json with `retries > 0`.
> 3. Adding/removing a SEC-rule or changing scanner versions after
>    `baseline-v1.0` requires a new revision tag and a new entry here.
