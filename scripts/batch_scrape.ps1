# Batch scrape cichang.net community dynamics
# Usage: powershell -ExecutionPolicy Bypass -File batch_scrape.ps1 -SessionName <name> -OutputDir <dir> -MaxPages <N>

param(
    [string]$SessionName = "cichang_export",
    [string]$OutputDir = "",
    [int]$MaxPages = 50
)

$ErrorActionPreference = "Stop"

if ($OutputDir -eq "") {
    $OutputDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}

Write-Host ("=== Cichang Dynamics Export ===")
Write-Host ("Session: " + $SessionName)
Write-Host ("Output: " + $OutputDir)
Write-Host ("MaxPages: " + $MaxPages)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$clickNextJs = Join-Path $scriptDir "click_next.js"
$checkPageJs = Join-Path $scriptDir "check_page.js"

for ($i = 2; $i -le $MaxPages; $i++) {
    Write-Host ("`n--- Page " + $i + " ---")

    # Read and encode click_next.js
    $jsContent = [System.IO.File]::ReadAllText($clickNextJs, [System.Text.Encoding]::UTF8)
    $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($jsContent))

    # Click next page
    $clickResult = agent-browser --session $SessionName eval -b $b64
    Write-Host ("Click result: " + $clickResult)

    if ($clickResult -match 'disabled|not found') {
        Write-Host "Reached last page or no more pages. Stopping."
        break
    }

    # Wait for page render
    Start-Sleep -Seconds 4

    # Check current page number
    $checkContent = [System.IO.File]::ReadAllText($checkPageJs, [System.Text.Encoding]::UTF8)
    $checkB64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($checkContent))
    $pageInfo = agent-browser --session $SessionName eval -b $checkB64
    Write-Host ("Current: " + $pageInfo)

    # Save page content
    $pad = "$i".PadLeft(3, '0')
    $outFile = Join-Path $OutputDir ("page_" + $pad + ".txt")
    agent-browser --session $SessionName get text body > $outFile

    if (Test-Path $outFile) {
        $size = (Get-Item $outFile).Length
        $firstLine = (Get-Content $outFile -Encoding UTF8 -TotalCount 1)
        Write-Host ("Saved: " + $size + " chars | First: " + $firstLine.Substring(0, [Math]::Min(50, $firstLine.Length)))
    } else {
        Write-Host "WARNING: Output file not created!"
    }
}

Write-Host "`n=== Batch scrape complete ==="
