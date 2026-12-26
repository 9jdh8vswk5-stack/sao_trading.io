@echo off
cd /d "%~dp0"
.venv\Scripts\python tests\test_jobs.py
.venv\Scripts\python tests\test_lecturer.py
.venv\Scripts\python tests\test_lipsync.py
.venv\Scripts\python tests\test_pipeline.py
pause
