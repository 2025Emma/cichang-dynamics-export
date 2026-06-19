# Retry a specific page that failed to load
# Usage: powershell -ExecutionPolicy Bypass -File retry_page.ps1 -SessionName <name> -OutputDir <dir> -TargetPage <N> -CurrentPage <current_before_target>

param(
    [string]$SessionName = "cichang_export",
    [string]$OutputDir = "",
    [int]$TargetPage = 0,
    [int]$CurrentPage = 0
)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($CurrentPage -gt 0 -and $TargetPage -gt $CurrentPage) {
    # Need to navigate forward from current page
    $clickNextJs = Join-Path $scriptDir "click_next.js"
    for ($j = $CurrentPage; $j -lt $TargetPage; $j++) {
        Write-Host ("Navigating to page " + ($j + 1) + "...")
        $jsContent = [System.IO.File]::ReadAllText($clickNextJs, [System.Text.Encoding]::UTF8)
        $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($jsContent))
        agent-browser --session $SessionName eval -b $b64 | Out-Null
        Start-Sleep -Seconds 2
    }
}

# Extra long wait for the target page
Start-Sleep -Seconds 5

# Save
$pad = "$TargetPage".PadLeft(3, '0')
$outFile = Join-Path $OutputDir ("page_" + $pad + ".txt")
agent-browser --session $SessionName get text body > $outFile

if (Test-Path $outFile) {
    $size = (Get-Item $outFile).Length
    Write-Host ("Page " + $TargetPage + " retried: " + $size + " chars")
} else {
    Write-Host ("Page " + $TargetPage + " retry failed!")
}
