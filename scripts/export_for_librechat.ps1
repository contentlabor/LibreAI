$repoRoot = Get-Location
$outputDir = Join-Path $repoRoot '_lc_upload'

$sources = @(
    @{ In = 'PROJECT_BLUEPRINT.md'; Out = 'PROJECT_BLUEPRINT.txt' },
    @{ In = 'PROJECT_INSTRUCTIONS.md'; Out = 'PROJECT_INSTRUCTIONS.txt' },
    @{ In = 'STATUS.md'; Out = 'STATUS.txt' },
    @{ In = 'BACKLOG.md'; Out = 'BACKLOG.txt' },
    @{ In = 'ADR/0001-control-layer-boundary.md'; Out = 'ADR_0001.txt' }
)

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (-not (Test-Path $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir | Out-Null
}

$generated = @()
$sections = @()

foreach ($entry in $sources) {
    $sourcePath = Join-Path $repoRoot $entry.In
    if (-not (Test-Path $sourcePath)) {
        throw "Missing source file: $($entry.In)"
    }

    $content = Get-Content -Path $sourcePath -Raw
    $targetPath = Join-Path $outputDir $entry.Out
    [System.IO.File]::WriteAllText($targetPath, $content, $utf8NoBom)
    $generated += $targetPath

    $sections += @(
        "==============================",
        "$($entry.In)",
        "==============================",
        "",
        $content.TrimEnd(),
        ""
    )
}

$combinedPath = Join-Path $outputDir 'LC_PROJECT_CONTEXT.txt'
$combinedContent = ($sections -join "`r`n").TrimEnd() + "`r`n"
[System.IO.File]::WriteAllText($combinedPath, $combinedContent, $utf8NoBom)
$generated += $combinedPath

Write-Host "Generated $($generated.Count) files in _lc_upload/:"
foreach ($file in $generated) {
    Write-Host "- $([System.IO.Path]::GetFileName($file))"
}
