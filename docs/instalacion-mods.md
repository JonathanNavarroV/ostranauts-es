# Cómo carga mods Ostranauts (confirmado el 2026-12-11)

## Dónde se instalan

- El juego lee la ruta del archivo de orden de carga desde `strPathMods`, en
  `%USERPROFILE%\AppData\LocalLow\Blue Bottle Games\Ostranauts\settings.json`.
- En este equipo apunta a la instalación vieja de D:, no a la de C::
  `D:/SteamLibrary/steamapps/common/Ostranauts/Ostranauts_Data/Mods/loading_order.json`.
  Esa carpeta solo contiene `loading_order.json`, y el juego lo reescribió hoy, así que es la que está activa.
- Contenido actual de `aLoadOrder`: `core`, el BepInEx Mod Loader (Workshop 3741030124) y el **mod chino (3755968626)**.
  El mod chino está activo y habrá que quitarlo para probar el nuestro.

## Estructura de un mod (según `SampleMod.zip` y `SampleWorkshopMod.zip`)

```
Mods/
  loading_order.json        # [{"strName": "Mod Loading Order", "aLoadOrder": ["core", "MiMod"], ...}]
  MiMod/
    mod_info.json           # [{"strName", "strAuthor", "strModURL", "strGameVersion", "strModVersion", "strNotes"}]
    data/<carpeta>/<archivo>.json
    images/...
```

- La carpeta del mod imita `Ostranauts_Data/StreamingAssets/` y puede traer solo los archivos que cambian.
- En `aLoadOrder` puede ir el nombre de la carpeta (relativo a `Mods/`) o una ruta absoluta, como hace el juego con los mods del Workshop.
- `core` son los datos del juego y va primero. `aIgnorePatterns` (opcional) excluye rutas de datos.
- Los mods se aplican en orden y las entradas se identifican por `strName`.

## Fusión de entradas (confirmado en el piloto del 2026-12-11)

El juego fusiona **por entrada** (`strName`), no por archivo. Con un mod que solo traía 265 entradas de
`interactions.json`, el juego arrancó bien y mostró esas acciones en español y el resto en inglés.
El generador escribe entradas completas (copia de la entrada del juego con los textos traducidos).

## Fuente

La fuente del juego muestra bien las tildes: "Dispensar líquido" se ve correctamente en el juego.
No hace falta reemplazar la fuente ni usar BepInEx, a diferencia del mod chino.

## Instalar y quitar el mod de prueba

1. Copiar `dist/OstranautsES` a la carpeta `Mods/` de arriba.
2. En `loading_order.json`, agregar `"OstranautsES"` al final de `aLoadOrder` y quitar el mod chino.
   Antes, guardar una copia de ese archivo.
3. Para quitarlo: restaurar la copia de `loading_order.json` y borrar `Mods/OstranautsES`.
