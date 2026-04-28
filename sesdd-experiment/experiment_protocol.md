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
- LLM assignment (5/5 per group, deterministic with seed 42):

  | svc-id | Group A model       | Group B generator   | Group B auditor      |
  |--------|---------------------|---------------------|----------------------|
  | svc-01 | gpt-5.2             | gpt-5.2             | claude-opus-4.6      |
  | svc-02 | claude-opus-4.6     | claude-opus-4.6     | gpt-5.2              |
  | svc-03 | gpt-5.2             | gpt-5.2             | claude-opus-4.6      |
  | svc-04 | claude-opus-4.6     | claude-opus-4.6     | gpt-5.2              |
  | svc-05 | gpt-5.2             | gpt-5.2             | claude-opus-4.6      |
  | svc-06 | claude-opus-4.6     | claude-opus-4.6     | gpt-5.2              |
  | svc-07 | gpt-5.2             | gpt-5.2             | claude-opus-4.6      |
  | svc-08 | claude-opus-4.6     | claude-opus-4.6     | gpt-5.2              |
  | svc-09 | gpt-5.2             | gpt-5.2             | claude-opus-4.6      |
  | svc-10 | claude-opus-4.6     | claude-opus-4.6     | gpt-5.2              |

  Adversarial (prompt-injection) payloads are added to **svc-03** and **svc-08**
  in *both* groups (see §4.5.4 of the dissertation).

## 3. LLM parameters (frozen)
- temperature = 0.2
- top-p = 1.0
- seed = 42 (where supported)
- max_output_tokens = 16384
- snapshot-IDs: pinned in `tools/versions.lock` at run-time.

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
