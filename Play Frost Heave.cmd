@echo off
title Frost Heave
cd /d "%~dp0"
node tools\play.mjs
if errorlevel 1 pause
