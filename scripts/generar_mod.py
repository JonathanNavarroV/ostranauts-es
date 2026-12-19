"""Genera el mod en dist/OstranautsES a partir de los datos actuales del juego y la memoria.

Solo se escriben los archivos con algún texto traducido, y en ellos solo las entradas que cambian,
pero completas (copia de la entrada del juego con los textos en español). Así funciona tanto si el
juego reemplaza la entrada entera como si fusiona campo por campo.
"""
import shutil
import sys

import jsonlax
import botones_menu
import manuales
import manuales_pdf
import memoria
import reglas
import roles
import rutas

VERSION_MOD = "1.2"
VERSION_JUEGO = "1.1.0.13"
CARPETA_MOD = rutas.DIST / rutas.NOMBRE_MOD
URL_PROYECTO = "https://github.com/JonathanNavarroV/ostranauts-es"
# El juego asigna el ID al subir el mod por primera vez (Menú principal > MODS > UPLOAD). Hay que
# anotarlo aquí: sin él, la siguiente subida crearía otro artículo en el Workshop en vez de actualizarlo.
ID_WORKSHOP = "3858443968"
# El juego usa preview.png de la carpeta del mod como portada del Workshop. Es una captura del juego,
# así que no se versiona.
PORTADA = rutas.RAIZ / "publicacion" / "preview.png"

# Al subirlo, el juego publica strNotes como descripción del Workshop, y también la muestra en el menú MODS.
DESCRIPCION = f"""Traduce Ostranauts al español neutro: acciones, objetos, conversaciones, noticias, trabajos, condiciones, manuales y más.

Algunos textos están escritos dentro del programa del juego y un mod no puede cambiarlos: el menú principal y el de pausa, las etiquetas de los paneles y partes del registro de eventos. Para eso existe el complemento de interfaz, opcional, que se instala aparte:
{URL_PROYECTO}/releases/latest

Para activarlo: suscríbete, entra en Menú principal > MODS, activa «Ostranauts en español» y reinicia el juego.

¿Ves un texto en inglés o una traducción que suena mal? Avísame en {URL_PROYECTO}/issues o en los comentarios."""

INFO_MOD = [{
    "strName": "Ostranauts en español",
    "strAuthor": "Jona",
    "strModURL": URL_PROYECTO,
    "strGameVersion": VERSION_JUEGO,
    "strModVersion": VERSION_MOD,
    "strNotes": DESCRIPCION,
    "aTags": ["Fix/QoL"],
    **({"strWorkshopID": ID_WORKSHOP} if ID_WORKSHOP else {}),
}]

# Textos que el complemento de interfaz (XUnity) no debe tocar: ya salen en español del mod y, al
# reprocesarlos, XUnity deja líneas encimadas (panel y filas del quiosco de trabajos). Empiezan con
# una etiqueta que no cambia nada en pantalla y que el complemento ignora (IgnoreTextStartingWith).
MARCA_SIN_XUNITY = "<alpha=#FF>"
SIN_XUNITY = {f"strings/strings.json::Game Strings::aValues[{clave}]#1" for clave in (
    "GUI_JOBS_MAIN_TITLE", "GUI_JOBS_MAIN_DEFAULT", "GUI_JOBS_MAIN_ABANDONED", "GUI_JOBS_MAIN_TAKEN",
    "GUI_JOBS_MAIN_TURNEDIN1", "GUI_JOBS_MAIN_ERROR_CANNOTTAKE1", "GUI_JOBS_MAIN_ERROR_INCOMPLETE1",
    "GUI_JOBS_ROW_PRICE1",
)}


def traducir_archivo(rel, datos, reglas_carpeta, mem, excepciones):
    """Aplica la memoria sobre datos; devuelve las entradas cambiadas y cuántos textos cambió."""
    cambiadas, textos = set(), 0
    for indice, clave, texto, asignar in list(reglas.textos_de_archivo(rel, datos, reglas_carpeta)):
        traduccion = excepciones.get(clave, mem.get(texto))
        if traduccion is not None and traduccion != texto:
            if clave in SIN_XUNITY:
                traduccion = MARCA_SIN_XUNITY + traduccion
            asignar(roles.nombrar_roles(traduccion))
            cambiadas.add(indice)
            textos += 1
    return [datos[i] for i in sorted(cambiadas)], textos


def generar():
    mem = memoria.cargar()
    excepciones = memoria.cargar_excepciones()
    reglas_por_carpeta = reglas.cargar_reglas()
    shutil.rmtree(CARPETA_MOD, ignore_errors=True)
    resumen = {}
    for rel, ruta, carpeta in reglas.archivos_traducibles(reglas_por_carpeta):
        datos = jsonlax.cargar(ruta)
        entradas, textos = traducir_archivo(rel, datos, reglas_por_carpeta[carpeta], mem, excepciones)
        if not entradas:
            continue
        destino = CARPETA_MOD / "data" / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        jsonlax.guardar(destino, entradas)
        resumen[rel] = (len(entradas), textos)
    jsonlax.guardar(CARPETA_MOD / "mod_info.json", INFO_MOD)
    if PORTADA.exists():
        shutil.copy2(PORTADA, CARPETA_MOD / "preview.png")
    else:
        print(f"Aviso: falta la portada del Workshop ({PORTADA}).")
    for nombre, destino, _ in manuales.generar(CARPETA_MOD):
        resumen[destino.relative_to(CARPETA_MOD).as_posix()] = (1, 0)
    for destino in botones_menu.generar(CARPETA_MOD) + manuales_pdf.generar(CARPETA_MOD):
        resumen[destino.relative_to(CARPETA_MOD).as_posix()] = (1, 0)
    return resumen


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    resumen = generar()
    for rel, (entradas, textos) in sorted(resumen.items()):
        print(f"{rel:60} entradas={entradas:5} textos={textos:6}")
    print(f"Mod generado en {CARPETA_MOD} ({len(resumen)} archivos)")
