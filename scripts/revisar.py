"""Revisión de calidad con un modelo mayor sobre los textos cortos (títulos, nombres, estados).

Son los más visibles y los más difíciles de traducir sin contexto.
    python revisar.py --preparar [--max-palabras 4] [--por-lote 300]  -> trabajo/revision/rev_NNNN.json
    (el subagente "revisor" escribe trabajo/revision_resp/rev_NNNN.json con {"id": "corrección"})
    python revisar.py --aplicar                                       -> valida y aplica a la memoria
"""
import argparse
import re
import shutil
import sys

import jsonlax
import marcas
import memoria
import rutas

REVISION = rutas.TRABAJO / "revision"
RESPUESTAS = rutas.TRABAJO / "revision_resp"

# Descripción del uso de cada campo, para darle contexto al revisor.
USOS = {
    "interactions|strTitle": "acción del menú contextual (infinitivo)",
    "interactions|strTooltip": "ayuda emergente de una acción",
    "interaction_overrides|strTitle": "acción del menú contextual (infinitivo)",
    "condowners|strNameFriendly": "nombre de objeto, persona o lugar",
    "condowners|strNameShort": "nombre corto de objeto",
    "cooverlays|strNameFriendly": "nombre de objeto",
    "cooverlays|strNameShort": "nombre corto de objeto",
    "conditions|strNameFriendly": "nombre de un estado, rasgo o estadística del personaje",
    "conditions_simple|aValues": "nombre de un estado del personaje o de la partida",
    "attackmodes/coAttacks|strNameFriendly": "nombre de un ataque o arma",
    "guipropmaps|strFriendlyName": "nombre de un panel o dispositivo",
    "info|strArticleTitle": "título de un artículo de ayuda",
    "careers|strNameFriendly": "nombre de una etapa de la carrera del personaje",
}


def campo_de(clave: str) -> str:
    """'...::aValues[X]#1' -> aValues; '...::lista|strTitle' -> strTitle; 'a[0].strName' -> strName."""
    ubicacion = clave.split("::")[-1].split("~")[0]
    if "|" in ubicacion:
        return ubicacion.split("|")[-1]
    return re.sub(r"\[[^\]]*\](#\d+)?", "", ubicacion).split(".")[-1]


def uso_de(carpeta: str, clave: str) -> str:
    return USOS.get(f"{carpeta}|{campo_de(clave)}", f"{carpeta}, campo {campo_de(clave)}")


def candidatos(max_palabras):
    mem = memoria.cargar()
    vistos = {}
    for carpeta, catalogo in memoria.catalogo_en().items():
        for clave, en in catalogo.items():
            es = mem.get(en)
            if es is None or es == en or len(en.split()) > max_palabras or "[" in en:
                continue
            uso = uso_de(carpeta, clave)
            if en in vistos:
                # Un mismo texto puede ser acción y nombre a la vez: el revisor debe ver todos sus usos.
                if uso not in vistos[en]["uso"]:
                    vistos[en]["uso"] += f" / {uso}"
                continue
            vistos[en] = {"en": en, "es": es, "uso": uso}
    # Agrupados por uso para que cada lote tenga contexto homogéneo.
    return sorted(vistos.values(), key=lambda item: (item["uso"], item["en"].lower()))


def preparar(max_palabras, por_lote):
    shutil.rmtree(REVISION, ignore_errors=True)
    shutil.rmtree(RESPUESTAS, ignore_errors=True)
    REVISION.mkdir(parents=True)
    RESPUESTAS.mkdir(parents=True)
    items = candidatos(max_palabras)
    for numero, inicio in enumerate(range(0, len(items), por_lote), start=1):
        lote = [{"id": str(i), **item} for i, item in enumerate(items[inicio:inicio + por_lote], start=1)]
        jsonlax.guardar(REVISION / f"rev_{numero:04}.json", lote)
    print(f"{len(items)} textos en {numero if items else 0} lotes de revisión")


def aplicar():
    mem = memoria.cargar()
    cambios, rechazos = [], []
    for ruta_lote in sorted(REVISION.glob("*.json")):
        ruta_resp = RESPUESTAS / ruta_lote.name
        if not ruta_resp.exists():
            print(f"{ruta_lote.name}: sin respuesta")
            continue
        correcciones = jsonlax.cargar(ruta_resp)
        for item in jsonlax.cargar(ruta_lote):
            nueva = correcciones.get(item["id"])
            if nueva is None or nueva == item["es"]:
                continue
            if mem.get(item["en"]) != item["es"]:  # cambió después de armar el lote: no pisarlo
                rechazos.append((item["en"], nueva, ["conflicto: la memoria cambió desde que se armó el lote"]))
                continue
            problemas = marcas.validar(item["en"], nueva)
            if problemas:
                rechazos.append((item["en"], nueva, problemas))
                continue
            mem[item["en"]] = nueva
            cambios.append((item["en"], item["es"], nueva))
    memoria.guardar(mem)
    for en, antes, despues in cambios:
        print(f"{en!r}: {antes!r} → {despues!r}")
    for en, nueva, problemas in rechazos:
        print(f"RECHAZADA {en!r} → {nueva!r}: {problemas}")
    print(f"\n{len(cambios)} correcciones aplicadas, {len(rechazos)} rechazadas")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--preparar", action="store_true")
    grupo.add_argument("--aplicar", action="store_true")
    parser.add_argument("--max-palabras", type=int, default=4)
    parser.add_argument("--por-lote", type=int, default=300)
    args = parser.parse_args()
    preparar(args.max_palabras, args.por_lote) if args.preparar else aplicar()
