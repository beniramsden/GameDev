@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem A Launcher install registers its directory here. UE_55_ROOT takes priority.
if not defined UE_55_ROOT (
    for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.5" /v InstalledDirectory 2^>nul') do (
        if /I "%%A"=="REG_SZ" set "UE_55_ROOT=%%B"
    )
)
if not defined UE_55_ROOT set "UE_55_ROOT=%ProgramFiles%\Epic Games\UE_5.5"
set "FW_PYTHON=%UE_55_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe"
if not exist "%FW_PYTHON%" (
    echo Unreal Engine 5.5 or its bundled Python was not found.
    echo Set UE_55_ROOT to the folder containing Engine. See BUILD.md.
    set "RESULT=1"
    goto finish
)
"%FW_PYTHON%" -X utf8 "%~dp0Tools\build_windows.py" %*
set "RESULT=%ERRORLEVEL%"
:finish
if "%~1"=="" if not defined CI pause
exit /b %RESULT%
