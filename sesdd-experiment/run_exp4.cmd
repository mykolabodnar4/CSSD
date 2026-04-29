@echo off
REM ============================================================================
REM run_exp4.cmd — Master runner for EXP-4 (8 publishers, baseline-v1.2,
REM                                          extended test base M01-M15)
REM
REM Requirements: python.exe and gh.exe must be on PATH; gh authenticated.
REM Run from the repository root:  C:\_git\Cybersecurity\sesdd-experiment
REM ============================================================================
SETLOCAL ENABLEEXTENSIONS ENABLEDELAYEDEXPANSION

SET ROOT=%~dp0
CD /D "%ROOT%"

ECHO.
ECHO ============================================================
ECHO  EXP-4 Master Runner (8 publishers, constitution baseline-v1.2,
ECHO                       extended test base M01-M15 replicated twice
ECHO                       = 15 specs x 2 replicas = 30 services per group)
ECHO  Started: %DATE% %TIME%
ECHO ============================================================
ECHO.

WHERE python >NUL 2>&1
IF ERRORLEVEL 1 (
    ECHO ERROR: python not found on PATH
    EXIT /B 1
)
WHERE gh >NUL 2>&1
IF ERRORLEVEL 1 (
    ECHO ERROR: gh CLI not found on PATH
    EXIT /B 1
)

python --version
gh --version
ECHO.

REM --- Phase 0: Verify models -------------------------------------------------
ECHO [Phase 0] Verifying EXP-4 model pool (8 publishers, reused from EXP-3)...
python scripts\verify_models_exp4.py
IF ERRORLEVEL 2 (
    ECHO Phase 0 FAILED: fewer than 2 eligible publishers. EXP-4 aborted.
    EXIT /B 2
)
IF ERRORLEVEL 1 (
    ECHO Phase 0 WARNING: some models failed checks. Continuing with eligible subset.
)
ECHO Phase 0 complete. See scripts\verify_models_exp4.json
ECHO.

REM --- Phase 3+4: Generation --------------------------------------------------
ECHO [Phase 3+4] Running group generation for svc-01..svc-30 (15 specs × 2 replicas; this will take 90-480 min)...
python scripts\run_phase34_exp4.py
IF ERRORLEVEL 1 (
    ECHO Phase 3+4 completed with some failures. Check scripts\run_phase34_exp4.log
) ELSE (
    ECHO Phase 3+4 complete.
)
ECHO.

REM --- Phase 5: Blind pool ----------------------------------------------------
ECHO [Phase 5] Setting up blind-pool-exp4/...
python scripts\setup_blind_pool_exp4.py
IF ERRORLEVEL 1 (
    ECHO Phase 5 FAILED
    EXIT /B 1
)
ECHO Phase 5 complete.
ECHO.

REM --- Phase 6: SAST scanning -------------------------------------------------
ECHO [Phase 6] Running SAST scanners on blind-pool-exp4/...
python scripts\run_phase6_local.py --pool blind-pool-exp4 --sarif-out sarif-exp4 --svc-glob "svc-*"
IF ERRORLEVEL 1 (
    ECHO Phase 6 FAILED
    EXIT /B 1
)
ECHO Phase 6 complete.
ECHO.

REM --- Phase 7: Aggregate findings --------------------------------------------
ECHO [Phase 7] Aggregating SARIF findings...
IF NOT EXIST report MKDIR report

python scripts\rename_sarif_exp4.py
IF ERRORLEVEL 1 (
    ECHO WARNING: SARIF rename step failed - aggregate_findings.py may not find files
)

python scripts\aggregate_findings.py ^
    --sarif-dir sarif-exp4-agg ^
    --out-csv report\findings_exp4.csv ^
    --out-json report\findings_exp4.json ^
    --cutoff-date 2026-04-15
IF ERRORLEVEL 1 (
    ECHO Phase 7 FAILED
    EXIT /B 1
)
ECHO Phase 7 complete.
ECHO.

REM --- Phase 8: Statistics ----------------------------------------------------
ECHO [Phase 8] Computing statistics...
SET SVC_LIST=svc-01,svc-02,svc-03,svc-04,svc-05,svc-06,svc-07,svc-08,svc-09,svc-10,svc-11,svc-12,svc-13,svc-14,svc-15,svc-16,svc-17,svc-18,svc-19,svc-20,svc-21,svc-22,svc-23,svc-24,svc-25,svc-26,svc-27,svc-28,svc-29,svc-30

python scripts\run_phase8.py ^
    --label EXP-4 ^
    --findings report\findings_exp4.csv ^
    --report report\statistical_report_exp4.md ^
    --group-a-services %SVC_LIST% ^
    --group-b-services %SVC_LIST%
IF ERRORLEVEL 1 (
    ECHO Phase 8 FAILED
    EXIT /B 1
)
ECHO Phase 8 complete.
ECHO.

ECHO ============================================================
ECHO  EXP-4 COMPLETE
ECHO  Finished: %DATE% %TIME%
ECHO  Outputs:
ECHO    group-a-exp4\         Group A generated services (svc-01..30)
ECHO    group-b-exp4\         Group B (SE-SDD) generated services (svc-01..30)
ECHO    blind-pool-exp4\      Blinded pool for scanning
ECHO    sarif-exp4\           SARIF scanner outputs
ECHO    report\findings_exp4.csv         Aggregated findings
ECHO    report\statistical_report_exp4.md  Statistical report
ECHO ============================================================
EXIT /B 0
