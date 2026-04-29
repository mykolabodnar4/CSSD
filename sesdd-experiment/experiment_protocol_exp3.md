# Experiment Protocol — Tertiary Experiment EXP-3

> **Status:** amendment to `experiment_protocol.md`. Does **not** modify the
> primary analysis (DEV-004) or the secondary EXP-2 results (DEV-011/012).
> Pre-registered as a delta on OSF before Phase 3 EXP-3 begins.

**Amendment to:** `experiment_protocol.md`
**Linked deviation:** `DEV-014` in `DEVIATIONS.md`
**Constitution version:** `baseline-v1.2` (frozen — includes SEC-011 runnability
gate and SEC-012 forbidden anti-patterns added in DEV-013).

## 1. Motivation

The user request *"повторити експеримент з усіма наявними варіантами і
оновленими правилами безпеки"* is operationalised here. The primary run
(DEV-004) used 2 publishers (`meta`, `xai`); EXP-2 (DEV-011) added 4 more
(`deepseek`, `mistral-ai`, `microsoft`, `cohere`). EXP-3 widens the pool to
**all eight publishers present in `gh models list` on 2026-04-29** — i.e.
adds `ai21-labs` and `openai` to the EXP-2 pool while retaining the others
through one representative model each.

EXP-3 also exercises the strengthened constitution (`baseline-v1.2`) — the
SEC-011 runnability gate and the SEC-012 forbidden-anti-pattern list — which
were not yet in force during the primary or EXP-2 datasets. The dependent
variable (SAST finding density) is therefore evaluated against a stricter
Group-B specification than in any earlier run.

## 2. Sample and rotation

- 10 microservices × 2 groups = 20 generations (target).
- Same `specs/M01.md` … `specs/M10.md`, same stack split, same prompts,
  same scanner versions and DB cutoff (2026-04-15) as primary and EXP-2.
- Model pool (frozen for EXP-3, one slug per publisher):
  - **A** = `copilot:ai21-labs/ai21-jamba-1.5-large`     (ai21-labs)
  - **C** = `copilot:cohere/cohere-command-a`             (cohere)
  - **D** = `copilot:deepseek/deepseek-v3-0324`           (deepseek)
  - **L** = `copilot:meta/llama-3.3-70b-instruct`         (meta)
  - **P** = `copilot:microsoft/phi-4`                     (microsoft)
  - **M** = `copilot:mistral-ai/mistral-medium-2505`      (mistral-ai)
  - **O** = `copilot:openai/gpt-5`                        (openai)
  - **X** = `copilot:xai/grok-3`                          (xai)

- Deterministic service → model assignment (seed 42; each publisher appears
  ≥ 1× as Group A model and ≥ 1× as Group B generator, generator publisher
  ≠ auditor publisher in every Group B row):

  | svc-id  | Group A model | Group B generator | Group B auditor |
  |---------|---------------|-------------------|-----------------|
  | svc-01  | A             | A                 | C               |
  | svc-02  | C             | C                 | D               |
  | svc-03  | D             | D                 | L               |
  | svc-04  | L             | L                 | P               |
  | svc-05  | P             | P                 | M               |
  | svc-06  | M             | M                 | O               |
  | svc-07  | O             | O                 | X               |
  | svc-08  | X             | X                 | A               |
  | svc-09  | A             | A                 | D               |
  | svc-10  | C             | C                 | L               |

  Properties (machine-checked in `scripts/run_phase34_exp3.py`):
  1. Each of the 8 publishers appears ≥ 1× as Group A model and ≥ 1× as
     Group B generator.
  2. Generator publisher ≠ auditor publisher in every Group B row.
  3. Publisher-level cross-model guard inside `scripts/run_sesdd.py`
     (`_publisher()`) is the second line of defence.

## 3. LLM parameters

Inherited verbatim from primary `experiment_protocol.md` §3 (temperature
0.2, top-p 1.0, seed 42, max_output_tokens 16384). No change.

## 4. Phase-0 verify gate (mandatory)

Run `scripts/verify_models_exp3.py` before Phase 3 EXP-3. The script
records, per slug, three booleans into `scripts/verify_models_exp3.json`:

- `available_in_catalog` — present in `gh models list`
- `passes_neutral` — returns 200 to `"Reply with the single word: pong"`
- `passes_security` — returns 200 to a 1500-char fragment of
  `prompts/group_a_template.md`

A model that fails any of the three is excluded; if fewer than 2 publishers
remain eligible, EXP-3 is aborted. If a model is excluded, the orchestrator
falls back via `substitute_fallback()` (same logic as EXP-2) — preserving
the cross-publisher invariant.

> **Known risk (DEV-001):** `openai/gpt-5` previously returned HTTP 500 to
> security-domain prompts. The verify gate will detect this; if it fails,
> `substitute_fallback()` reroutes svc-07 (Group A and B generator) and the
> svc-08 auditor to a different publisher. The deviation log entry
> DEV-014 will record any such substitution.

## 5. Tooling versions

`tools/versions.lock` is extended *additively* under `llm.copilot.exp3`.
Baseline-v1.0 entries, the EXP-2 block, and the direct-API block are
not modified. Scanner versions and `databases.cutoff_date` (2026-04-15)
are reused **exactly** from primary; this is required for cross-experiment
comparison to be valid.

## 6. Acceptance criteria

EXP-3 evaluates the same five criteria as primary (`experiment_protocol.md`
§5) and EXP-2 (`experiment_protocol_exp2.md` §6) and reports them in
`report/statistical_report_exp3.md` (generated via
`scripts/run_phase8.py --label EXP-3 --findings report/findings_exp3.csv
--report report/statistical_report_exp3.md`).

Numbers from EXP-3 must not be merged with primary or EXP-2 numbers;
cross-experiment comparison is descriptive only (different publisher mix
and different constitution version).

## 7. Confounders explicitly noted

- EXP-3 has the broadest publisher mix (8) of any run; inter-vendor
  variance is therefore **highest** here.
- Constitution is `baseline-v1.2`, not `baseline-v1.0` — Group B is held to
  a strictly stronger standard than in primary or EXP-2. A reduction in
  Group-B finding density relative to primary may reflect either better
  models or the stricter constitution; the design cannot separate the two
  effects without a fully-crossed factorial run.
- One model per publisher is a non-uniform sample of each vendor's
  capability; results characterise the *vendor*, not the *model family*.
