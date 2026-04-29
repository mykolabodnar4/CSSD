# Phase 3 + 4 driver — runs all 10 services, both groups, sequentially.
# Reports per-svc status + appends to scripts/run_phase34.log
$ErrorActionPreference = "Continue"
$env:PATH = "$env:TEMP\gh_cli\bin;" + $env:PATH
Set-Location "c:\_git\Cybersecurity\sesdd-experiment"

$logFile = "scripts/run_phase34.log"
"=== Phase 3+4 run start: $(Get-Date -Format o) ===" | Out-File -FilePath $logFile -Encoding utf8

function Log {
    param([string]$msg)
    $ts = Get-Date -Format "HH:mm:ss"
    $line = "[$ts] $msg"
    Write-Host $line
    $line | Out-File -FilePath $logFile -Append -Encoding utf8
}

$ModelLlama = "copilot:meta/llama-3.3-70b-instruct"
$ModelGrok  = "copilot:xai/grok-3"

for ($i = 1; $i -le 10; $i++) {
    $svc = "svc-{0:D2}" -f $i
    $specFile = "specs/M{0:D2}.md" -f $i
    $isOdd = ($i % 2) -eq 1
    if ($isOdd) {
        $genModel = $ModelLlama
        $audModel = $ModelGrok
    } else {
        $genModel = $ModelGrok
        $audModel = $ModelLlama
    }

    # Phase 3: Group A
    $outA = "group-a/$svc"
    Log "[$svc] Phase 3 (Group A) start  model=$genModel"
    $startA = Get-Date
    python scripts/run_generation.py --group A --svc $svc --spec $specFile `
        --model $genModel `
        --prompt-template prompts/group_a_template.md `
        --out $outA 2>&1 | Tee-Object -FilePath $logFile -Append
    $rcA = $LASTEXITCODE
    $durA = [int]((Get-Date) - $startA).TotalSeconds
    Log "[$svc] Phase 3 (Group A) done   rc=$rcA  duration=${durA}s"

    # Phase 4: Group B (SE-SDD)
    $outB = "group-b/$svc"
    $traceB = "group-b/$svc/SE_SDD_TRACE.json"
    Log "[$svc] Phase 4 (Group B) start  gen=$genModel  aud=$audModel"
    $startB = Get-Date
    python scripts/run_sesdd.py --svc $svc --spec $specFile `
        --constitution constitution.yaml --allow-list allow-list/ `
        --generator $genModel --auditor $audModel `
        --prompt-template prompts/group_b_template.md `
        --out $outB --trace $traceB 2>&1 | Tee-Object -FilePath $logFile -Append
    $rcB = $LASTEXITCODE
    $durB = [int]((Get-Date) - $startB).TotalSeconds
    Log "[$svc] Phase 4 (Group B) done   rc=$rcB  duration=${durB}s"
}

Log "=== Phase 3+4 run end: $(Get-Date -Format o) ==="
