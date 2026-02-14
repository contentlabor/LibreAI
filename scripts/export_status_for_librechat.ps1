$statusPath = Join-Path (Get-Location) 'STATUS.md'
$outputPath = Join-Path (Get-Location) 'STATUS.txt'

$content = Get-Content -Path $statusPath -Raw
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($outputPath, $content, $utf8NoBom)

Write-Host 'Exported STATUS.md to STATUS.txt (UTF-8 without BOM).'
