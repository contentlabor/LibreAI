Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repoRoot = Get-Location
$templatePath = Join-Path $repoRoot 'scripts/_status_template.md'
$statusPath = Join-Path $repoRoot 'STATUS.md'

if (-not (Test-Path $templatePath)) {
    throw 'Run this script from repository root. Missing required file: scripts/_status_template.md'
}

if (-not (Test-Path $statusPath)) {
    throw 'Run this script from repository root. Missing required file: STATUS.md'
}

$gitCheck = & cmd.exe /c 'git rev-parse --is-inside-work-tree' 2>$null
$gitAvailable = ($LASTEXITCODE -eq 0)

function Get-GitOutput {
    param(
        [Parameter(Mandatory = $true)][string[]]$GitArgs
    )

    if (-not $gitAvailable) {
        return @()
    }

    $output = & git @GitArgs 2>$null
    if ($LASTEXITCODE -ne 0) {
        return @()
    }
    return @($output)
}

$date = Get-Date -Format 'yyyy-MM-dd HH:mm:ss K'

$branch = (Get-GitOutput @('rev-parse', '--abbrev-ref', 'HEAD') | Select-Object -First 1)
if ([string]::IsNullOrWhiteSpace($branch)) {
    $branch = if ($gitAvailable) { 'unknown' } else { 'git-unavailable' }
}

$commitsRaw = @(
    Get-GitOutput @('log', '-n', '5', '--date=short', '--pretty=format:- %h %s (%ad)', '--', '.')
)
if ($commitsRaw.Count -eq 0) {
    $commitsRaw = @(
        Get-GitOutput @('log', '-n', '5', '--date=short', '--pretty=format:- %h %s (%ad)')
    )
}
$commits = if ($commitsRaw.Count -gt 0) {
    ($commitsRaw -join "`n")
}
else {
    if ($gitAvailable) { '- No commits found.' } else { '- Git metadata unavailable in current directory.' }
}

$statusRaw = @(
    Get-GitOutput @('status', '--short', '--', '.')
)
$changes = if ($statusRaw.Count -gt 0) {
    ($statusRaw | ForEach-Object { "- $_" }) -join "`n"
}
else {
    if ($gitAvailable) { '- clean working tree' } else { '- Git metadata unavailable in current directory.' }
}

$files24hRaw = @(
    Get-GitOutput @('log', '--since=24 hours ago', '--name-only', '--pretty=format:', '--', '.')
)
if ($files24hRaw.Count -eq 0) {
    $files24hRaw = @(
        Get-GitOutput @('log', '--since=24 hours ago', '--name-only', '--pretty=format:')
    )
}
$files24h = @(
    $files24hRaw |
        ForEach-Object { $_.Trim() } |
        Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
        Select-Object -Unique
)

if ($files24h.Count -gt 0) {
    $filesList = ($files24h | ForEach-Object { "- $_" }) -join "`n"
}
else {
    $fallbackRaw = @(
        Get-GitOutput @('log', '-n', '200', '--name-only', '--pretty=format:', '--', '.')
    )
    if ($fallbackRaw.Count -eq 0) {
        $fallbackRaw = @(
            Get-GitOutput @('log', '-n', '200', '--name-only', '--pretty=format:')
        )
    }
    $fallbackFiles = @(
        $fallbackRaw |
            ForEach-Object { $_.Trim() } |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
            Select-Object -Unique |
            Select-Object -First 20
    )

    $filesList = if ($fallbackFiles.Count -gt 0) {
        ($fallbackFiles | ForEach-Object { "- $_" }) -join "`n"
    }
    else {
        if ($gitAvailable) { '- No changed files found in repository history.' } else { '- Git metadata unavailable in current directory.' }
    }
}

$template = Get-Content -Path $templatePath -Raw
$autoBody = $template
$autoBody = $autoBody.Replace('{{DATE}}', $date)
$autoBody = $autoBody.Replace('{{BRANCH}}', $branch)
$autoBody = $autoBody.Replace('{{COMMITS}}', $commits)
$autoBody = $autoBody.Replace('{{CHANGES}}', $changes)
$autoBody = $autoBody.Replace('{{FILES}}', $filesList)
$autoBody = $autoBody.TrimEnd()

$manualContent = ''
if (Test-Path $statusPath) {
    $existing = Get-Content -Path $statusPath -Raw
    $manualMatch = [regex]::Match(
        $existing,
        '(?s)## Manual notes \(optional\)\s*\r?\n(?<manual>.*)$'
    )

    if ($manualMatch.Success) {
        $manualContent = $manualMatch.Groups['manual'].Value.TrimEnd()
    }
}

$newStatus = @(
    '## Auto-generated (do not edit)'
    ''
    $autoBody
    ''
    '## Manual notes (optional)'
    ''
    $manualContent
) -join "`n"

Set-Content -Path $statusPath -Value ($newStatus.TrimEnd() + "`n")

