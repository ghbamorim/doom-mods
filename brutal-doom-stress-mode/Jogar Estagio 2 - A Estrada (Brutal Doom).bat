@echo off
cd /d "%~dp0"
rem Recompila o mod a partir do codigo do branch atual (leva menos de 1 segundo).
where python >nul 2>nul
if errorlevel 1 goto sem_python
python fortaleza_src\gerar_mapa.py >nul
if errorlevel 1 (
    echo Falha ao gerar fortaleza.pk3. Veja o erro acima.
    pause
    exit /b 1
)
goto jogar
:sem_python
if exist fortaleza.pk3 goto jogar
echo Python nao encontrado e fortaleza.pk3 nao existe. Instale o Python 3 e tente de novo.
pause
exit /b 1
:jogar
set MUSIC=
if exist fortaleza_music.pk3 set MUSIC=fortaleza_music.pk3
set "JOGO=%~dp0..\jogo"
if not exist "%JOGO%\gzdoom.exe" (
    echo Pasta do jogo nao encontrada: %JOGO%
    echo Coloque o GZDoom, o DOOM2.WAD e o brutalv21.pk3 na pasta "jogo" ao lado das pastas dos mods.
    pause
    exit /b 1
)
start "" "%JOGO%\gzdoom.exe" -iwad "%JOGO%\DOOM2.WAD" -file "%JOGO%\brutalv21.pk3" fortaleza.pk3 %MUSIC% +map FORTE02
