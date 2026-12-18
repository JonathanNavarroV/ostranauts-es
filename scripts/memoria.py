"""Memoria de traducción: cada texto inglés único se traduce una vez ({inglés: español})."""
import json

import jsonlax
import rutas


def cargar() -> dict:
    if not rutas.MEMORIA.exists():
        return {}
    with open(rutas.MEMORIA, encoding="utf-8") as f:
        return json.load(f)


def guardar(memoria: dict):
    rutas.CATALOGO_ES.mkdir(parents=True, exist_ok=True)
    jsonlax.guardar(rutas.MEMORIA, dict(sorted(memoria.items())))


def cargar_excepciones() -> dict:
    """{clave_estable: español} para un texto que en esa ubicación necesita otra traducción."""
    ruta = rutas.CATALOGO_ES / "excepciones.json"
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def catalogo_en():
    """{carpeta: {clave: texto}} desde catalogo/en (generado por extraer.py)."""
    if not rutas.CATALOGO_EN.exists():
        raise SystemExit("Falta catalogo/en: ejecuta primero scripts/extraer.py")
    return {
        archivo.stem.replace("__", "/"): jsonlax.cargar(archivo)
        for archivo in sorted(rutas.CATALOGO_EN.glob("*.json"))
    }
