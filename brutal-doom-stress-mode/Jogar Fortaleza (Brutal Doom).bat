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
start "" gzdoom.exe -iwad DOOM2.WAD -file brutalv21.pk3 fortaleza.pk3 %MUSIC% +map FORTE01
