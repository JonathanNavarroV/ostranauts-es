@echo off
chcp 65001 >nul
setlocal
if not exist "%~dp0winhttp.dll" goto :sin_descomprimir
call "%~dp0herramientas\buscar_juego.bat"
if not defined JUEGO goto :fin
echo Instalando el complemento de interfaz en: %JUEGO%

for %%a in (winhttp.dll doorstop_config.ini .doorstop_version) do (
    copy /y "%~dp0%%a" "%JUEGO%\" >nul || (set "FALLO=%%a" & goto :error)
)
set "FALLO=BepInEx"
xcopy "%~dp0BepInEx" "%JUEGO%\BepInEx\" /e /i /y /q >nul || goto :error

echo.
echo Listo. Abre el juego normalmente desde Steam.
echo La primera vez tarda unos segundos más en arrancar.
goto :fin

:error
echo.
echo No se pudo copiar: %FALLO%
echo Desde: %~dp0
echo No se pudieron copiar los archivos. Si el juego está abierto, ciérralo y vuelve a intentarlo.

:fin
pause
goto :eof

:sin_descomprimir
echo No encuentro los archivos del complemento junto a este .bat.
echo Descomprime el zip completo en una carpeta y ejecuta el .bat desde ahí.
pause
