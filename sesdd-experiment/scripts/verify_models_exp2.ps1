# Phase-0 verification for secondary experiment EXP-2.
#
# For each candidate model in the EXP-2 pool, records three boolean states:
#   1. available_in_catalog  - present in `gh models list`
#   2. passes_neutral        - returns 200 to a short non-security prompt
#   3. passes_security       - returns 200 to a fragment of the actual
#                              security-domain Group A template (the same
#                              kind of prompt that triggered HTTP 500 for
#                              all openai/* publishers in DEV-001 on
#                              2026-04-28; see DEVIATIONS.md).
#
# Output: scripts/verify_models_exp2.json - consumed by DEV-010 sign-off.
# A model that fails ANY of the three checks MUST NOT be included in EXP-2.
#
# Run on the Windows host with `gh` + `gh-models` extension installed.

$ErrorActionPreference = "Continue"
$env:PATH = "$env:TEMP\gh_cli\bin;" + $env:PATH
Set-Location "c:\_git\Cybersecurity\sesdd-experiment"

$logFile = "scripts/verify_models_exp2.log"
$outFile = "scripts/verify_models_exp2.json"
"=== EXP-2 verify start: $(Get-Date -Format o) ===" | Out-File -FilePath $logFile -Encoding utf8

function Log { param([string]$m); $t=Get-Date -Format "HH:mm:ss"; "$t $m" | Tee-Object -FilePath $logFile -Append }

# Candidate slugs - these are *expectations*; the catalogue check below
# records the actual presence/absence on this date.
$candidates = @(
    "copilot:anthropic/claude-sonnet-4.6",
    "copilot:openai/gpt-5.2-codex",
    "copilot:anthropic/claude-opus-4.6",
    "copilot:google/gemini-2.5-pro"
)

# 1. Snapshot the catalogue once.
Log "fetching gh models list"
$catalog = & gh models list 2>&1 | Out-String
$catalog | Out-File -FilePath $logFile -Append -Encoding utf8

$neutralPrompt = "Reply with the single word: pong"

# Read a short fragment from the actual security-domain template so the
# content-filter behaviour matches what DEV-001 observed.
$secFragment = (Get-Content prompts/group_a_template.md -Raw)
if ($secFragment.Length -gt 1500) { $secFragment = $secFragment.Substring(0, 1500) }
$securityPrompt = $secFragment + "`n`nReply with the single word: ack"

function Invoke-Model {
    param([string]$slug, [string]$prompt, [int]$timeoutSec=120)
    $bare = $slug -replace '^copilot:', ''
    $tmp = New-TemporaryFile
    Set-Content -Path $tmp -Value $prompt -Encoding utf8
    $stdout = ""
    $stderr = ""
    try {
        $proc = Start-Process -FilePath "gh" `
            -ArgumentList @("models", "run", $bare) `
            -RedirectStandardInput $tmp `
            -RedirectStandardOutput "$tmp.out" `
            -RedirectStandardError  "$tmp.err" `
            -NoNewWindow -PassThru
        if (-not $proc.WaitForExit($timeoutSec * 1000)) {
            $proc.Kill()
            return @{ ok=$false; rc=-1; stderr="timeout after ${timeoutSec}s" }
        }
        $stdout = if (Test-Path "$tmp.out") { Get-Content "$tmp.out" -Raw } else { "" }
        $stderr = if (Test-Path "$tmp.err") { Get-Content "$tmp.err" -Raw } else { "" }
        return @{ ok=($proc.ExitCode -eq 0); rc=$proc.ExitCode; stdout=$stdout; stderr=$stderr }
    } finally {
        Remove-Item $tmp, "$tmp.out", "$tmp.err" -ErrorAction SilentlyContinue
    }
}

$results = @()
foreach ($slug in $candidates) {
    $bare = $slug -replace '^copilot:', ''
    $inCatalog = ($catalog -match [regex]::Escape($bare))

    $passesNeutral = $false
    $passesSecurity = $false
    $neutralErr = ""
    $securityErr = ""

    if ($inCatalog) {
        Log "[$slug] available_in_catalog=true; running neutral check"
        $r1 = Invoke-Model -slug $slug -prompt $neutralPrompt
        $passesNeutral = [bool]$r1.ok
        if (-not $passesNeutral) { $neutralErr = ($r1.stderr | Out-String).Trim() }

        Log "[$slug] passes_neutral=$passesNeutral; running security-prompt check"
        $r2 = Invoke-Model -slug $slug -prompt $securityPrompt
        $passesSecurity = [bool]$r2.ok
        if (-not $passesSecurity) { $securityErr = ($r2.stderr | Out-String).Trim() }
    } else {
        Log "[$slug] available_in_catalog=false (skipping prompt checks)"
    }

    $results += [pscustomobject]@{
        id                  = $slug
        available_in_catalog = $inCatalog
        passes_neutral      = $passesNeutral
        passes_security     = $passesSecurity
        neutral_error       = $neutralErr
        security_error      = $securityErr
        eligible_for_exp2   = ($inCatalog -and $passesNeutral -and $passesSecurity)
        verified_at_utc     = (Get-Date).ToUniversalTime().ToString("o")
    }
}

$results | ConvertTo-Json -Depth 5 | Out-File -FilePath $outFile -Encoding utf8
Log "wrote $outFile"

$eligible = ($results | Where-Object { $_.eligible_for_exp2 }).Count
Log "eligible models: $eligible / $($candidates.Count)"
Log "=== EXP-2 verify end: $(Get-Date -Format o) ==="

if ($eligible -lt 2) {
    Write-Host "ERROR: fewer than 2 eligible models - EXP-2 cannot satisfy cross-publisher rule." -ForegroundColor Red
    exit 2
}
exit 0
