@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "output=reproduced"
set "view=--open-report"
if /I "%~1"=="--local" set "output=..\results"
if /I "%~1"=="--batch" set "view="
if /I "%~2"=="--batch" set "view="
where.exe python >nul 2>&1
if errorlevel 1 (
    py -3 -B -X utf8 reproduce.py --output "%output%" %view%
) else (
    python -B -X utf8 reproduce.py --output "%output%" %view%
)
if errorlevel 1 goto failed
popd
exit /b 0
:failed
echo Reproduction failed. Check the error above. Python 3.9 or later is required.
if defined view pause
popd
exit /b 1
