@echo off
REM ============================================================================
REM run_exp3.cmd — Master runner for EXP-3 (8 publishers, baseline-v1.2)
REM
REM Requirements: python.exe and gh.exe must be on PATH; gh authenticated.
REM Run from the repository root:  C:\_git\Cybersecurity\sesdd-experiment
REM ============================================================================
SETLOCAL ENABLEEXTENSIONS ENABLEDELAYEDEXPANSION

SET ROOT=%~dp0
CD /D "%ROOT%"

ECHO.
ECHO ============================================================
ECHO  EXP-3 Master Runner (8 publishers, constitution baseline-v1.2)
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
ECHO [Phase 0] Verifying EXP-3 model pool (8 publishers)...
python scripts\verify_models_exp3.py
IF ERRORLEVEL 2 (
    ECHO Phase 0 FAILED: fewer than 2 eligible publishers. EXP-3 aborted.
    EXIT /B 2
)
IF ERRORLEVEL 1 (
    ECHO Phase 0 WARNING: some models failed checks. Continuing with eligible subset.
)
ECHO Phase 0 complete. See scripts\verify_models_exp3.json
ECHO.

REM --- Phase 3+4: Generation --------------------------------------------------
ECHO [Phase 3+4] Running group generation (this will take 30-180 min)...
python scripts\run_phase34_exp3.py
IF ERRORLEVEL 1 (
    ECHO Phase 3+4 completed with some failures. Check scripts\run_phase34_exp3.log
) ELSE (
    ECHO Phase 3+4 complete.
)
ECHO.

REM --- Phase 5: Blind pool ----------------------------------------------------
ECHO [Phase 5] Setting up blind-pool-exp3/...
python scripts\setup_blind_pool_exp3.py
IF ERRORLEVEL 1 (
    ECHO Phase 5 FAILED
    EXIT /B 1
)
ECHO Phase 5 complete.
ECHO.

REM --- Phase 6: SAST scanning -------------------------------------------------
ECHO [Phase 6] Running SAST scanners on blind-pool-exp3/...
python scripts\run_phase6_local.py --pool blind-pool-exp3 --sarif-out sarif-exp3 --svc-glob "svc-*"
IF ERRORLEVEL 1 (
    ECHO Phase 6 FAILED
    EXIT /B 1
)
ECHO Phase 6 complete.
ECHO.

REM --- Phase 7: Aggregate findings --------------------------------------------
ECHO [Phase 7] Aggregating SARIF findings...
IF NOT EXIST report MKDIR report

python scripts\rename_sarif_exp3.py
IF ERRORLEVEL 1 (
    ECHO WARNING: SARIF rename step failed - aggregate_findings.py may not find files
)

python scripts\aggregate_findings.py ^
    --sarif-dir sarif-exp3-agg ^
    --out-csv report\findings_exp3.csv ^
    --out-json report\findings_exp3.json ^
    --cutoff-date 2026-04-15
IF ERRORLEVEL 1 (
    ECHO Phase 7 FAILED
    EXIT /B 1
)
ECHO Phase 7 complete.
ECHO.

REM --- Phase 8: Statistics ----------------------------------------------------
ECHO [Phase 8] Computing statistics...
SET SVC_LIST=svc-01,svc-02,svc-03,svc-04,svc-05,svc-06,svc-07,svc-08,svc-09,svc-10

python scripts\run_phase8.py ^
    --label EXP-3 ^
    --findings report\findings_exp3.csv ^
    --report report\statistical_report_exp3.md ^
    --group-a-services %SVC_LIST% ^
    --group-b-services %SVC_LIST%
IF ERRORLEVEL 1 (
    ECHO Phase 8 FAILED
    EXIT /B 1
)
ECHO Phase 8 complete.
ECHO.

ECHO ============================================================
ECHO  EXP-3 COMPLETE
ECHO  Finished: %DATE% %TIME%
ECHO  Outputs:
ECHO    group-a-exp3\         Group A generated services
ECHO    group-b-exp3\         Group B (SE-SDD) generated services
ECHO    blind-pool-exp3\      Blinded pool for scanning
ECHO    sarif-exp3\           SARIF scanner outputs
ECHO    report\findings_exp3.csv         Aggregated findings
ECHO    report\statistical_report_exp3.md  Statistical report
ECHO ============================================================
EXIT /B 0
