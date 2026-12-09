@echo off
setlocal
title Examen - Canchas
cd /d "%~dp0"

set PY=python
where python >nul 2>nul
if errorlevel 1 set PY=py
where %PY% >nul 2>nul
if errorlevel 1 goto sin_python
rem Node: si npm no esta en el PATH, buscarlo donde suele instalarse
where npm >nul 2>nul
if not errorlevel 1 goto hay_node
call :agregar_node "%NVM_SYMLINK%"
call :agregar_node "%ProgramFiles%\nodejs"
call :agregar_node "%ProgramFiles(x86)%\nodejs"
call :agregar_node "%LOCALAPPDATA%\Programs\nodejs"
call :agregar_node "%USERPROFILE%\nodejs"
where npm >nul 2>nul
if errorlevel 1 goto sin_node
echo Node.js encontrado fuera del PATH, se agrego para esta ejecucion.

:hay_node

if exist "backend\.env" goto venv
copy "backend\.env.example" "backend\.env" >nul
echo Se creo backend\.env con usuario postgres y clave postgres.
echo Si tu PostgreSQL usa otra clave, cambiala en backend\.env y volve a correr este archivo.
echo.

:venv
if exist "backend\venv\Scripts\python.exe" goto back
echo Creando el entorno virtual de Python e instalando dependencias, solo la primera vez...
%PY% -m venv backend\venv
if errorlevel 1 goto error_venv
backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto error_pip

:back
echo Levantando backend en http://localhost:8000 ...
start "Backend - Examen" /D "%~dp0backend" cmd /k venv\Scripts\python.exe -m uvicorn src.app:app --reload --port 8000

if exist "frontend\node_modules" goto front
echo Instalando dependencias del frontend, solo la primera vez...
pushd frontend
call npm install
popd

:front
echo Levantando frontend en http://localhost:3000 ...
start "Frontend - Examen" /D "%~dp0frontend" cmd /k npm run dev

echo Esperando a que arranquen...
timeout /t 12 /nobreak >nul
start "" http://localhost:3000
start "" http://localhost:8000/docs

echo.
echo Listo. Para frenar todo, cerrar las ventanas "Backend - Examen" y "Frontend - Examen".
pause
exit /b 0

:sin_python
echo No se encontro Python. Instalar Python 3.12: https://www.python.org/downloads/
pause
exit /b 1

:sin_node
echo No se encontro Node.js (npm).
echo  - Si recien lo instalaste: cerra sesion o reinicia la PC y volve a probar.
echo  - Si no: instalar Node 20 o superior desde https://nodejs.org (dejar tildado "Add to PATH").
echo  - Si usas nvm: correr "nvm use" con alguna version instalada.
pause
exit /b 1

:agregar_node
if "%~1"=="" exit /b 0
if exist "%~1\npm.cmd" set "PATH=%~1;%PATH%"
exit /b 0

:error_venv
echo No se pudo crear el entorno virtual de Python.
pause
exit /b 1

:error_pip
echo Fallo la instalacion de dependencias de Python. Revisar el error de arriba.
rmdir /s /q backend\venv
pause
exit /b 1
