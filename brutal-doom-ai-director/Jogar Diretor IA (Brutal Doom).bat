@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Diretor IA - Brutal Doom
set "JOGO=%~dp0..\jogo"
if not exist "%JOGO%\gzdoom.exe" (
    echo Pasta do jogo nao encontrada: %JOGO%
    echo Coloque o GZDoom, o DOOM2.WAD e o brutalv21.pk3 na pasta "jogo" ao lado das pastas dos mods.
    pause
    exit /b 1
)
where python >nul 2>nul
if errorlevel 1 (
    echo O Diretor IA precisa do Python 3 no PATH.
    pause
    exit /b 1
)
rem Recompila o mod (mapa, zonas dos mapas do DOOM2.WAD e ACS).
python tools\build.py
if errorlevel 1 (
    echo Falha ao gerar aidirector.pk3. Veja o erro acima.
    pause
    exit /b 1
)
if not exist .env echo [aviso] Sem .env: so a IA padrao vai dirigir. Copie .env.example para .env.

echo.
echo ==============================================
echo    DIRETOR IA - BRUTAL DOOM
echo ==============================================
echo   1) Doom 2 desde o MAP01 (Entryway), com o diretor
echo   2) Arena do Diretor (mapa de teste, 4 salas)
echo   3) Outro mapa do Doom 2 (MAP01 a MAP32)
echo.
set "OP=1"
set /p "OP=Escolha [1-3, Enter=1]: "
set "MAPA=MAP01"
if "%OP%"=="2" set "MAPA=DIRIA01"
if "%OP%"=="3" (
    set "N=01"
    set /p "N=Numero do mapa [01-32]: "
    call set "MAPA=MAP%%N%%"
)

echo.
echo   Inimigos originais do mapa:
echo   1) Remover: so os demonios do Diretor (padrao)
echo   2) Manter os do mapa e somar os do Diretor
set "LIMPO=1"
set "INI=1"
set /p "INI=Escolha [1-2, Enter=1]: "
if "%INI%"=="2" set "LIMPO=0"

if not exist runtime mkdir runtime
>runtime\opcoes.cfg echo diretor_limpo %LIMPO%
>runtime\comandos.cfg echo diretor_ping 1
rem O diretor (Python) roda numa janela propria; feche-a para parar.
start "Diretor IA" cmd /k python -m diretor
start "" "%JOGO%\gzdoom.exe" -iwad "%JOGO%\DOOM2.WAD" -file "%JOGO%\brutalv21.pk3" aidirector.pk3 +logfile runtime/gzdoom.log +map %MAPA% +wait 1; exec diretor_boot.cfg
