@echo off
title Clinical AI & Blockchain Governance System
cls
echo =======================================================================
echo   CLINICAL AI & BLOCKCHAIN GOVERNANCE SYSTEM
echo   BioBERT v1.1 • MIMIC-IV-ED ML Ensemble • Blockchain Stream Ledger
echo =======================================================================
echo.
echo Launching Application via isolated virtual environment (.venv)...
echo.
.\.venv\Scripts\python.exe run_app.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Application exited with error code %ERRORLEVEL%.
    pause
)
