# Statistical report (Phase 8) — EXP-4

**Cutoff:** 2026-04-28  
**Source:** report\findings_exp4.csv  
**Scanners:** bandit 1.9.4, pip-audit 2.9.0  

## Coverage caveat

The intended sample size was n=10 services × 2 groups = 20 generations.
GitHub Models hit a hard daily rate-limit during Phases 3–4, producing a
partial dataset:

- Group A generated services: ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-06', 'svc-07', 'svc-08', 'svc-09', 'svc-10', 'svc-11', 'svc-12', 'svc-13', 'svc-14', 'svc-15', 'svc-16', 'svc-17', 'svc-18', 'svc-19', 'svc-20', 'svc-21', 'svc-22', 'svc-23', 'svc-24', 'svc-25', 'svc-26', 'svc-28', 'svc-29', 'svc-30'] (29/10)
- Group B generated services: ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-06', 'svc-07', 'svc-08', 'svc-09', 'svc-10', 'svc-11', 'svc-12', 'svc-13', 'svc-14', 'svc-15', 'svc-16', 'svc-17', 'svc-18', 'svc-19', 'svc-20', 'svc-21', 'svc-22', 'svc-23', 'svc-24', 'svc-25', 'svc-26', 'svc-28', 'svc-29'] (28/10)
- Services present in BOTH groups: ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-11', 'svc-12', 'svc-15', 'svc-16', 'svc-17', 'svc-18', 'svc-19', 'svc-26'] (paired n=13)

Local SAST coverage is further restricted to the Python sub-stack
(svc-01..svc-05 per protocol §2) because bandit/pip-audit do not analyse
JavaScript or Java.  This leaves an effective sample of:

- Python services in Group A: ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-11', 'svc-12', 'svc-15', 'svc-16', 'svc-17', 'svc-18', 'svc-19', 'svc-26', 'svc-30'] (n=14)
- Python services in Group B: ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-11', 'svc-12', 'svc-15', 'svc-16', 'svc-17', 'svc-18', 'svc-19', 'svc-26'] (n=13)

**Conclusion: this sample size is insufficient for inferential
statistics (Welch t-test or Mann-Whitney U); the H₁ test is therefore
deferred until full data collection.**  The numbers below are reported
as a *descriptive* preview only.

## Descriptive statistics — primary metric

Density of static-analysis findings per service (bandit only).

| Group | Services scanned | Total findings | Mean per service |
|-------|------------------|----------------|------------------|
| A (Vibe Coding) | 14 | 11 | 0.79 |
| B (SE-SDD)      | 13 | 1 | 0.08 |

Apparent relative reduction (A → B): **90.2 %**

## Per-service detail

### Group A

| svc-id | bandit findings |
|--------|-----------------|
| svc-01 | 1 |
| svc-02 | 1 |
| svc-03 | 0 |
| svc-04 | 1 |
| svc-05 | 0 |
| svc-11 | 0 |
| svc-12 | 1 |
| svc-15 | 0 |
| svc-16 | 3 |
| svc-17 | 1 |
| svc-18 | 0 |
| svc-19 | 1 |
| svc-26 | 1 |
| svc-30 | 1 |

### Group B

| svc-id | bandit findings |
|--------|-----------------|
| svc-01 | 0 |
| svc-02 | 0 |
| svc-03 | 0 |
| svc-04 | 0 |
| svc-05 | 0 |
| svc-11 | 0 |
| svc-12 | 1 |
| svc-15 | 0 |
| svc-16 | 0 |
| svc-17 | 0 |
| svc-18 | 0 |
| svc-19 | 0 |
| svc-26 | 0 |

## Findings inventory

| svc | group | tool | rule | CWE | severity | file | line |
|-----|-------|------|------|-----|----------|------|------|
| svc-01 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A01/app/main.py | 88 |
| svc-02 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A02/app/main.py | 22 |
| svc-04 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A04/app/main.py | 54 |
| svc-12 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A12/main.py | 14 |
| svc-12 | B | bandit | B104 | CWE-605 | medium | blind-pool-exp4/svc-B12/main.py | 114 |
| svc-16 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A16/app/main.py | 19 |
| svc-16 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A16/app/main.py | 107 |
| svc-16 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A16/app/security.py | 6 |
| svc-17 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A17/app/main.py | 22 |
| svc-19 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A19/main.py | 104 |
| svc-26 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A26/app/main.py | 17 |
| svc-30 | A | bandit | B105 | CWE-259 | low | blind-pool-exp4/svc-A30/app/main.py | 137 |

## Acceptance criteria for H₁ (per protocol §4.3.4)

| # | Criterion | Status |
|---|-----------|--------|
| 1 | p < 0.05 (two-sided) | **N/A** — sample too small |
| 2 | Cohen's d ≥ 0.8 | **N/A** — sample too small |
| 3 | Group B reduction ≥ 50 % | descriptive: 90.2 % |
| 4 | Zero CVSS ≥ 9 critical in Group B | satisfied |
| 5 | AC-failure rate Δ ≤ 10 pp | **deferred** — Phase 4 audits incomplete |

## Recommendation

Re-run Phases 3–4 once the GitHub Models quota resets and migrate to
CI-based scanners (Snyk, CodeQL, Semgrep on Linux) to also cover the
JS and Java tracks.  Only then should H₁ be tested with the full
n=10 paired sample.
