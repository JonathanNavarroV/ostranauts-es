@echo off
chcp 65001 >nul
setlocal
if not exist "%~dp0winhttp.dll" goto :sin_descomprimir
call "%~dp0herramientas\buscar_juego.bat"
if not defined JUEGO goto :cancelado
set "BEPINEX=%JUEGO%\BepInEx"
echo Quitando el complemento de interfaz de: %JUEGO%

for %%a in (plugins\XUnity.AutoTranslator plugins\XUnity.ResourceRedirector) do (
    if exist "%BEPINEX%\%%a" rmdir /s /q "%BEPINEX%\%%a"
)
for %%a in (core\XUnity.Common.dll config\AutoTranslatorConfig.ini Translation\es\Text\OstranautsES.txt) do (
    if exist "%BEPINEX%\%%a" del /f /q "%BEPINEX%\%%a"
)

rem BepInEx solo se quita si no quedan otros plugins (puede que lo use otro mod).
set "OTROS=0"
for /f %%n in ('dir /s /b /a-d "%BEPINEX%\plugins" 2^>nul ^| %SystemRoot%\System32\find.exe /c /v ""') do set "OTROS=%%n"
if not "%OTROS%"=="0" goto :otros_plugins

if exist "%BEPINEX%" rmdir /s /q "%BEPINEX%"
for %%a in (winhttp.dll doorstop_config.ini .doorstop_version) do (
    if exist "%JUEGO%\%%a" del /f /q "%JUEGO%\%%a"
)
echo Se quitó también BepInEx.
goto :fin

:otros_plugins
echo BepInEx se dejó instalado porque hay otros plugins.

:fin
echo Listo.

:cancelado
pause
goto :eof

:sin_descomprimir
echo No encuentro los archivos del complemento junto a este .bat.
echo Descomprime el zip completo en una carpeta y ejecuta el .bat desde ahí.
pause
