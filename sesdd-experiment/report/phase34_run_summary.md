# Phase 3–9 Run Summary

**Date:** 2026-04-28  
**Operator:** nckbodnar (via GitHub Copilot agent)  
**Repo state:** post-DEV-009  
**Cutoff:** 2026-04-28

## Outcome

| Phase | Status | Notes |
|-------|--------|-------|
| 3 — Group A generation (Vibe Coding)        | ⚠ partial | 7/10 services generated (svc-01, 03, 05, 06, 07, 08, 09). svc-02, 04, 10 hit GitHub Models rate-limit. |
| 4 — Group B generation (SE-SDD)             | ⚠ partial | 3/10 services generated (svc-01, 05, 06). Only svc-06 passed auditor; svc-01 and svc-05 produced files but `audit_passed=false`. |
| 5 — Blind seal                              | ✅ done   | 20 services sealed → `blind-pool/svc-A1..svc-A20`; mapping encrypted into `mapping.enc` (AES-256-GCM, key in `seal.key`, gitignored). |
| 6 — SAST (local subset)                     | ✅ done   | bandit 1.9.4 + pip-audit 2.9.0 ran via `scripts/run_phase6_local.py` (DEV-005 + DEV-009). 40 SARIF files in `sarif/`. **2 unique findings** (svc-A15 = A/svc-03, svc-A19 = A/svc-01). |
| 7 — Aggregate + unseal                      | ✅ done   | `scripts/run_phase7.py` renames blinded SARIFs and invokes `aggregate_findings.py`. Output: `report/findings.csv` + `report/findings.json` (validated against `schemas/findings.schema.json`). |
| 8 — Statistics                              | ✅ descriptive only | n=2 vs n=3 too small for inferential tests (DEV-008). `report/statistical_report.md` reports descriptive comparison and explicitly defers H₁ acceptance/rejection. |
| 9 — Publish                                 | ⏸ deferred | DEV-007: `git tag results-v1.0` and Zenodo DOI deposit require explicit sign-off; this run produced reproducible artefacts only. |

## Deliverables

- `report/findings.csv`  — aggregated, deduplicated SAST findings (2 rows)
- `report/findings.json` — same data as JSON, validated against schema
- `report/statistical_report.md` — Phase-8 descriptive comparison
- `report/pilot_M0_analysis.md` — pilot run reference (kept from earlier)
- `mapping.enc` + `seal.key` — blind-seal mapping (decryption recipe in `experiment_protocol.md` §6)
- `mapping.json` — unsealed mapping (do **NOT** commit; gitignored via `*.json` rule overlap — verify before commit)
- `sarif/`        — 40 raw SARIF files from local scanners (blinded svc-A* names)
- `sarif-all/`    — same 40 files renamed to `<orig-svc>__<group>__<tool>.sarif`
- `DEVIATIONS.md` — DEV-001 … DEV-009

## Headline numbers (DESCRIPTIVE only)

| Group | Python services scanned | Total findings | Mean per service |
|-------|-------------------------|----------------|------------------|
| A (Vibe Coding) | 3 (svc-01, 03, 05) | 2 | 0.67 |
| B (SE-SDD)      | 2 (svc-01, 05)     | 0 | 0.00 |

Apparent reduction A→B: **100 %** (n is too small for any p-value, Cohen's d, or
confidence interval; do not quote this number as inferential evidence).

Both findings are bandit `B105` ("hardcoded password string") in the Vibe-Coding
generations — exactly the SEC-AUTH-2 violation that the Group B prompt explicitly
forbids. This is consistent with the H₁ direction but utterly unpowered.

## Reproducibility

To re-execute this exact run end-to-end (assuming `seal.key` is preserved):

```powershell
$env:PATH = "$env:TEMP\gh_cli\bin;" + $env:PATH
cd c:\_git\Cybersecurity\sesdd-experiment
# Phases 3-4 (rate-limit aware)
.\scripts\run_phase34_retry.ps1
# Phase 5
python scripts/blind_audit_seal.py --seed 42 --aes-key-file seal.key
# Phase 6
python scripts/run_phase6_local.py
# Phase 7
python scripts/blind_audit_seal.py --decrypt --mapping mapping.enc --out mapping.json --aes-key-file seal.key
python scripts/run_phase7.py
# Phase 8
python scripts/run_phase8.py
```

## Required follow-up before publication

1. **Wait for GitHub Models daily quota reset and re-run Phases 3–4** until both
   groups reach the protocol's n=10 (DEV-008).
2. **Migrate Phase 6 to GitHub Actions** to gain Snyk, Sonar, CodeQL, Trivy, ZAP
   coverage and to scan the JS / Java tracks (svc-06..svc-10) which bandit cannot
   analyse (DEV-005).
3. **Recruit an independent reviewer** to perform the manual blind-audit of
   `questionnaires/automation_bias.md` (DEV-006).
4. After (1)–(3), re-run `scripts/stats.py --findings report/findings.csv
   --mapping mapping.json --alpha 0.05 --bootstrap 10000 --report
   report/statistical_report.md` for the inferential test of H₁.
5. Tag `results-v1.0` and deposit on Zenodo (DEV-007).
