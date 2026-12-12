@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0jogo"
title Brutal Doom Coop (Coop Finder)

set "BASE=-iwad DOOM2.WAD -file brutalv21.pk3 coopfinder.pk3"

:menu
cls
echo ==============================================
echo    BRUTAL DOOM - COOPERATIVO (Coop Finder)
echo ==============================================
echo.
echo   1) Hospedar partida (eu sou o anfitriao)
echo   2) Entrar na partida de um amigo
echo   3) Teste local: 2 janelas neste PC
echo   4) Jogar sozinho (para testar teclas/menu)
echo   5) Sair
echo.
set "OP="
set /p "OP=Escolha [1-5]: "
if "%OP%"=="1" goto host
if "%OP%"=="2" goto join
if "%OP%"=="3" goto local
if "%OP%"=="4" goto solo
if "%OP%"=="5" exit /b
goto menu

:askname
set "NOME="
set /p "NOME=Seu nome no jogo (Enter = manter o atual): "
set "NAMEARG="
if not "%NOME%"=="" set NAMEARG=+name "%NOME%"
exit /b

:host
set "N=2"
set /p "N=Quantos jogadores no total, contando voce? [2-8, Enter=2]: "
set "SK=3"
set /p "SK=Dificuldade [1-5, Enter=3]: "
set "MAPA=01"
set /p "MAPA=Mapa inicial [01-32, Enter=01]: "
call :askname
echo.
echo Aguardando %N% jogadores na porta UDP 5029...
echo Os amigos devem escolher a opcao 2 e digitar o seu IP.
start "" gzdoom.exe %BASE% -host %N% -netmode 1 -skill %SK% -warp %MAPA% %NAMEARG%
exit /b

:join
set "IP="
set /p "IP=IP do anfitriao (ex.: 192.168.0.10 ou 26.x.x.x do Radmin): "
if "%IP%"=="" goto join
call :askname
start "" gzdoom.exe %BASE% -join %IP% %NAMEARG%
exit /b

:local
rem Duas janelas, cada uma com sua propria configuracao (jogador1.ini e
rem jogador2.ini), para nao mexer na sua configuracao normal do GZDoom.
start "" gzdoom.exe %BASE% -host 2 -netmode 1 -skill 3 -warp 01 -config jogador1.ini +name Jogador1 +vid_fullscreen 0 +win_w 960 +win_h 540
timeout /t 3 /nobreak >nul
start "" gzdoom.exe %BASE% -join 127.0.0.1 -config jogador2.ini +name Jogador2 +vid_fullscreen 0 +win_w 960 +win_h 540
exit /b

:solo
start "" gzdoom.exe %BASE%
exit /b
