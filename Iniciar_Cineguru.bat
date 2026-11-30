@echo off
setlocal
cd /d "%~dp0"
title CineGuru - Instalador y ejecutor

echo ==========================================
echo              CINEGURU
echo ==========================================
echo.

REM Requiere Python 3.12
py -3.12 --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Instala Python 3.12 desde https://www.python.org/downloads/
    echo Durante la instalacion marca "Add Python to PATH".
    pause
    exit /b 1
)

REM Crear entorno virtual si no existe
if not exist ".venv\Scripts\python.exe" (
    echo [1/5] Creando entorno virtual...
    py -3.12 -m venv .venv
    if errorlevel 1 goto error
)

REM Comprobar que el entorno sea Python 3.12
.venv\Scripts\python.exe -c "import sys; assert sys.version_info[:2] == (3,12)" >nul 2>&1
if errorlevel 1 (
    echo ERROR: La carpeta .venv existente no usa Python 3.12.
    echo Cierra CineGuru, elimina la carpeta .venv y vuelve a ejecutar este archivo.
    pause
    exit /b 1
)

REM Instalar dependencias solo la primera vez o si falta PyTorch
if not exist ".venv\cineguru_instalado.txt" goto instalar
.venv\Scripts\python.exe -c "import torch, streamlit, chromadb, sentence_transformers" >nul 2>&1
if errorlevel 1 goto instalar
goto comprobar_ollama

:instalar
echo.
echo [2/5] Actualizando pip...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto error

echo.
echo [3/5] Instalando PyTorch CPU desde el indice oficial...
.venv\Scripts\python.exe -m pip install "torch==2.15.0" --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
if errorlevel 1 goto error

echo.
echo [4/5] Instalando dependencias de CineGuru...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error

echo Instalado > ".venv\cineguru_instalado.txt"

:comprobar_ollama
echo.
echo [5/5] Comprobando Ollama...
where ollama >nul 2>&1
if errorlevel 1 (
    echo ERROR: Ollama no esta instalado.
    echo Instala Ollama desde https://ollama.com/download/windows
    pause
    exit /b 1
)

ollama list | findstr /I "qwen3.5:4b" >nul 2>&1
if errorlevel 1 (
    echo No se encontro qwen3.5:4b. Se descargara ahora.
    echo La descarga puede tardar varios minutos y requiere Internet.
    ollama pull qwen3.5:4b
    if errorlevel 1 goto error
)

echo.
echo Iniciando CineGuru...
echo La primera ejecucion puede descargar el modelo de embeddings.
echo.
.venv\Scripts\python.exe iniciar_cineguru.py
pause
exit /b 0

:error
echo.
echo ERROR durante la preparacion de CineGuru.
echo Revisa la conexion a Internet y el mensaje de error anterior.
pause
exit /b 1
