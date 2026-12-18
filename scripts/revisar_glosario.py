"""Revisa que la memoria use los términos fijos del glosario (catalogo/terminos.json).

Uso:
    python revisar_glosario.py            # informe
    python revisar_glosario.py --retirar  # además saca de la memoria lo inconsistente,
                                          # para retraducirlo con lotes.py
"""
import argparse
import re
import sys

import jsonlax
import memoria
import rutas


def cargar_terminos():
    datos = jsonlax.cargar(rutas.CATALOGO / "terminos.json")
    return [(re.compile(t["en"], re.I), re.compile(t["es"], re.I), t["es"]) for t in datos["terminos"]]


def cargar_prohibidas():
    datos = jsonlax.cargar(rutas.CATALOGO / "terminos.json")
    return [re.compile(p) for p in datos.get("prohibidas", [])]


def prohibidas_en(mem, patrones):
    for en, es in mem.items():
        encontradas = [m.group() for p in patrones for m in p.finditer(es)]
        if encontradas:
            yield en, es, encontradas


def inconsistencias(mem, terminos):
    for en, es in mem.items():
        if en == es:
            continue
        faltantes = [esperado for patron_en, patron_es, esperado in terminos
                     if patron_en.search(en) and not patron_es.search(es)]
        if faltantes:
            yield en, es, faltantes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--retirar", action="store_true")
    args = parser.parse_args()
    mem = memoria.cargar()
    encontradas = list(inconsistencias(mem, cargar_terminos()))
    for en, es, faltantes in encontradas:
        print(f"- esperado {faltantes}\n    en: {en[:120]!r}\n    es: {es[:120]!r}")
    print(f"\n{len(encontradas)} inconsistencias")
    prohibidas = list(prohibidas_en(mem, cargar_prohibidas()))
    for _, es, palabras in prohibidas:
        print(f"- prohibido {palabras}: {es[:120]!r}")
    print(f"{len(prohibidas)} textos con expresiones prohibidas")
    if args.retirar and encontradas:
        for en, _, _ in encontradas:
            del mem[en]
        memoria.guardar(mem)
        print("Retiradas de la memoria; entran en el próximo lotes.py")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
