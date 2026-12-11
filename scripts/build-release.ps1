$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "== Atlas release build ==" -ForegroundColor Cyan
python --version
dotnet --version

python -m pip install -r requirements.txt -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }

if (Test-Path ".\dist") {
    Remove-Item ".\dist" -Recurse -Force
}
New-Item ".\dist" -ItemType Directory -Force | Out-Null

Write-Host "Publishing WPF desktop app..." -ForegroundColor Cyan
dotnet publish ".\desktop\Atlas.Desktop.csproj" -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -p:DebugType=None -p:DebugSymbols=false -o ".\dist"
if ($LASTEXITCODE -ne 0) { throw "dotnet publish failed with exit code $LASTEXITCODE" }

New-Item ".\dist\engine" -ItemType Directory -Force | Out-Null
Write-Host "Building bundled Python engine..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm --clean --onefile --name atlas-engine --collect-all reportlab --distpath ".\dist\engine" --workpath ".\build\pyinstaller" --specpath ".\build" ".\atlas_bridge.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }

if (!(Test-Path ".\dist\Atlas.exe")) { throw "Atlas.exe was not generated." }
if (!(Test-Path ".\dist\engine\atlas-engine.exe")) { throw "Bundled Python engine was not generated." }

Write-Host "Checking bundled engine protocol..." -ForegroundColor Cyan
$engineOutput = '{"command":"health"}' | & ".\dist\engine\atlas-engine.exe"
if ($LASTEXITCODE -ne 0) { throw "Bundled engine health check failed with exit code $LASTEXITCODE" }
try {
    $health = ($engineOutput -join "`n") | ConvertFrom-Json -ErrorAction Stop
} catch {
    throw "Bundled engine returned invalid JSON: $($_.Exception.Message)"
}
if (-not $health.ok -or $health.data.protocol_version -ne 1) {
    throw "Bundled engine health check returned an incompatible protocol."
}

New-Item ".\artifacts" -ItemType Directory -Force | Out-Null
$Archive = ".\artifacts\Atlas-Windows-x64.zip"
if (Test-Path $Archive) { Remove-Item $Archive -Force }
Compress-Archive -Path ".\dist\*" -DestinationPath $Archive -CompressionLevel Optimal
if (!(Test-Path $Archive)) { throw "Release archive was not generated." }

Write-Host ""
Write-Host "Release ready: $Root\dist" -ForegroundColor Green
Write-Host "GitHub release archive: $Root\artifacts\Atlas-Windows-x64.zip" -ForegroundColor Green
Get-ChildItem ".\dist" -Recurse -File | Select-Object FullName, Length
Get-Item $Archive | Select-Object FullName, Length
