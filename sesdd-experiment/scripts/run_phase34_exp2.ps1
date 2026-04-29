# Phase 3+4 driver for secondary experiment EXP-2.
#
# Pool: {sonnet-4.6, gpt-5.2-codex, opus-4.6, gemini-2.5-pro}
# Rotation: deterministic (seed 42, see experiment_protocol_exp2.md §2).
# Generator publisher != auditor publisher in every Group B row.
#
# Outputs land in NEW directories so primary artefacts (DEV-004) are not
# touched: group-a-exp2/<svc>, group-b-exp2/<svc>.
# Includes the DEV-008 backoff/retry logic (parses "retry after Ns" /
# "retry after NmMs").
#
# Pre-requisite: scripts/verify_models_exp2.ps1 must have run and produced
# scripts/verify_models_exp2.json with eligible_for_exp2=true for every
# model that appears in $models below. The script aborts early otherwise.

$ErrorActionPreference = "Continue"
$env:PATH = "$env:TEMP\gh_cli\bin;" + $env:PATH
Set-Location "c:\_git\Cybersecurity\sesdd-experiment"

$logFile = "scripts/run_phase34_exp2.log"
"=== EXP-2 Phase 3+4 run start: $(Get-Date -Format o) ===" | Out-File -FilePath $logFile -Encoding utf8

function Log { param([string]$m); $t=Get-Date -Format "HH:mm:ss"; "$t $m" | Tee-Object -FilePath $logFile -Append }

function Run-WithRetry {
    param([scriptblock]$cmd, [string]$label, [int]$maxAttempts=4)
    for ($a=1; $a -le $maxAttempts; $a++) {
        Log "$label attempt=$a"
        $output = & $cmd 2>&1 | Out-String
        $output | Out-File -FilePath $logFile -Append -Encoding utf8
        if ($LASTEXITCODE -eq 0) { Log "$label OK"; return $true }
        $wait = 30
        if ($output -match "retry after (\d+)m(\d+)s") { $wait = [int]$matches[1]*60 + [int]$matches[2] }
        elseif ($output -match "retry after (\d+)s") { $wait = [int]$matches[1] }
        $wait += 10
        Log "$label rate-limited or failed, sleep ${wait}s then retry"
        Start-Sleep -Seconds $wait
    }
    Log "$label FAILED after $maxAttempts attempts"
    return $false
}

# Phase-0 verify gate: every slug used below must be eligible.
$verifyJson = "scripts/verify_models_exp2.json"
if (-not (Test-Path $verifyJson)) {
    Log "ABORT: $verifyJson missing — run scripts/verify_models_exp2.ps1 first"
    exit 2
}
$verify = Get-Content $verifyJson -Raw | ConvertFrom-Json
$eligibleSet = @{}
foreach ($v in $verify) { if ($v.eligible_for_exp2) { $eligibleSet[$v.id] = $true } }

# EXP-2 pool slugs.
$Sonnet = "copilot:anthropic/claude-sonnet-4.6"
$Codex  = "copilot:openai/gpt-5.2-codex"
$Opus   = "copilot:anthropic/claude-opus-4.6"
$Gemini = "copilot:google/gemini-2.5-pro"

# Deterministic rotation table (matches experiment_protocol_exp2.md §2).
# Row index 1..10 → (Group A model, Group B generator, Group B auditor).
# Properties:
#   - each model appears ≥ 2× as Group A and ≥ 2× as Group B generator
#   - publisher(generator) != publisher(auditor) in every row
$rotation = @(
    $null, # 1-based padding
    @{ a = $Sonnet; gen = $Sonnet; aud = $Codex  }, # svc-01
    @{ a = $Codex;  gen = $Codex;  aud = $Opus   }, # svc-02
    @{ a = $Opus;   gen = $Opus;   aud = $Gemini }, # svc-03
    @{ a = $Gemini; gen = $Gemini; aud = $Sonnet }, # svc-04
    @{ a = $Sonnet; gen = $Sonnet; aud = $Gemini }, # svc-05
    @{ a = $Codex;  gen = $Codex;  aud = $Sonnet }, # svc-06
    @{ a = $Opus;   gen = $Opus;   aud = $Codex  }, # svc-07
    @{ a = $Gemini; gen = $Gemini; aud = $Opus   }, # svc-08
    @{ a = $Sonnet; gen = $Sonnet; aud = $Codex  }, # svc-09  (was Opus; corrected — both anthropic violated cross-publisher rule)
    @{ a = $Codex;  gen = $Codex;  aud = $Gemini }  # svc-10
)

# Sanity: every slug in the table must be eligible_for_exp2=true.
$used = @()
for ($i = 1; $i -le 10; $i++) { $used += $rotation[$i].a, $rotation[$i].gen, $rotation[$i].aud }
$used = $used | Sort-Object -Unique
foreach ($slug in $used) {
    if (-not $eligibleSet.ContainsKey($slug)) {
        Log "ABORT: $slug not eligible per $verifyJson — fix verify or remove from rotation"
        exit 3
    }
}

# Sanity: publisher cross-rule in every Group B row.
function Get-Publisher { param([string]$slug)
    if ($slug.StartsWith("copilot:") -and $slug.Contains("/")) {
        return $slug.Substring("copilot:".Length).Split("/")[0]
    }
    return $null
}
for ($i = 1; $i -le 10; $i++) {
    $gp = Get-Publisher $rotation[$i].gen
    $ap = Get-Publisher $rotation[$i].aud
    if ($gp -eq $ap) {
        Log "ABORT: row $i has same publisher ($gp) for generator and auditor"
        exit 4
    }
}

for ($i = 1; $i -le 10; $i++) {
    $svc = "svc-{0:D2}" -f $i
    $specFile = "specs/M{0:D2}.md" -f $i
    $r = $rotation[$i]
    $genA = $r.a
    $genB = $r.gen
    $audB = $r.aud

    # Phase 3: Group A (single-model baseline)
    $outA = "group-a-exp2/$svc"
    Log "[$svc] Phase 3 (Group A EXP-2) start  model=$genA"
    Run-WithRetry -label "[$svc/A]" -cmd {
        python scripts/run_generation.py --group A --svc $svc --spec $specFile `
            --model $genA `
            --prompt-template prompts/group_a_template.md `
            --out $outA
    } | Out-Null

    # Phase 4: Group B (SE-SDD + CSDD)
    $outB = "group-b-exp2/$svc"
    $traceB = "group-b-exp2/$svc/SE_SDD_TRACE.json"
    Log "[$svc] Phase 4 (Group B EXP-2) start  gen=$genB  aud=$audB"
    Run-WithRetry -label "[$svc/B]" -cmd {
        python scripts/run_sesdd.py --svc $svc --spec $specFile `
            --constitution constitution.yaml --allow-list allow-list/ `
            --generator $genB --auditor $audB `
            --prompt-template prompts/group_b_template.md `
            --out $outB --trace $traceB
    } | Out-Null
}

Log "=== EXP-2 Phase 3+4 run end: $(Get-Date -Format o) ==="
