@echo off
title Delete Environment & Dependencies
cls
echo =======================================================================
echo   CLEAN ENVIRONMENT SCRIPT
echo =======================================================================
echo.
echo WARNING: This will permanently delete the isolated virtual environment (.venv)
echo and all installed Python dependencies at once.
echo.
set /p CONFIRM="Are you sure you want to delete .venv? (Y/N): "
if /i "%CONFIRM%"=="Y" (
    echo.
    echo Removing .venv directory...
    rmdir /s /q .venv
    echo [SUCCESS] Virtual environment (.venv) has been completely deleted.
) else (
    echo [ABORTED] Operation canceled. Environment was not deleted.
)
echo.
pause
