# Experiment Protocol — Quaternary Experiment EXP-4

> **Status:** amendment to `experiment_protocol.md`. Does **not** modify the
> primary analysis (DEV-004), the secondary EXP-2 results (DEV-011/012), or
> the tertiary EXP-3 results (DEV-014). Pre-registered as a delta on OSF
> before Phase 3 EXP-4 begins.

**Amendment to:** `experiment_protocol.md`
**Linked deviation:** `DEV-015` in `DEVIATIONS.md`
**Constitution version:** `baseline-v1.2` (frozen — same as EXP-3; includes
SEC-011 runnability gate and SEC-012 forbidden anti-patterns added in
DEV-013).

## 1. Motivation

EXP-3 covered the broadest publisher mix (all 8 publishers in
`gh models list` on 2026-04-29) under the strengthened constitution
(`baseline-v1.2`). Both that run and every prior run were limited to the
**same 10 microservice specs** (M01–M10), which restricts how confidently
the SAST-finding-density effect can be generalised across application
classes and threat surfaces.

EXP-4 holds the model pool and the constitution **constant at the EXP-3
configuration** and varies only the **test base**: 5 new microservice
specs (M11–M15) are added, covering additional security-sensitive surface
areas that are absent from M01–M10 (password recovery, OAuth2 token
exchange, signed-URL issuance, webhook dispatch with SSRF surface, and
TOTP second-factor enrolment). The 15-service pool is then **run twice**
(svc-01..15 = replica 1, svc-16..30 = replica 2) to give 30 services per
group. The 15-spec mix keeps the language ratio comparable to the primary
run (9 Python / 6 JavaScript vs. 6/4); doubling raises the per-publisher
sample size from 2× to 4× without introducing any new spec or vendor
axis, which makes within-publisher variance estimable from the EXP-4
data alone.

This isolates the *spec-mix* axis: any difference between EXP-4 and the
M01–M10 subset of EXP-3 (run on the same models and constitution) is
attributable to the expanded test base, not to vendor or rule changes.

## 2. Sample and rotation

- 15 microservices × **2 replicas** × 2 groups = **60 generations** (target).
  Replica 1 = `svc-01..15`, replica 2 = `svc-16..30`. The replica is a
  *verbatim repetition* of the same spec under the same rotation row;
  it doubles the per-publisher sample size (Group A model count and
  Group B generator count rise from 2× to 4× per publisher) without
  introducing any new spec or vendor axis.
- Specs: `specs/M01.md` … `specs/M10.md` (unchanged) **plus** `specs/M11.md`
  … `specs/M15.md` (new — frozen under `baseline-v1.2`). Mapping:
  `svc-{i:02d}` → `specs/M{((i-1) % 15) + 1:02d}.md` for i ∈ 1..30.
- Same prompts, same scanner versions and DB cutoff (2026-04-15) as
  primary, EXP-2 and EXP-3.
- Model pool (frozen — identical to EXP-3, one slug per publisher):
  - **A** = `copilot:ai21-labs/ai21-jamba-1.5-large`     (ai21-labs)
  - **C** = `copilot:cohere/cohere-command-a`             (cohere)
  - **D** = `copilot:deepseek/deepseek-v3-0324`           (deepseek)
  - **L** = `copilot:meta/llama-3.3-70b-instruct`         (meta)
  - **P** = `copilot:microsoft/phi-4`                     (microsoft)
  - **M** = `copilot:mistral-ai/mistral-medium-2505`      (mistral-ai)
  - **O** = `copilot:openai/gpt-5`                        (openai)
  - **X** = `copilot:xai/grok-3`                          (xai)

- Deterministic service → model assignment (seed 42; rows 1–10 inherited
  verbatim from EXP-3, rows 11–15 extend the rotation while preserving
  every invariant; rows for svc-16..30 reuse rows 1..15 verbatim
  via the `((i-1) % 15) + 1` mapping):

  | svc-id (replica 1 / 2) | Group A model | Group B generator | Group B auditor |
  |------------------------|---------------|-------------------|-----------------|
  | svc-01 / svc-16        | A             | A                 | C               |
  | svc-02 / svc-17        | C             | C                 | D               |
  | svc-03 / svc-18        | D             | D                 | L               |
  | svc-04 / svc-19        | L             | L                 | P               |
  | svc-05 / svc-20        | P             | P                 | M               |
  | svc-06 / svc-21        | M             | M                 | O               |
  | svc-07 / svc-22        | O             | O                 | X               |
  | svc-08 / svc-23        | X             | X                 | A               |
  | svc-09 / svc-24        | A             | A                 | D               |
  | svc-10 / svc-25        | C             | C                 | L               |
  | svc-11 / svc-26        | D             | D                 | P               |
  | svc-12 / svc-27        | L             | L                 | M               |
  | svc-13 / svc-28        | P             | P                 | O               |
  | svc-14 / svc-29        | M             | M                 | X               |
  | svc-15 / svc-30        | O             | O                 | C               |

  Properties (machine-checked in `scripts/run_phase34_exp4.py`):
  1. Each of the 8 publishers appears ≥ 1× as Group A model and ≥ 1× as
     Group B generator. Across the 30-svc set the per-publisher counts
     are exactly double the 15-svc table:
     A=4, C=4, D=4, L=4, P=4, M=4, O=4, X=2 for both Group A model and
     Group B generator; auditor counts: A=2, C=4, D=4, L=4, P=4, M=4,
     O=4, X=4.
  2. Generator publisher ≠ auditor publisher in every Group B row
     (replicas inherit this property by construction).
  3. Publisher-level cross-model guard inside `scripts/run_sesdd.py`
     (`_publisher()`) is the second line of defence.

## 3. LLM parameters

Inherited verbatim from primary `experiment_protocol.md` §3 (temperature
0.2, top-p 1.0, seed 42, max_output_tokens 16384). No change.

## 4. Phase-0 verify gate (mandatory)

The model pool is identical to EXP-3, so EXP-4 reuses the EXP-3
verification procedure. `scripts/verify_models_exp4.py` is a thin wrapper
that:

1. Invokes `scripts/verify_models_exp3.py` (or, if a fresh
   `scripts/verify_models_exp3.json` already exists from the same
   calendar day, reuses it),
2. Copies the per-slug eligibility booleans into
   `scripts/verify_models_exp4.json` with the key `eligible_for_exp4`,
3. Aborts EXP-4 if fewer than 2 publishers remain eligible.

A model that fails any of {`available_in_catalog`, `passes_neutral`,
`passes_security`} is excluded; if a model is excluded, the orchestrator
falls back via `substitute_fallback()` (same logic as EXP-2/EXP-3),
preserving the cross-publisher invariant.

> **Known risk (DEV-001):** `openai/gpt-5` previously returned HTTP 500
> to security-domain prompts. The verify gate will detect this; if it
> fails, `substitute_fallback()` reroutes the affected svc rows to a
> different publisher. The deviation log entry DEV-015 will record any
> such substitution.

## 5. Tooling versions

`tools/versions.lock` is extended *additively* under `llm.copilot.exp4`.
Baseline-v1.0 entries, the EXP-2 block, and the direct-API block are not
modified. Scanner versions and `databases.cutoff_date` (2026-04-15) are
reused **exactly** from primary, EXP-2 and EXP-3; this is required for
cross-experiment comparison to be valid.

## 6. Acceptance criteria

EXP-4 evaluates the same five criteria as primary
(`experiment_protocol.md` §5), EXP-2 (`experiment_protocol_exp2.md` §6)
and EXP-3 (`experiment_protocol_exp3.md` §6), and reports them in
`report/statistical_report_exp4.md` (generated via
`scripts/run_phase8.py --label EXP-4 --findings report/findings_exp4.csv
--report report/statistical_report_exp4.md`).

Numbers from EXP-4 must not be merged with primary, EXP-2 or EXP-3
numbers; cross-experiment comparison is descriptive only (different
sample composition: 15 specs vs. 10 specs).

A *paired* secondary comparison is permissible, restricted to the
M01–M10 subset of EXP-4 (replica 1 only — `svc-01..10`) versus EXP-3
(same models, same constitution, same specs); this controls for
spec-mix and isolates run-to-run noise on the same configuration.
The two replicas of EXP-4 (svc-01..15 vs. svc-16..30) provide an
internal estimate of generation-noise variance under fixed
{spec, model, constitution}.

## 7. Confounders explicitly noted

- EXP-4 has the same publisher mix as EXP-3 (8 publishers); inter-vendor
  variance is therefore comparable to EXP-3.
- Constitution is `baseline-v1.2`, identical to EXP-3 — Group B is held
  to the same standard. This is intentional: with both axes (vendor mix,
  constitution) frozen, EXP-4 - EXP-3 (M01–M10 subset) measures only
  generation noise; EXP-4 - EXP-3 over the **full** EXP-4 set measures
  noise *plus* spec-mix.
- M11–M15 introduce new threat surfaces (token-replay, SSRF,
  signed-URL forgery, TOTP enrolment) that the SAST tools may detect
  with different sensitivities than the M01–M10 surfaces. The dependent
  variable (finding density per KLOC) is therefore not directly
  comparable across the two spec subsets without a per-instrument
  breakdown.
- One model per publisher (inherited from EXP-3) is a non-uniform
  sample of each vendor's capability; results characterise the *vendor*,
  not the *model family*.
