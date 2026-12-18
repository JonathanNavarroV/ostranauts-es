# Mod de Ostranauts en español

Objetivo: crear un mod que traduzca Ostranauts al español (neutro), tomando como referencia un mod existente que lo traduce al chino. Todo en español: código, comentarios mínimos, commits y reportes.

## Lo que ya se revisó (no repetir, solo verificar si hace falta)

- Juego instalado (actualizado hoy): `C:\Program Files (x86)\Steam\steamapps\common\Ostranauts`. Datos del juego: `Ostranauts_Data\StreamingAssets\data` (647 archivos JSON/TSV, ~234 MB). Hay una carpeta vieja e irrelevante en `D:\SteamLibrary\...`.
- Mod chino (Workshop, solo lectura, NO modificar): `C:\Program Files (x86)\Steam\steamapps\workshop\content\1022980\3755968626`.
  - `mod_info.json`: "Translate Chinese", autor Feng, para la versión del juego v1.0.0.17.
  - `data/`: 397 archivos que son copias COMPLETAS de los JSON/TSV del juego con los campos de texto traducidos (por ejemplo `strDesc` traducido y `strName`/`strRegion` sin traducir en headlines). Están reformateados, así que comparar línea a línea no sirve: hay que comparar a nivel JSON (por entrada y por campo).
  - `FontReplace/` (assets de Unity con fuente china) + `patches/FontReplace.dll` + `BepInEx/plugins/Ostranauts_ZH.dll`: solo existen porque la fuente del juego no tiene caracteres chinos. Depende del mod BepInEx Mod Loader (Workshop 3741030124).
  - `images/`: 115 PNG de la interfaz con texto incrustado (botones del menú, etc.).
- El juego trae `SampleMod.zip` y `SampleWorkshopMod.zip` en su carpeta. SampleMod muestra que un mod puede incluir solo los archivos/entradas que cambia (`SampleMod/data/ships/SalvagePodTut.json` + `mod_info.json` + `loading_order.json`). Léelos para confirmar dónde se instalan los mods locales y cómo se fusionan las entradas.

## Enfoque recomendado

No copiar los archivos del mod chino: están hechos para una versión vieja del juego y reemplazan archivos completos. En cambio:

1. **Aprender del mod chino qué campos se traducen.** Comparar JSON del juego vs JSON del mod por entrada; los campos cuyo valor cambia son los traducibles (por tipo de archivo/carpeta). Producir una lista blanca de campos traducibles por carpeta de `data/`.
2. **Extraer** desde los datos ACTUALES del juego (inglés) un catálogo traducible: clave estable (archivo + identificador de la entrada, normalmente `strName` + campo) → texto en inglés.
3. **Traducir** el catálogo al español en lotes, con un glosario (nombres propios, lugares, marcas, términos del juego que no se traducen; mantener placeholders, etiquetas y formato tal cual).
4. **Generar el mod** con un script: solo las entradas/archivos que cambian, en la estructura de mod del juego (`mod_info.json`, `data/...`). El proceso debe poder repetirse cuando el juego se actualice: volver a extraer, traducir solo lo nuevo o cambiado, regenerar.
5. Imágenes con texto (fase posterior, opcional).

Antes de traducir todo, haz un **piloto**:
- Una carpeta pequeña (por ejemplo `headlines`) traducida e instalada como mod local.
- Verificar que el juego carga el mod y que la fuente muestra bien á é í ó ú ñ ü ¿ ¡. Si no los muestra, investigar la solución (posiblemente un reemplazo de fuente como el del mod chino) e informar antes de seguir.

## Reglas

- No modificar los archivos de la instalación del juego ni el mod chino. Instalar el mod de prueba solo donde el juego carga mods locales y documentar cómo quitarlo.
- No tocar las partidas guardadas del usuario.
- El juego no se puede abrir de forma automática para probar en partida: cuando haga falta probar dentro del juego, deja instrucciones claras y pide al usuario que lo pruebe.
- Repo: `C:\Users\Jona\git\ostranauts-es` (git). Estructura sugerida: `scripts/` (extraer, comparar, generar), `catalogo/` (textos en inglés y español), `glosario.md`, `mod/` o `dist/` generado, `README.md` con el proceso. No subir a git copias completas de los datos del juego.
- Commits pequeños en español.

## Qué reportar al terminar esta primera etapa

1. Cómo se instalan y fusionan los mods locales (confirmado).
2. Lista de campos traducibles por carpeta y cuántos textos hay en total (y palabras aproximadas).
3. Resultado del piloto y si los acentos se ven bien (o qué se necesita).
4. Propuesta para traducir el resto (lotes, glosario, tiempo estimado) y qué necesitas del usuario.

Detente después del piloto y reporta; no traduzcas todo el juego sin confirmación.
