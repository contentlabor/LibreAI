$ErrorActionPreference = 'Stop'

function Info([string]$Message) {
    Write-Host "[hooks] $Message"
}

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$sourceHook = Join-Path $repoRoot "scripts/githooks/pre-commit"
$gitHooksDir = Join-Path $repoRoot ".git/hooks"
$targetHook = Join-Path $gitHooksDir "pre-commit"

if (-not (Test-Path -LiteralPath (Join-Path $repoRoot ".git"))) {
    Write-Host "FAIL: .git directory not found. Run from a git repository root." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $sourceHook)) {
    Write-Host "FAIL: source hook not found at $sourceHook" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $gitHooksDir)) {
    New-Item -ItemType Directory -Path $gitHooksDir -Force | Out-Null
}

Copy-Item -LiteralPath $sourceHook -Destination $targetHook -Force
Info "Installed hook to $targetHook"

try {
    & git update-index --chmod=+x -- "$targetHook" 2>$null | Out-Null
} catch {
    # Best-effort only on Windows.
}

if (Get-Command chmod -ErrorAction SilentlyContinue) {
    try {
        & chmod +x "$targetHook" 2>$null
    } catch {
        # Best-effort only.
    }
}

Write-Host "PASS: git pre-commit hook installed at $targetHook" -ForegroundColor Green
exit 0

