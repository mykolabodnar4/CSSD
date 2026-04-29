# Phase 3+4 retry — re-runs only services that failed or have no real artefacts.
# Honours rate-limit "retry after Ns" by sleeping N+5s before retrying.
$ErrorActionPreference = "Continue"
$env:PATH = "$env:TEMP\gh_cli\bin;" + $env:PATH
Set-Location "c:\_git\Cybersecurity\sesdd-experiment"

$logFile = "scripts/run_phase34_retry.log"
"=== retry start: $(Get-Date -Format o) ===" | Out-File -FilePath $logFile -Encoding utf8

function Log { param([string]$m); $t=Get-Date -Format "HH:mm:ss"; "$t $m"|Tee-Object -FilePath $logFile -Append }

function Needs-Generation { param([string]$metaPath, [int]$minFiles=1)
    if (-not (Test-Path $metaPath)) { return $true }
    try {
        $j = Get-Content $metaPath -Raw | ConvertFrom-Json
        if (-not $j.files -or $j.files.Count -lt $minFiles) { return $true }
        if ($j.PSObject.Properties.Name -contains "audit_failed" -and $j.audit_failed -eq $true) { return $true }
        return $false
    } catch { return $true }
}

function Run-WithRetry {
    param([scriptblock]$cmd, [string]$label, [int]$maxAttempts=4)
    for ($a=1; $a -le $maxAttempts; $a++) {
        Log "$label attempt=$a"
        $output = & $cmd 2>&1 | Out-String
        $output | Out-File -FilePath $logFile -Append -Encoding utf8
        if ($LASTEXITCODE -eq 0) { Log "$label OK"; return $true }
        # parse "retry after Ns" or "retry after Nm0s"
        $wait = 30
        if ($output -match "retry after (\d+)m(\d+)s") { $wait = [int]$matches[1]*60 + [int]$matches[2] }
        elseif ($output -match "retry after (\d+)s") { $wait = [int]$matches[1] }
        $wait += 10
        Log "$label rate-limited, sleep ${wait}s then retry"
        Start-Sleep -Seconds $wait
    }
    Log "$label FAILED after $maxAttempts attempts"
    return $false
}

$ModelLlama = "copilot:meta/llama-3.3-70b-instruct"
$ModelGrok  = "copilot:xai/grok-3"

for ($i = 1; $i -le 10; $i++) {
    $svc = "svc-{0:D2}" -f $i
    $specFile = "specs/M{0:D2}.md" -f $i
    $isOdd = ($i % 2) -eq 1
    if ($isOdd) { $genModel = $ModelLlama; $audModel = $ModelGrok }
    else        { $genModel = $ModelGrok;  $audModel = $ModelLlama }

    # Phase 3
    $metaA = "group-a/$svc/META.json"
    if (Needs-Generation $metaA 1) {
        Run-WithRetry -label "[$svc/A]" -cmd {
            python scripts/run_generation.py --group A --svc $svc --spec $specFile `
                --model $genModel `
                --prompt-template prompts/group_a_template.md `
                --out "group-a/$svc"
        }
    } else { Log "[$svc/A] SKIP (already complete)" }

    # Phase 4
    $metaB = "group-b/$svc/META.json"
    if (Needs-Generation $metaB 1) {
        Run-WithRetry -label "[$svc/B]" -cmd {
            python scripts/run_sesdd.py --svc $svc --spec $specFile `
                --constitution constitution.yaml --allow-list allow-list/ `
                --generator $genModel --auditor $audModel `
                --prompt-template prompts/group_b_template.md `
                --out "group-b/$svc" --trace "group-b/$svc/SE_SDD_TRACE.json"
        }
    } else { Log "[$svc/B] SKIP (already complete)" }
}

Log "=== retry end: $(Get-Date -Format o) ==="
