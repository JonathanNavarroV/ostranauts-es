"""Prepara lotes de textos pendientes de traducir en trabajo/lotes/.

Pendiente = texto inglés único de las carpetas elegidas que no está en la memoria.
Los textos sin nada que traducir (solo marcas, números o signos) se copian tal cual a la memoria.

Uso:
    python lotes.py --carpeta headlines                 # solo esa carpeta
    python lotes.py --carpeta interactions --limite 3   # primeros 3 lotes
    python lotes.py --fallidos                          # reintento de lo que no pasó la validación
Formato de cada lote: [{"id": "1", "en": "...", "nota": "..."}]. La nota es opcional.
"""
import argparse
import re
import shutil
import sys

import jsonlax
import marcas
import memoria
import rutas

SIN_PALABRAS = re.compile(r"^[^A-Za-z]*$")
# Una sola "palabra" con mayúscula interna, dígitos o guion bajo: es un ID interno (Plot_Merga_Stage02, O2).
IDENTIFICADOR = re.compile(r"^(?=.*(?:[a-z][A-Z]|\d|_))[A-Za-z0-9_\-]+$")


def cargar_no_traducir() -> set:
    return set(jsonlax.cargar(rutas.NO_TRADUCIR)["textos"]) if rutas.NO_TRADUCIR.exists() else set()


def nada_que_traducir(texto: str, excluidos: set) -> bool:
    if texto in excluidos or IDENTIFICADOR.match(texto):
        return True
    limpio = marcas.ETIQUETAS.sub("", marcas.CORCHETES.sub("", texto))
    # "[us] [restores] [them]." no tiene palabras sueltas, pero sus verbos se verían en inglés.
    return bool(SIN_PALABRAS.match(limpio)) and not marcas.validar(texto, texto)


def pendientes(carpetas, mem):
    vistos, lista, copiados = set(), [], 0
    excluidos = cargar_no_traducir()
    for carpeta, catalogo in memoria.catalogo_en().items():
        if carpetas and carpeta not in carpetas:
            continue
        for texto in catalogo.values():
            if texto in mem or texto in vistos:
                continue
            vistos.add(texto)
            if nada_que_traducir(texto, excluidos):
                mem[texto] = texto
                copiados += 1
            else:
                lista.append({"en": texto})
    return lista, copiados


def pendientes_fallidos():
    if not rutas.FALLIDOS.exists():
        return []
    return [
        {"en": f["en"], "nota": "Intento anterior rechazado: " + "; ".join(f["problemas"])}
        for f in jsonlax.cargar(rutas.FALLIDOS)
    ]


def agrupar(textos, max_textos, max_caracteres):
    lote, caracteres = [], 0
    for item in textos:
        largo = len(item["en"])
        if lote and (len(lote) >= max_textos or caracteres + largo > max_caracteres):
            yield lote
            lote, caracteres = [], 0
        lote.append(item)
        caracteres += largo
    if lote:
        yield lote


def preparar_carpeta_trabajo():
    if rutas.RESPUESTAS.exists() and any(rutas.RESPUESTAS.iterdir()):
        raise SystemExit("Hay respuestas sin incorporar en trabajo/respuestas: ejecuta incorporar.py primero.")
    shutil.rmtree(rutas.LOTES, ignore_errors=True)
    rutas.LOTES.mkdir(parents=True)
    rutas.RESPUESTAS.mkdir(parents=True, exist_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--carpeta", action="append", help="carpeta de data/ (repetible); por defecto todas")
    parser.add_argument("--fallidos", action="store_true", help="armar lotes con trabajo/fallidos.json")
    parser.add_argument("--max-textos", type=int, default=150)
    parser.add_argument("--max-caracteres", type=int, default=12000)
    parser.add_argument("--limite", type=int, help="cantidad máxima de lotes")
    args = parser.parse_args()

    preparar_carpeta_trabajo()
    mem = memoria.cargar()
    if args.fallidos:
        textos, copiados = pendientes_fallidos(), 0
    else:
        textos, copiados = pendientes(set(args.carpeta or []), mem)
        memoria.guardar(mem)

    total_lotes = 0
    for numero, lote in enumerate(agrupar(textos, args.max_textos, args.max_caracteres), start=1):
        if args.limite and numero > args.limite:
            break
        numerados = [{"id": str(i), **item} for i, item in enumerate(lote, start=1)]
        jsonlax.guardar(rutas.LOTES / f"lote_{numero:04}.json", numerados)
        total_lotes = numero
    print(f"Pendientes: {len(textos)}  copiados sin traducir: {copiados}  lotes escritos: {total_lotes}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
