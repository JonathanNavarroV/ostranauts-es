"""Extrae del juego actual (inglés) los textos traducibles según catalogo/campos_traducibles.json.

Salida: catalogo/en/<carpeta>.json con {clave_estable: texto}. Las claves se describen en reglas.py.
"""
import collections
import re
import sys

import jsonlax
import reglas
import rutas


def extraer():
    reglas_por_carpeta = reglas.cargar_reglas()
    catalogos = collections.defaultdict(dict)
    avisos = []
    for rel, ruta, carpeta in reglas.archivos_traducibles(reglas_por_carpeta):
        try:
            datos = jsonlax.cargar(ruta)
        except Exception as error:
            avisos.append(f"No se pudo leer {rel}: {error}")
            continue
        for _, clave, texto, _ in reglas.textos_de_archivo(rel, datos, reglas_por_carpeta[carpeta]):
            catalogos[carpeta][clave] = texto
    return catalogos, avisos


def nombre_archivo_catalogo(carpeta: str) -> str:
    return re.sub(r"[/\\]", "__", carpeta) + ".json"


def guardar(catalogos):
    rutas.CATALOGO_EN.mkdir(parents=True, exist_ok=True)
    for viejo in rutas.CATALOGO_EN.glob("*.json"):
        viejo.unlink()
    for carpeta, textos in sorted(catalogos.items()):
        if textos:
            jsonlax.guardar(rutas.CATALOGO_EN / nombre_archivo_catalogo(carpeta), dict(sorted(textos.items())))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    catalogos, avisos = extraer()
    guardar(catalogos)
    for aviso in avisos:
        print(aviso, file=sys.stderr)
    total = 0
    for carpeta, textos in sorted(catalogos.items()):
        print(f"{carpeta:40} {len(textos):7}")
        total += len(textos)
    print(f"{'TOTAL':40} {total:7}")
