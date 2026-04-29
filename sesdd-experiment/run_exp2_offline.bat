@echo off
REM EXP-2 Pipeline Runner (OFFLINE)
cd /d C:\_git\Cybersecurity\sesdd-experiment

echo ========== Phase 3+4 (Generation - Offline) ==========
set SESDD_OFFLINE=1
python scripts\run_phase34_exp2.py
if errorlevel 1 goto phase34_failed
echo Phase 3+4: SUCCESS
goto phase5

:phase34_failed
echo Phase 3+4: FAILED
goto end

:phase5
echo ========== Phase 5 (Blind Pool Setup) ==========
python scripts\setup_blind_pool_exp2.py
if errorlevel 1 goto phase5_failed
echo Phase 5: SUCCESS
goto phase6

:phase5_failed
echo Phase 5: FAILED
goto end

:phase6
echo ========== Phase 6 (SAST Scanning) ==========
python scripts\run_phase6_local.py --pool blind-pool-exp2 --sarif-out sarif-exp2 --svc-glob "svc-*"
if errorlevel 1 goto phase6_failed
echo Phase 6: SUCCESS
goto phase7h

:phase6_failed
echo Phase 6: FAILED
goto end

:phase7h
echo ========== Phase 7 Helper (Rename SARIFs) ==========
python scripts\rename_sarif_exp2.py
if errorlevel 1 goto phase7h_failed
echo Phase 7 Helper: SUCCESS
goto phase7

:phase7h_failed
echo Phase 7 Helper: FAILED
goto end

:phase7
echo ========== Phase 7 (Aggregate Findings) ==========
python scripts\aggregate_findings.py --sarif-dir sarif-exp2-agg --out-csv report\findings_exp2.csv --out-json report\findings_exp2.json --cutoff-date 2026-04-15
if errorlevel 1 goto phase7_failed
echo Phase 7: SUCCESS
goto phase8

:phase7_failed
echo Phase 7: FAILED
goto end

:phase8
echo ========== Phase 8 (Statistics) ==========
python scripts\run_phase8.py --label EXP-2 --findings report\findings_exp2.csv --report report\statistical_report_exp2.md --group-a-services svc-01,svc-02,svc-03,svc-04,svc-05,svc-06,svc-07,svc-08,svc-09,svc-10 --group-b-services svc-01,svc-02,svc-03,svc-04,svc-05,svc-06,svc-07,svc-08,svc-09,svc-10
if errorlevel 1 goto phase8_failed
echo Phase 8: SUCCESS
goto end

:phase8_failed
echo Phase 8: FAILED

:end
echo Pipeline execution complete
