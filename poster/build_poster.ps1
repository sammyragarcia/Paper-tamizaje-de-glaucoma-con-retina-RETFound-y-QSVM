# Exporta poster/poster.html a PDF A0 (841 x 1189 mm) con Chrome sin interfaz.
#   pwsh poster/build_poster.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$chrome = @("C:\Program Files\Google\Chrome\Application\chrome.exe",
            "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$html = "file:///" + ((Join-Path $here "poster.html") -replace "\\", "/")
$pdf = Join-Path $here "POSTER_GRUPO_13.pdf"
$profile = Join-Path $env:TEMP "chrome-poster"   # own profile: works even if Chrome is open
$args = @("--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=$profile",
          "--virtual-time-budget=15000", "--print-to-pdf=$pdf", $html)
Start-Process -FilePath $chrome -ArgumentList $args -Wait -NoNewWindow | Out-Null
Write-Output "PDF: $pdf"
