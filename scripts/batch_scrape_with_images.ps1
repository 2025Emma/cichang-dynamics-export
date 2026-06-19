# Enhanced batch scrape: saves both text content AND image URLs per page
# Usage: powershell -ExecutionPolicy Bypass -File batch_scrape_with_images.ps1 -SessionName <name> -OutputDir <dir> -MaxPages <N>

param(
    [string]$SessionName = "cichang_export",
    [string]$OutputDir = "",
    [int]$MaxPages = 50
)

$ErrorActionPreference = "Stop"

if ($OutputDir -eq "") {
    $OutputDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}

Write-Host ("=== Cichang Dynamics Export (with images) ===")
Write-Host ("Session: " + $SessionName)
Write-Host ("Output: " + $OutputDir)
Write-Host ("MaxPages: " + $MaxPages)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$clickNextJs = Join-Path $scriptDir "click_next.js"
$checkPageJs = Join-Path $scriptDir "check_page.js"
$extractImagesJs = Join-Path $scriptDir "extract_images.js"

# Step 1: Save page 1
Write-Host "`n--- Saving Page 1 ---"
$pageFile = Join-Path $OutputDir "page_001.txt"
$imgJsonFile = Join-Path $OutputDir "page_images_001.json"
agent-browser --session $SessionName get text body > $pageFile

# Extract images from page 1
$extJs = [System.IO.File]::ReadAllText($extractImagesJs, [System.Text.Encoding]::UTF8)
$extB64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($extJs))
$imgResult = agent-browser --session $SessionName eval -b $extB64
# Write raw result (will be cleaned up later by download_images.py)
[System.IO.File]::WriteAllText($imgJsonFile, $imgResult, [System.Text.Encoding]::UTF8)

if (Test-Path $pageFile) {
    Write-Host ("Page 1 text: " + (Get-Item $pageFile).Length + " chars")
}
if (Test-Path $imgJsonFile) {
    Write-Host ("Page 1 images: saved to " + $imgJsonFile)
}

# Step 2: Loop through remaining pages
for ($i = 2; $i -le $MaxPages; $i++) {
    Write-Host ("`n--- Page " + $i + " ---")

    # Click next
    $jsContent = [System.IO.File]::ReadAllText($clickNextJs, [System.Text.Encoding]::UTF8)
    $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($jsContent))
    $clickResult = agent-browser --session $SessionName eval -b $b64
    Write-Host ("Click: " + $clickResult)

    if ($clickResult -match 'disabled|not found') {
        Write-Host "Reached last page. Stopping."
        break
    }

    # Wait for render
    Start-Sleep -Seconds 4

    # Check page number
    $chkContent = [System.IO.File]::ReadAllText($checkPageJs, [System.Text.Encoding]::UTF8)
    $chkB64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($chkContent))
    $pageInfo = agent-browser --session $SessionName eval -b $chkB64
    Write-Host ("Current: " + $pageInfo)

    # Save text
    $pad = "$i".PadLeft(3, '0')
    $outFile = Join-Path $OutputDir ("page_" + $pad + ".txt")
    agent-browser --session $SessionName get text body > $outFile

    # Save image URLs
    $imgOut = Join-Path $OutputDir ("page_images_" + $pad + ".json")
    $extB64_2 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($extJs))
    $imgR = agent-browser --session $SessionName eval -b $extB64_2
    [System.IO.File]::WriteAllText($imgOut, $imgR, [System.Text.Encoding]::UTF8)

    if (Test-Path $outFile) {
        $sz = (Get-Item $outFile).Length
        $firstLine = (Get-Content $outFile -Encoding UTF8 -TotalCount 1)
        Write-Host ("Text: " + $sz + " chars | First: " + $firstLine.Substring(0, [Math]::Min(40, $firstLine.Length)))
    }
    if (Test-Path $imgOut) {
        Write-Host ("Images: " + $imgOut)
    }
}

Write-Host "`n=== Batch scrape complete ==="
