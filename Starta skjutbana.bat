@echo off
rem Dubbelklicka på den här filen för att starta skjutbanan.
cd /d "%~dp0"
py skjutbana.py
if errorlevel 1 pause
