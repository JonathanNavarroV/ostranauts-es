"""Lectura tolerante de los JSON de Ostranauts (LitJson acepta comentarios, BOM y comas finales)."""
import json
import re

_COMA_FINAL = re.compile(r",(\s*[\]}])")


def quitar_comentarios(texto: str) -> str:
    salida = []
    i, n = 0, len(texto)
    en_cadena = False
    while i < n:
        c = texto[i]
        if en_cadena:
            salida.append(c)
            if c == "\\" and i + 1 < n:
                salida.append(texto[i + 1])
                i += 2
                continue
            if c == '"':
                en_cadena = False
            i += 1
            continue
        if c == '"':
            en_cadena = True
            salida.append(c)
            i += 1
        elif texto.startswith("//", i):
            fin = texto.find("\n", i)
            i = n if fin < 0 else fin
        elif texto.startswith("/*", i):
            fin = texto.find("*/", i + 2)
            i = n if fin < 0 else fin + 2
        else:
            salida.append(c)
            i += 1
    return "".join(salida)


def _quitar_comas_finales(texto: str) -> str:
    # Solo fuera de cadenas: se procesa por segmentos separados por comillas no escapadas.
    partes = re.split(r'("(?:[^"\\]|\\.)*")', texto, flags=re.S)
    for idx in range(0, len(partes), 2):
        partes[idx] = _COMA_FINAL.sub(r"\1", partes[idx])
    return "".join(partes)


def cargar(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        texto = f.read()
    texto = _quitar_comas_finales(quitar_comentarios(texto))
    return json.loads(texto, strict=False)


def guardar(ruta, datos):
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
        f.write("\n")
