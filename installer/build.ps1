# Builds the Windows desktop app and its installer.
#
#   powershell -ExecutionPolicy Bypass -File installer\build.ps1
#
# Needs on this (the developer's) machine: uv, Node.js/npm, and Inno Setup 6 for the installer.
# Output:
#   dist\InvoiceManager\InvoiceManager.exe          the app folder (runs as is)
#   dist\installer\InvoiceManager-Setup-<ver>.exe   the installer to give to the client
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }
function Run($exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe $($arguments -join ' ') failed (exit $LASTEXITCODE)" }
}

$Version = (Select-String -Path pyproject.toml -Pattern '^version\s*=\s*"(.+)"').Matches[0].Groups[1].Value
Write-Host "Invoice Manager $Version"

Step "Building the frontend"
Push-Location frontend
try {
    if (-not (Test-Path node_modules)) { Run npm @("ci") }
    Run npm @("run", "build")
} finally { Pop-Location }

Step "Installing Python packages"
Run uv @("sync", "--group", "build")

Step "Packaging the app (PyInstaller)"
Run uv @("run", "--group", "build", "pyinstaller", "installer\invoice-manager.spec",
    "--noconfirm", "--clean", "--distpath", "dist", "--workpath", "build\pyinstaller")
$Exe = Join-Path $Root "dist\InvoiceManager\InvoiceManager.exe"
if (-not (Test-Path $Exe)) { throw "PyInstaller did not produce $Exe" }

Step "Building the installer (Inno Setup)"
$Iscc = @(
    (Get-Command iscc.exe -ErrorAction SilentlyContinue).Source,
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1

if (-not $Iscc) {
    Write-Host "Inno Setup 6 not found, so no installer was made." -ForegroundColor Yellow
    Write-Host "Install it (winget install JRSoftware.InnoSetup) and run this script again."
    Write-Host "The app itself is ready in dist\InvoiceManager\."
    exit 0
}
Run $Iscc @("/Q", "/DAppVersion=$Version", "installer\invoice-manager.iss")

$Setup = Join-Path $Root "dist\installer\InvoiceManager-Setup-$Version.exe"
Write-Host "`nDone: $Setup" -ForegroundColor Green
