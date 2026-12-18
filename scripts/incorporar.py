"""Valida las respuestas de trabajo/respuestas/ y guarda en la memoria las que pasan.

Cada respuesta tiene el mismo nombre que su lote y el formato {"id": "traducción"}.
Lo que no pasa la validación va a trabajo/fallidos.json (para reintentar con lotes.py --fallidos).
Los lotes incorporados se mueven a trabajo/hecho/.
"""
import shutil
import time
import sys

import jsonlax
import marcas
import memoria
import rutas


MAX_LARGOS_ANOMALOS = 0.2


def proporcion_largos_anomalos(lote, respuesta) -> float:
    """Detecta respuestas desalineadas (p. ej. archivos de dos lotes intercambiados)."""
    anomalos = total = 0
    for item in lote:
        traduccion = respuesta.get(item["id"])
        if not traduccion or traduccion == item["en"]:
            continue
        total += 1
        razon = len(traduccion) / max(len(item["en"]), 1)
        if (razon < 0.4 or razon > 3) and abs(len(traduccion) - len(item["en"])) > 15:
            anomalos += 1
    return anomalos / total if total else 0.0


def incorporar_lote(lote, respuesta, mem, fallidos):
    aceptados = 0
    for item in lote:
        traduccion = respuesta.get(item["id"])
        if traduccion is None:
            continue  # sin respuesta: vuelve a quedar pendiente
        problemas = marcas.validar(item["en"], traduccion)
        if problemas:
            fallidos[item["en"]] = {"en": item["en"], "es": traduccion, "problemas": problemas}
        else:
            mem[item["en"]] = traduccion
            fallidos.pop(item["en"], None)
            aceptados += 1
    return aceptados


def main():
    mem = memoria.cargar()
    previos = jsonlax.cargar(rutas.FALLIDOS) if rutas.FALLIDOS.exists() else []
    fallidos = {}
    for previo in previos:  # se revalidan por si cambió el validador
        if marcas.validar(previo["en"], previo["es"]):
            fallidos[previo["en"]] = previo
        else:
            mem[previo["en"]] = previo["es"]
    rutas.HECHO.mkdir(parents=True, exist_ok=True)
    resumen = []
    for ruta_lote in sorted(rutas.LOTES.glob("*.json")):
        ruta_respuesta = rutas.RESPUESTAS / ruta_lote.name
        if not ruta_respuesta.exists():
            continue
        lote = jsonlax.cargar(ruta_lote)
        try:
            respuesta = jsonlax.cargar(ruta_respuesta)
        except Exception as error:
            print(f"{ruta_lote.name}: respuesta ilegible ({error}); se deja para revisar")
            continue
        anomalos = proporcion_largos_anomalos(lote, respuesta)
        if anomalos > MAX_LARGOS_ANOMALOS:
            print(f"{ruta_lote.name}: {anomalos:.0%} de largos anómalos, posible respuesta desalineada; "
                  "se deja para revisar")
            continue
        aceptados = incorporar_lote(lote, respuesta, mem, fallidos)
        sin_respuesta = sum(1 for it in lote if it["id"] not in respuesta)
        resumen.append((ruta_lote.name, len(lote), aceptados, sin_respuesta))
        sello = f"{time.strftime('%Y%m%d-%H%M%S')}_{ruta_lote.stem}"  # no pisar lotes anteriores
        shutil.move(ruta_lote, rutas.HECHO / f"{sello}.en.json")
        shutil.move(ruta_respuesta, rutas.HECHO / f"{sello}.es.json")
    memoria.guardar(mem)
    jsonlax.guardar(rutas.FALLIDOS, list(fallidos.values()))
    for nombre, total, aceptados, sin_respuesta in resumen:
        print(f"{nombre}: {aceptados}/{total} aceptados, {total - aceptados - sin_respuesta} rechazados, "
              f"{sin_respuesta} sin respuesta")
    print(f"Memoria: {len(mem)} textos. Fallidos pendientes: {len(fallidos)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
