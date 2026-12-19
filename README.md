# Ostranauts en español

Traducción de [Ostranauts](https://store.steampowered.com/app/1022980/Ostranauts/) al español neutro.

## Para jugar

La traducción tiene dos partes:

1. **El mod** (Steam Workshop): traduce los datos del juego, como acciones, objetos, conversaciones, noticias,
   trabajos, condiciones y manuales. [Suscríbete en el Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3858443968).
   Después actívalo en Menú principal > MODS y reinicia el juego.
2. **El complemento de interfaz** (opcional): traduce lo que viene escrito dentro del programa del juego y que un mod
   no puede cambiar, como el menú principal, el de pausa, los rótulos de los paneles y partes del registro de eventos.
   Descarga el zip de la [última versión](../../releases/latest), descomprímelo y ejecuta `instalar.bat`.
   No tienes que instalar nada más: el zip trae todo y no se conecta a internet. Para quitarlo, ejecuta `desinstalar.bat`.
   (Por dentro usa [BepInEx](https://github.com/BepInEx/BepInEx) y [XUnity.AutoTranslator](https://github.com/bbepis/XUnity.AutoTranslator),
   dos herramientas libres para traducir juegos.)

¿Ves un texto en inglés o una traducción que suena mal? Abre un [reporte](../../issues) con una captura.

### Así se ve

<img width="49%" alt="Menú principal" src="https://github.com/user-attachments/assets/198d5817-ca98-4316-aa11-bc99190ef3c1" /> <img width="49%" alt="Currículum de la creación de personaje" src="https://github.com/user-attachments/assets/5447aec1-c8a3-4704-ae4f-4f013b84e42e" />
<img width="49%" alt="Compra y venta en un quiosco" src="https://github.com/user-attachments/assets/e9cf369c-37b6-4cc0-a9bc-43ed1ecdd945" /> <img width="49%" alt="Noticias en una televisión de la estación" src="https://github.com/user-attachments/assets/babab257-3c98-40f4-8095-461c5615fc3f" />
<img width="49%" alt="Ficha del tripulante y objetivos" src="https://github.com/user-attachments/assets/3c361ad4-cfe5-416c-a57d-c6ba657654e6" /> <img width="49%" alt="Consola de órdenes" src="https://github.com/user-attachments/assets/53494ba9-70c5-4bd3-aabf-7fca5bc3aa36" />

## Cómo se hace

Los textos se extraen de los datos actuales del juego y se traducen una sola vez gracias a una memoria de traducción.
Cuando el juego se actualiza, solo se traduce lo nuevo.

## Proceso

Todos los scripts están en `scripts/` y usan Python 3.11. Las imágenes (manuales y botones del menú) necesitan
`pip install -r requirements.txt` (Pillow y PyMuPDF).

1. `python extraer.py`: lee los datos del juego y escribe `catalogo/en/` con {clave estable: texto en inglés}.
   No se versiona.
2. `python estadisticas.py`: calcula el volumen y las marcas, y lo guarda en `catalogo/estadisticas.json`.
3. `python lotes.py --carpeta headlines [--limite N]`: arma en `trabajo/lotes/` los textos pendientes que aún no están en la memoria.
   - Los textos sin nada que traducir (marcas sueltas, números, IDs internos, `catalogo/no_traducir.json`) se copian tal cual a la memoria.
4. Traducir cada lote con el subagente `traductor` (`.claude/agents/traductor.md`, Haiku). Cada lote produce `trabajo/respuestas/<lote>.json`.
5. `python incorporar.py`: valida cada traducción (`marcas.py`) y guarda las que pasan en `catalogo/es/memoria.json`.
   - Lo que falla va a `trabajo/fallidos.json`.
   - Para reintentar, `python lotes.py --fallidos` arma lotes nuevos; esos se traducen con un modelo mayor.
6. `python generar_mod.py`: escribe el mod en `dist/OstranautsES/`, con solo las entradas que cambian, completas.

## Manuales

- Los manuales largos (navegación, sistemas ambientales, reactor de fusión, "Don't Crash") se rearman desde el PDF que
  el juego trae junto a cada manual: `scripts/manuales_pdf.py` borra el texto original y escribe la traducción en la misma caja.
  - `python manuales_pdf.py lotes` exporta a `trabajo/manuales_pdf/lotes/` los párrafos sin traducir (se traducen con el subagente `traductor`).
  - `python manuales_pdf.py incorporar` valida las respuestas y las agrega a `catalogo/es/manuales.json`.
  - `python manuales_pdf.py muestra M P` renderiza una página para revisarla.
- Las páginas sueltas sin PDF se describen a mano en `manuales/*.json` (`scripts/manuales.py`).

## Archivos

- `catalogo/campos_traducibles.json`: qué campos se traducen en cada carpeta de `data/` (deducido del mod chino).
- `catalogo/es/memoria.json`: memoria de traducción {inglés: español}. Es el resultado principal del trabajo.
- `glosario.md`: estilo, tratamiento de las marcas `[us]`/`[is]`… y términos fijos.
- `docs/instalacion-mods.md`: dónde y cómo instalar el mod, y cómo quitarlo.

## Mantenimiento

**Cuando el juego se actualiza:** `python extraer.py` → `python lotes.py` → traducir los lotes → `python incorporar.py` → `python generar_mod.py`.
Solo quedan pendientes los textos nuevos o cambiados. Si el juego agrega una carpeta nueva de datos, hay que sumarla a `catalogo/campos_traducibles.json`.

**Cuando un texto sale en inglés:** `python buscar.py "texto en inglés"` indica si ya está traducido, si está pendiente,
si está en un campo que falta en la lista blanca o si no aparece en los datos (lo arma el código del juego o es una imagen).

**Excepciones:** la memoria guarda una traducción por texto inglés. Si un mismo texto necesita otra traducción en una ubicación
(p. ej. "Open" es "Abrir" como acción y "Abierto" como estado), se agrega a `catalogo/es/excepciones.json` con su clave estable.

**Revisión de calidad:** `python revisar_glosario.py` (términos fijos) y `python revisar.py --preparar` / `--aplicar`
(revisión de textos cortos con el subagente `revisor`, Sonnet).

## Publicar una versión

1. Subir `VERSION_MOD` (y `VERSION_JUEGO` si cambió) en `scripts/generar_mod.py`.
2. `python generar_mod.py` y `python generar_complemento.py`. La portada del Workshop se toma de `publicacion/preview.png`, que no se versiona.
3. Copiar `dist/OstranautsES` a la carpeta `Mods/` del juego y subirlo desde Menú principal > MODS > UPLOAD.
   La primera vez, anotar el ID que asigna el Workshop en `ID_WORKSHOP` (`generar_mod.py`): sin él, la próxima subida crearía otro artículo.
4. `python publicar.py "Versión X"` y `git push origin publico:main`. El repo público no lleva `planificador/` ni el correo personal.
5. `gh release create vX dist/OstranautsES-Interfaz-vX.zip` en el repo público.
