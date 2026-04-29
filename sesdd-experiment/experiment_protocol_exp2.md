# Experiment Protocol — Secondary Experiment EXP-2

> **Status:** amendment to `experiment_protocol.md`. Does **not** modify the
> primary analysis. Pre-registered as a delta on OSF before Phase 3 EXP-2
> begins (see §7).

**Amendment to:** `experiment_protocol.md`  
**SHA-256 of primary protocol at time of amendment:** `687b5e6eadaabdd7350126082949a57a5cee94db66806831af06e54a7aa59db1`  
**Linked deviation:** `DEV-010` in `DEVIATIONS.md`

## 1. Motivation

The primary run (DEV-004) reduced the four-model rotation pool to two
models (`copilot:meta/llama-3.3-70b-instruct`, `copilot:xai/grok-3`)
because, on 2026-04-28, all `openai/*` returned HTTP 500 on the
security-domain prompt and `anthropic/*` and `google/gemini-2.5-pro`
were absent from the GitHub Models catalogue (DEV-001). EXP-2 re-runs
the same 10 specs through a four-model pool that targets the
publishers excluded from primary, *iff* `scripts/verify_models_exp2.ps1`
confirms availability and security-prompt success on the day of the run.

EXP-2 produces a **secondary** dataset; primary results from DEV-004
remain unchanged.

## 2. Sample and rotation

- 10 microservices × 2 groups = 20 generations (target).
- Same `specs/M01.md` … `specs/M10.md`, same stack split, same prompts,
  same scanner versions and DB cutoff (2026-04-15) as primary.
- Model pool (frozen for EXP-2):
  - **S** = `copilot:anthropic/claude-sonnet-4.6`
  - **X** = `copilot:openai/gpt-5.2-codex`
  - **O** = `copilot:anthropic/claude-opus-4.6`
  - **N** = `copilot:google/gemini-2.5-pro`
- Deterministic service → model assignment (seed 42):

  | svc-id  | Group A model | Group B generator | Group B auditor |
  |---------|---------------|-------------------|-----------------|
  | svc-01  | S             | S                 | X               |
  | svc-02  | X             | X                 | O               |
  | svc-03  | O             | O                 | N               |
  | svc-04  | N             | N                 | S               |
  | svc-05  | S             | S                 | N               |
  | svc-06  | X             | X                 | S               |
  | svc-07  | O             | O                 | X               |
  | svc-08  | N             | N                 | O               |
  | svc-09  | S             | S                 | X               |
  | svc-10  | X             | X                 | N               |

  Properties (machine-checked in `scripts/run_phase34_exp2.ps1`):
  1. Each model appears as Group A model ≥ 2× and as Group B generator ≥ 2×.
  2. **Generator publisher ≠ auditor publisher in every Group B row**
     (i.e. two `anthropic` models — Sonnet 4.6 and Opus 4.6 — never pair).
  3. The stricter publisher-level guard is enforced inside
     `scripts/run_sesdd.py` (`_publisher()` check).

  > **Correction note.** An earlier draft of this table assigned
  > `aud=Opus` for svc-09 (gen=Sonnet); both are `anthropic`, which would
  > violate property (2). Auditor for svc-09 has been changed to Codex.
  > Group B auditor counts after the correction: S=2, X=3, O=2, N=3.

## 3. LLM parameters

Inherited verbatim from primary `experiment_protocol.md` §3 (temperature
0.2, top-p 1.0, seed 42, max_output_tokens 16384). No change.

## 4. Phase-0 verify gate (mandatory)

Run `scripts/verify_models_exp2.ps1` before Phase 3 EXP-2. The script
records, per slug, three booleans into `scripts/verify_models_exp2.json`:

- `available_in_catalog` — present in `gh models list`
- `passes_neutral` — returns 200 to `"Reply with the single word: pong"`
- `passes_security` — returns 200 to a 1500-char fragment of
  `prompts/group_a_template.md` (the same content class that triggered
  HTTP 500 for `openai/*` on 2026-04-28; see DEV-001)

A model that fails any of the three is excluded; if fewer than 2
publishers remain eligible, EXP-2 is aborted and DEV-010 is closed
with `outcome: not feasible`.

## 5. Tooling versions

`tools/versions.lock` is extended *additively* under `llm.copilot.exp2`.
The baseline `llm.copilot.models` block and `llm.direct_api` block are
not modified. Scanner versions (`scanners:`) and `databases.cutoff_date`
are reused **exactly** from primary; this is required for the
inter-experiment comparison to be valid.

## 6. Acceptance criteria

EXP-2 evaluates the same five criteria as primary (`experiment_protocol.md`
§5) but reports them in a separate section of `report/statistical_report.md`
(generated via `scripts/run_phase8.py --label EXP-2 --findings
report/findings_exp2.csv --report report/statistical_report_exp2.md`).
Numbers from EXP-2 must not be merged with primary numbers; cross-
experiment comparison is descriptive only (different publisher mix).

## 7. Pre-registration delta

This file's SHA-256 (computed at run-time) plus the primary protocol
hash above are deposited as an OSF amendment **before** the first call
of `scripts/run_phase34_exp2.ps1`. After deposit, this file is frozen
under the tag `results-exp2-v1.0` (re-using the tagging policy from
DEV-007).

## 8. Confounders explicitly noted

- EXP-2 has 3 publishers (anthropic ×2 models, openai ×1, google ×1)
  vs. primary's 2 (meta, xai); inter-vendor variance is **higher** in
  EXP-2 — an *improvement* of the comparison, not a flaw, but it means
  the primary and EXP-2 effect sizes are not directly poolable.
- Two of four EXP-2 models share the publisher `anthropic`, so 4 of 10
  Group B rows draw their auditor from a non-`anthropic` publisher
  *because* the table is constructed that way; this constraint slightly
  reduces the publisher-pair entropy compared with an idealised 4-vendor
  pool.
