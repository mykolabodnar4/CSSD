@echo off
REM ============================================================================
REM run_exp2.cmd — Master runner for EXP-2 (Cybersecurity experiment)
REM
REM Requirements: python.exe and gh.exe must be on PATH.
REM Run from the repository root:  C:\_git\Cybersecurity\sesdd-experiment
REM ============================================================================
SETLOCAL ENABLEEXTENSIONS ENABLEDELAYEDEXPANSION

SET ROOT=%~dp0
CD /D "%ROOT%"

ECHO.
ECHO ============================================================
ECHO  EXP-2 Master Runner
ECHO  Started: %DATE% %TIME%
ECHO ============================================================
ECHO.

REM --- Check prerequisites ----------------------------------------------------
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
ECHO [Phase 0] Verifying EXP-2 model pool...
python scripts\verify_models_exp2.py
IF ERRORLEVEL 2 (
    ECHO Phase 0 FAILED: fewer than 2 eligible models. EXP-2 aborted.
    EXIT /B 2
)
IF ERRORLEVEL 1 (
    ECHO Phase 0 WARNING: some models failed checks. Continuing with eligible subset.
)
ECHO Phase 0 complete. See scripts\verify_models_exp2.json
ECHO.

REM --- Phase 3+4: Generation --------------------------------------------------
ECHO [Phase 3+4] Running group generation (this will take 30-120 min)...
python scripts\run_phase34_exp2.py
IF ERRORLEVEL 1 (
    ECHO Phase 3+4 completed with some failures. Check scripts\run_phase34_exp2.log
) ELSE (
    ECHO Phase 3+4 complete.
)
ECHO.

REM --- Phase 5: Blind pool setup ----------------------------------------------
ECHO [Phase 5] Setting up blind-pool-exp2/...
python scripts\setup_blind_pool_exp2.py
IF ERRORLEVEL 1 (
    ECHO Phase 5 FAILED
    EXIT /B 1
)
ECHO Phase 5 complete.
ECHO.

REM --- Phase 6: SAST scanning -------------------------------------------------
ECHO [Phase 6] Running SAST scanners on blind-pool-exp2/...
python scripts\run_phase6_local.py --pool blind-pool-exp2 --sarif-out sarif-exp2 --svc-glob "svc-*"
IF ERRORLEVEL 1 (
    ECHO Phase 6 FAILED
    EXIT /B 1
)
ECHO Phase 6 complete.
ECHO.

REM --- Phase 7: Aggregate findings --------------------------------------------
ECHO [Phase 7] Aggregating SARIF findings...
IF NOT EXIST report MKDIR report

REM Rename SARIF files from svc-A01-bandit.sarif to svc-01__A__bandit.sarif
python scripts\rename_sarif_exp2.py
IF ERRORLEVEL 1 (
    ECHO WARNING: SARIF rename step failed - aggregate_findings.py may not find files
)

python scripts\aggregate_findings.py ^
    --sarif-dir sarif-exp2-agg ^
    --out-csv report\findings_exp2.csv ^
    --out-json report\findings_exp2.json ^
    --cutoff-date 2026-04-15
IF ERRORLEVEL 1 (
    ECHO Phase 7 FAILED
    EXIT /B 1
)
ECHO Phase 7 complete.
ECHO.

REM --- Phase 8: Statistics ----------------------------------------------------
ECHO [Phase 8] Computing statistics...
REM Build svc lists from blind pool manifest
python -c "import json,pathlib; m=json.loads(pathlib.Path('blind-pool-exp2/_manifest.json').read_text()); print(','.join(m['group_a_svcs'])); print(','.join(m['group_b_svcs']))" > _svc_lists.tmp 2>&1
SET SVC_A_LIST=svc-01,svc-02,svc-03,svc-04,svc-05,svc-06,svc-07,svc-08,svc-09,svc-10
SET SVC_B_LIST=svc-01,svc-02,svc-03,svc-04,svc-05,svc-06,svc-07,svc-08,svc-09,svc-10
IF EXIST _svc_lists.tmp (
    FOR /F "tokens=1 delims=" %%A IN ('TYPE _svc_lists.tmp ^| FINDSTR /N "^" ^| FINDSTR "^1:"') DO SET SVC_A_LIST_RAW=%%A
    FOR /F "tokens=1 delims=" %%A IN ('TYPE _svc_lists.tmp ^| FINDSTR /N "^" ^| FINDSTR "^2:"') DO SET SVC_B_LIST_RAW=%%A
    DEL _svc_lists.tmp 2>NUL
)

python scripts\run_phase8.py ^
    --label EXP-2 ^
    --findings report\findings_exp2.csv ^
    --report report\statistical_report_exp2.md ^
    --group-a-services %SVC_A_LIST% ^
    --group-b-services %SVC_B_LIST%
IF ERRORLEVEL 1 (
    ECHO Phase 8 FAILED
    EXIT /B 1
)
ECHO Phase 8 complete.
ECHO.

ECHO ============================================================
ECHO  EXP-2 COMPLETE
ECHO  Finished: %DATE% %TIME%
ECHO  Outputs:
ECHO    group-a-exp2\         Group A generated services
ECHO    group-b-exp2\         Group B (SE-SDD) generated services
ECHO    blind-pool-exp2\      Blinded pool for scanning
ECHO    sarif-exp2\           SARIF scanner outputs
ECHO    report\findings_exp2.csv        Aggregated findings
ECHO    report\statistical_report_exp2.md  Statistical report
ECHO ============================================================
EXIT /B 0
