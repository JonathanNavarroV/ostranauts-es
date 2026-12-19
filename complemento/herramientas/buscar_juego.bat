@echo off
rem Busca la carpeta de Ostranauts en las bibliotecas de Steam y la deja en JUEGO; si no la encuentra, la pide.
rem Se usa con "call" desde instalar.bat y desinstalar.bat (sin setlocal, para que JUEGO llegue al llamador).
set "JUEGO="
set "STEAM="
rem Sin "for /f ('comando')": cada uno abre un cmd auxiliar, que en Windows Terminal aparece como otra ventana.
set "TMPREG=%TEMP%\ostranauts_es_steam.txt"
reg query "HKCU\Software\Valve\Steam" /v SteamPath >"%TMPREG%" 2>nul
if exist "%TMPREG%" for /f "usebackq skip=2 tokens=2,*" %%a in ("%TMPREG%") do set "STEAM=%%b"
if exist "%TMPREG%" del /q "%TMPREG%"
if not defined STEAM goto :preguntar
set "STEAM=%STEAM:/=\%"
call :probar "%STEAM%"
if defined JUEGO goto :eof
set "VDF=%STEAM%\steamapps\libraryfolders.vdf"
if not exist "%VDF%" goto :preguntar
for /f "usebackq tokens=1,*" %%a in ("%VDF%") do if "%%~a"=="path" call :probar %%b
if defined JUEGO goto :eof

:preguntar
echo No encontré el juego.
set "RUTA="
set /p "RUTA=Pega la ruta de la carpeta que contiene Ostranauts.exe: "
if not defined RUTA goto :eof
call :probar "%RUTA%"
if defined JUEGO goto :eof
echo Esa carpeta no contiene Ostranauts.exe.
goto :preguntar

:probar
if defined JUEGO goto :eof
if "%~1"=="" goto :eof
set "CANDIDATA=%~1"
set "CANDIDATA=%CANDIDATA:\\=\%"
if exist "%CANDIDATA%\Ostranauts.exe" set "JUEGO=%CANDIDATA%" & goto :eof
if exist "%CANDIDATA%\steamapps\common\Ostranauts\Ostranauts.exe" set "JUEGO=%CANDIDATA%\steamapps\common\Ostranauts"
goto :eof
