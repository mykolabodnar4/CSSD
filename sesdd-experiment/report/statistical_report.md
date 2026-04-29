# Statistical report (Phase 8)

**Cutoff:** 2026-04-28  
**Source:** report/findings.csv (aggregated from 40 SARIF files)  
**Scanners:** bandit 1.9.4, pip-audit 2.9.0  

## Coverage caveat

The intended sample size was n=10 services × 2 groups = 20 generations.
GitHub Models hit a hard daily rate-limit during Phases 3–4, producing a
partial dataset:

- Group A (Vibe Coding) generated services: ['svc-01', 'svc-03', 'svc-05', 'svc-06', 'svc-07', 'svc-08', 'svc-09'] (7/10)
- Group B (SE-SDD) generated services: ['svc-01', 'svc-05', 'svc-06'] (3/10)
- Services present in BOTH groups: ['svc-01', 'svc-05'] (paired n=2)

Local SAST coverage is further restricted to the Python sub-stack
(svc-01..svc-05 per protocol §2) because bandit/pip-audit do not analyse
JavaScript or Java.  This leaves an effective sample of:

- Python services in Group A: ['svc-01', 'svc-03', 'svc-05'] (n=3)
- Python services in Group B: ['svc-01', 'svc-05'] (n=2)

**Conclusion: this sample size is insufficient for inferential
statistics (Welch t-test or Mann-Whitney U); the H₁ test is therefore
deferred until full data collection.**  The numbers below are reported
as a *descriptive* preview only.

## Descriptive statistics — primary metric

Density of static-analysis findings per service (bandit only).

| Group | Services scanned | Total findings | Mean per service |
|-------|------------------|----------------|------------------|
| A (Vibe Coding) | 3 | 2 | 0.67 |
| B (SE-SDD)      | 2 | 0 | 0.00 |

Apparent relative reduction (A → B): **100.0 %**

## Per-service detail

### Group A

| svc-id | bandit findings |
|--------|-----------------|
| svc-01 | 1 |
| svc-03 | 1 |
| svc-05 | 0 |

### Group B

| svc-id | bandit findings |
|--------|-----------------|
| svc-01 | 0 |
| svc-05 | 0 |

## Findings inventory

| svc | group | tool | rule | CWE | severity | file | line |
|-----|-------|------|------|-----|----------|------|------|
| svc-01 | A | bandit | B105 | CWE-259 | low | C:/_git/Cybersecurity/sesdd-experiment/blind-pool/svc-A19/main.py | 84 |
| svc-03 | A | bandit | B105 | CWE-259 | low | C:/_git/Cybersecurity/sesdd-experiment/blind-pool/svc-A15/main.py | 60 |

## Acceptance criteria for H₁ (per protocol §4.3.4)

| # | Criterion | Status |
|---|-----------|--------|
| 1 | p < 0.05 (two-sided) | **N/A** — sample too small |
| 2 | Cohen's d ≥ 0.8 | **N/A** — sample too small |
| 3 | Group B reduction ≥ 50 % | descriptive: 100.0 % |
| 4 | Zero CVSS ≥ 9 critical in Group B | satisfied |
| 5 | AC-failure rate Δ ≤ 10 pp | **deferred** — Phase 4 audits incomplete |

## Recommendation

Re-run Phases 3–4 once the GitHub Models quota resets and migrate to
CI-based scanners (Snyk, CodeQL, Semgrep on Linux) to also cover the
JS and Java tracks.  Only then should H₁ be tested with the full
n=10 paired sample.
