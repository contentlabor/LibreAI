$ErrorActionPreference = 'Stop'

function Fail([string]$Message) {
    Write-Host "FAIL: $Message" -ForegroundColor Red
    exit 1
}

function Info([string]$Message) {
    Write-Host "[pre-commit] $Message"
}

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Push-Location $repoRoot

try {
    Info "Running pre-commit checks from $repoRoot"

    $requiredFiles = @(
        'PROJECT_BLUEPRINT.md',
        'BACKLOG.md',
        'ADR/0001-control-layer-boundary.md',
        '.env.example',
        'docker-compose.yml'
    )

    foreach ($relativePath in $requiredFiles) {
        if (-not (Test-Path -LiteralPath $relativePath)) {
            Fail "Required file missing: $relativePath"
        }
    }

    Info "Required files check passed"

    $stagedFiles = @(git diff --cached --name-only --diff-filter=ACMR 2>$null)
    if ($LASTEXITCODE -ne 0) {
        Fail 'Unable to read staged files. Is this a git repository?'
    }

    foreach ($file in $stagedFiles) {
        $normalized = ($file -replace '\\', '/').ToLowerInvariant()
        $name = [System.IO.Path]::GetFileName($normalized)

        if ($name -eq '.env') {
            Fail "Staged secret-like file blocked: $file"
        }

        if ($name -like '*.pem' -or $name -like '*.key' -or $name -like 'id_rsa*') {
            Fail "Staged secret-like file blocked: $file"
        }
    }

    Info "Secrets guard passed"

    Info 'Running python syntax sanity: python -m compileall apps/control_layer/app'
    & python -m compileall apps/control_layer/app | Out-Host
    if ($LASTEXITCODE -ne 0) {
        Fail 'Python compileall check failed for apps/control_layer/app'
    }

    $apiPath = 'apps/control_layer/app'
    $apiMatch = Get-ChildItem -Path $apiPath -Recurse -File |
        Select-String -SimpleMatch '/v1/chat/completions' -List |
        Select-Object -First 1

    if (-not $apiMatch) {
        Fail "API presence check failed: '/v1/chat/completions' not found under $apiPath"
    }

    Info "API presence check passed in $($apiMatch.Path)"
    Write-Host 'PASS: pre-commit checks succeeded' -ForegroundColor Green
    exit 0
}
catch {
    Fail $_.Exception.Message
}
finally {
    Pop-Location
}

