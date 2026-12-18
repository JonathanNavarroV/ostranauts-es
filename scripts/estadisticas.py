"""Informe de volumen del catálogo en inglés, para elegir el método de traducción.

Lee catalogo/en/*.json (generado por extraer.py) y escribe catalogo/estadisticas.json.
"""
import collections
import re
import sys

import jsonlax
import rutas

# Familias de marcas que la traducción debe conservar tal cual.
FAMILIAS_MARCAS = {
    "corchetes": re.compile(r"\[[^\[\]\s]{1,40}\]"),       # [us], [them], [3rd], [is]
    "etiquetas": re.compile(r"</?[A-Za-z][^<>]{0,60}>"),   # <color=#fff>, </b>, <i>
    "llaves": re.compile(r"\{[^{}\s]{0,30}\}"),             # {0}, {name}
    "printf": re.compile(r"%[0-9.]*[sdif]"),                # %s, %d, %.1f
    "saltos": re.compile(r"\n"),                            # \n
}
PALABRA = re.compile(r"[A-Za-z0-9']+")


def contar_palabras(texto: str) -> int:
    return len(PALABRA.findall(texto))


def cargar_catalogo():
    for archivo in sorted(rutas.CATALOGO_EN.glob("*.json")):
        yield archivo.stem.replace("__", "/"), jsonlax.cargar(archivo)


def resumen_volumen(textos):
    unicos = set(textos)
    return {
        "textos": len(textos),
        "unicos": len(unicos),
        "palabras": sum(map(contar_palabras, textos)),
        "palabras_unicos": sum(map(contar_palabras, unicos)),
        "caracteres": sum(map(len, textos)),
        "caracteres_unicos": sum(map(len, unicos)),
    }


def resumen_marcas(unicos):
    resultado = {}
    con_alguna = 0
    for texto in unicos:
        if any(p.search(texto) for nombre, p in FAMILIAS_MARCAS.items() if nombre != "saltos"):
            con_alguna += 1
    for nombre, patron in FAMILIAS_MARCAS.items():
        fichas = collections.Counter()
        textos_con = 0
        for texto in unicos:
            encontradas = patron.findall(texto)
            if encontradas:
                textos_con += 1
                fichas.update(encontradas)
        resultado[nombre] = {
            "textos_unicos": textos_con,
            "distintas": len(fichas),
            "mas_comunes": fichas.most_common(25),
        }
    resultado["textos_unicos_con_marcas"] = con_alguna
    return resultado


def distribucion_largo(unicos):
    tramos = [(1, "1"), (5, "2-5"), (20, "6-20"), (60, "21-60"), (200, "61-200"), (10**9, ">200")]
    conteo = collections.Counter()
    for texto in unicos:
        n = contar_palabras(texto)
        conteo[next(etiqueta for tope, etiqueta in tramos if n <= tope)] += 1
    return {etiqueta: conteo[etiqueta] for _, etiqueta in tramos}


def calcular():
    por_carpeta = {}
    todos = []
    for carpeta, catalogo in cargar_catalogo():
        textos = list(catalogo.values())
        por_carpeta[carpeta] = resumen_volumen(textos)
        todos.extend(textos)
    unicos = set(todos)
    return {
        "total": resumen_volumen(todos),
        "marcas": resumen_marcas(unicos),
        "largo_en_palabras_unicos": distribucion_largo(unicos),
        "por_carpeta": por_carpeta,
    }


def imprimir(informe):
    t = informe["total"]
    print(f"Textos: {t['textos']:,}  únicos: {t['unicos']:,}")
    print(f"Palabras: {t['palabras']:,}  en únicos: {t['palabras_unicos']:,}")
    print(f"Caracteres: {t['caracteres']:,}  en únicos: {t['caracteres_unicos']:,}")
    print(f"Únicos con marcas (sin contar saltos): {informe['marcas']['textos_unicos_con_marcas']:,}")
    for nombre, info in informe["marcas"].items():
        if isinstance(info, dict):
            ejemplos = ", ".join(repr(f) for f, _ in info["mas_comunes"][:10])
            print(f"  {nombre:10} textos={info['textos_unicos']:6,} distintas={info['distintas']:5,}  {ejemplos}")
    print("Largo (palabras) de únicos:", informe["largo_en_palabras_unicos"])
    print(f"\n{'carpeta':36} {'textos':>7} {'únicos':>7} {'palabras':>9} {'pal.únicos':>10}")
    for carpeta, v in sorted(informe["por_carpeta"].items(), key=lambda kv: -kv[1]["palabras_unicos"]):
        print(f"{carpeta:36} {v['textos']:7,} {v['unicos']:7,} {v['palabras']:9,} {v['palabras_unicos']:10,}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    informe = calcular()
    jsonlax.guardar(rutas.CATALOGO / "estadisticas.json", informe)
    imprimir(informe)
