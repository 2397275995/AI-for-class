@echo off
set "NODE=C:\Program Files\nodejs\node.exe"
"%NODE%" "%~dp0node_modules\vite\bin\vite.js" build %*
