@echo off
setlocal
cd /d "%~dp0"

title AI Assistant - dev server

rem ---- 1. 找一个装了依赖的 Python 解释器 ----
set "PYEXE="
if exist "C:\Users\wei\AppData\Local\Programs\Python\Python311\python.exe" (
    set "PYEXE=C:\Users\wei\AppData\Local\Programs\Python\Python311\python.exe"
)
if not defined PYEXE (
    where py >nul 2>nul && set "PYEXE=py -3"
)
if not defined PYEXE (
    set "PYEXE=python"
)

%PYEXE% -c "import fastapi, uvicorn, openai, sqlalchemy" >nul 2>nul
if errorlevel 1 goto install
goto run

rem ---- 2. 依赖不全时，直接用依赖清单装一遍 ----
:install
echo [INFO] Dependencies missing, installing from requirements.txt ...
echo.
%PYEXE% -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 goto fail
echo.

rem ---- 3. 启动服务 ----
:run
echo.
echo   AI Assistant  -^>  http://127.0.0.1:8000
echo   Press Ctrl+C to stop
echo.
%PYEXE% -m uvicorn main:app --reload
set "CODE=%ERRORLEVEL%"
echo.
echo [INFO] Server stopped (exit code %CODE%).
pause
exit /b %CODE%

:fail
echo.
echo [ERROR] pip install failed. Check your network / proxy and try again.
pause
exit /b 1
