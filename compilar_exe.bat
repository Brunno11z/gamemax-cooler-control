@echo off
chcp 65001 > nul
title Compilador GameMax Air Cooler Control
echo ========================================================
echo   GAMEMAX AIR COOLER CONTROL - COMPILAÇÃO DE EXECUTÁVEL
echo ========================================================
echo.
echo [1/3] Verificando e instalando dependências...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERRO] Falha ao instalar dependências.
    pause
    exit /b %errorlevel%
)

echo.
echo [2/3] Compilando executável com PyInstaller...
pyinstaller --noconfirm --onedir --windowed ^
    --name "GameMaxControl" ^
    --icon "assets/AppLogo.ico" ^
    --add-data "assets;assets" ^
    --add-data "assets/LibreHardwareMonitorLib.dll;." ^
    --add-data "assets/hidapi.dll;." ^
    main.py

if %errorlevel% neq 0 (
    echo [ERRO] Falha na compilação do executável.
    pause
    exit /b %errorlevel%
)

echo.
echo [3/3] Sucesso!
echo Executável gerado na pasta: dist\GameMaxControl\GameMaxControl.exe
echo.
echo Pressione qualquer tecla para abrir a pasta do executável...
pause > nul
explorer dist\GameMaxControl
