@echo off
setlocal
cd /d "%~dp0"
set "APP=dist\Atlas.exe"
if exist "%APP%" (
    start "" "%APP%"
    exit /b 0
)
where dotnet >nul 2>nul
if errorlevel 1 (
    echo .NET 10 SDK nao encontrado.
    pause
    exit /b 1
)
dotnet run --project "desktop\Atlas.Desktop.csproj" -c Release
