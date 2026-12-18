"""Valida las respuestas de los lotes de interfaz y las agrega a catalogo/es/interfaz.json.

Lotes: trabajo/interfaz/<carpeta>/lote_NN.json  ->  respuestas: trabajo/interfaz/<carpeta con resp>/lote_NN.json
    python incorporar_interfaz.py lotes:resp lotes_a:resp_a
"""
import re
import sys

import jsonlax
import marcas
import rutas

INTERFAZ = rutas.CATALOGO_ES / "interfaz.json"
CARPETA = rutas.TRABAJO / "interfaz"
MARCADORES = re.compile(r"\{\d+[^}]*\}")


def problemas(en, es):
    encontrados = marcas.validar(en, es)
    if sorted(MARCADORES.findall(en)) != sorted(MARCADORES.findall(es)):
        encontrados.append("marcadores {n} distintos")
    if en.isupper() and not es.isupper() and re.search(r"[A-Z]{3}", en):
        encontrados.append("el original va en mayúsculas")
    return encontrados


def incorporar(pares):
    interfaz = jsonlax.cargar(INTERFAZ) if INTERFAZ.exists() else {}
    aceptados, rechazos = 0, []
    for lotes, respuestas in pares:
        for ruta in sorted((CARPETA / lotes).glob("lote_*.json")):
            ruta_resp = CARPETA / respuestas / ruta.name
            resp = jsonlax.cargar(ruta_resp) if ruta_resp.exists() else {}
            for item in jsonlax.cargar(ruta):
                es = resp.get(item["id"])
                fallas = ["sin respuesta"] if es is None else problemas(item["en"], es)
                if fallas:
                    rechazos.append((item["en"], es, fallas))
                    continue
                interfaz[item["en"]] = es
                aceptados += 1
    jsonlax.guardar(INTERFAZ, dict(sorted(interfaz.items())))
    for en, es, fallas in rechazos:
        print(f"RECHAZADA {en[:70]!r} -> {(es or '')[:70]!r}: {fallas}")
    print(f"{aceptados} aceptadas, {len(rechazos)} rechazadas; interfaz.json tiene {len(interfaz)} textos")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    incorporar([arg.split(":") for arg in sys.argv[1:]])
