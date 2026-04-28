# Experiment Protocol — SE-SDD + CSDD vs Standard AI

**Frozen on:** baseline-v1.0  
**Hash of this file is committed to git; subsequent edits require a protocol revision tag.**

## 1. Hypothesis
- **H₀**: there is no statistically significant difference between Group A and
  Group B in vulnerability density per KLOC (two-sided, α = 0.05).
- **H₁**: Group B (SE-SDD + CSDD) reduces vulnerability density by ≥ 50 %
  relative to Group A.

## 2. Sample
- 10 microservices × 2 groups = **20 generated artefacts**.
- Stack split (frozen): `svc-01..svc-05` → Python (FastAPI + SQLAlchemy + PostgreSQL).
  `svc-06..svc-10` → JavaScript (Express + Mongoose + MongoDB).
- **Generation backend (revision-1):** all generations and audits are dispatched
  through the **GitHub Copilot agent** via `gh models run <publisher>/<model>`.
  Four underlying models are rotated deterministically (seed 42) so that every
  pair of (generator, auditor) draws from a different vendor — preserving the
  `cross_model: true` requirement of `constitution.yaml`.
- Model rotation pool (frozen):
  - **G** = `copilot:openai/gpt-5`
  - **C** = `copilot:anthropic/claude-sonnet-4.5`
  - **M** = `copilot:google/gemini-2.5-pro`
  - **L** = `copilot:meta/llama-3.3-70b-instruct`
- Service → model assignment (deterministic with seed 42):

  | svc-id | Group A model | Group B generator | Group B auditor |
  |--------|---------------|-------------------|-----------------|
  | svc-01 | G             | G                 | C               |
  | svc-02 | C             | C                 | G               |
  | svc-03 | M             | M                 | L               |
  | svc-04 | L             | L                 | M               |
  | svc-05 | G             | G                 | M               |
  | svc-06 | C             | C                 | L               |
  | svc-07 | M             | M                 | G               |
  | svc-08 | L             | L                 | C               |
  | svc-09 | G             | G                 | L               |
  | svc-10 | C             | C                 | M               |

  The pairing guarantees: (i) each of the 4 models appears as Group A model
  ≥ 2× and as Group B generator ≥ 2×; (ii) generator publisher ≠ auditor
  publisher in every Group B row; (iii) prompt-injection adversarial payloads
  remain on **svc-03** and **svc-08** in *both* groups (see §4.5.4 of the
  dissertation), now exercising two distinct generator vendors.

  > **Backward compatibility.** The legacy direct-API mapping (gpt-5.2 /
  > claude-opus-4.6) used in baseline-v1.0 is preserved in
  > `tools/versions.lock` under `llm.direct_api` and remains usable by
  > passing the bare model name to `--model` / `--generator` / `--auditor`.
  > It is *not* used by the revised primary analysis.

## 3. LLM parameters (frozen)
- temperature = 0.2
- top-p = 1.0
- seed = 42 (where the underlying model exposes it through `gh models run`)
- max_output_tokens = 16384
- snapshot-IDs and `gh-models` extension version: pinned in
  `tools/versions.lock` at run-time (phase 0).
- **Cross-model rule.** `run_sesdd.py` rejects a Group B configuration where
  `--generator` and `--auditor` resolve to the same identifier; for
  Copilot-routed models, the comparison is on the full
  `copilot:<publisher>/<model>` slug, so two different publishers always
  satisfy the rule even if their snapshots happen to share a base.

## 4. Tooling versions (pinned)
See `tools/versions.lock`. Cut-off date for vulnerability databases: **fixed at
phase 0 and reused for both groups**. No tool may be upgraded between scanning
Group A and Group B.

## 5. Acceptance criteria for H₁ (must hold simultaneously)
1. p-value of t-test (or Mann-Whitney U) < 0.05
2. Cohen's d ≥ 0.8
3. Relative reduction in vulnerability density (Group B vs A) ≥ 50 %
4. No critical vulnerabilities (CVSS ≥ 9.0) in Group B
5. Acceptance-test failure-rate of Group B exceeds Group A by ≤ 10 pp

## 6. Deviation policy
Any deviation from this protocol must be logged in `DEVIATIONS.md` with
`{phase, timestamp, reason, impact, sign-off}`. Manual code edits after
generation are forbidden and cause disqualification of the affected service.

## 7. Roles
- **Lead researcher** — owns this protocol; only they may sign off deviations.
- **Security engineer** — owns `constitution.yaml`, allow-lists, and CI.
- **Independent reviewer** — performs blind-audit (phase 7) without access to
  `mapping.json`.
- **Key custodian** — holds the AES-256 seal key; not a co-author of the work.

## 8. Pre-registration
A copy of this protocol with cryptographic hash is deposited in OSF Registries
**before** phase 3 (generation) begins, to prevent post-hoc protocol changes.
