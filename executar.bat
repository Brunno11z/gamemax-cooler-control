@echo off
chcp 65001 > nul
title GameMax Air Cooler Control
echo Iniciando GameMax Air Cooler Control...
python main.py
if %errorlevel% neq 0 (
    echo.
    echo Ocorreu um erro ao iniciar. Instalando dependências...
    pip install -r requirements.txt
    python main.py
)
