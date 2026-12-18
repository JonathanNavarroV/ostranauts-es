"""Compara los datos del juego con el mod chino para descubrir qué campos se traducen.

Un campo se considera traducible cuando en el mod chino contiene caracteres CJK y en
el juego existe la misma entrada (por strName) con un valor distinto en ese campo.
Salida: informe en consola y catalogo/campos_detectados_mod_chino.json (por carpeta).
"""
import collections
import re
import sys

import jsonlax
import rutas
from aplanar import aplanar, campo_generico

CJK = re.compile(r"[　-〿一-鿿＀-￯]")


def indexar(base):
    por_carpeta = collections.defaultdict(dict)
    for rel, ruta in rutas.archivos_json(base):
        try:
            datos = jsonlax.cargar(ruta)
        except Exception as error:  # el mod chino puede traer archivos rotos
            print(f"No se pudo leer {rel}: {error}", file=sys.stderr)
            continue
        for entrada in datos if isinstance(datos, list) else []:
            if isinstance(entrada, dict) and "strName" in entrada:
                por_carpeta[rutas.carpeta_de(rel)][entrada["strName"]] = entrada
    return por_carpeta


def comparar():
    juego = indexar(rutas.DATOS_JUEGO)
    chino = indexar(rutas.MOD_CHINO)
    resultado = {}
    for carpeta, entradas_cn in sorted(chino.items()):
        entradas_en = juego.get(carpeta, {})
        campos = collections.Counter()
        ejemplos = {}
        for nombre, entrada_cn in entradas_cn.items():
            entrada_en = entradas_en.get(nombre)
            if entrada_en is None:
                continue
            valores_en = dict(aplanar(entrada_en))
            for ruta, texto_cn in aplanar(entrada_cn):
                texto_en = valores_en.get(ruta)
                if texto_en is None or texto_en == texto_cn or not CJK.search(texto_cn):
                    continue
                generico = campo_generico(ruta)
                campos[generico] += 1
                ejemplos.setdefault(generico, (texto_en[:80], texto_cn[:40]))
        if campos:
            resultado[carpeta] = {c: {"veces": n, "ejemplo": ejemplos[c]} for c, n in campos.most_common()}
    return resultado


if __name__ == "__main__":
    resultado = comparar()
    for carpeta, campos in resultado.items():
        print(f"\n[{carpeta}]")
        for campo, info in campos.items():
            print(f"  {campo:40} {info['veces']:6}  {info['ejemplo'][0]!r}")
    jsonlax.guardar(rutas.CATALOGO / "campos_detectados_mod_chino.json", resultado)
