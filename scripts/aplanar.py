"""Convierte una entrada JSON en pares (ruta_de_campo, texto) y permite reescribirlos."""
import re

_INDICE = re.compile(r"\[\d+\]")


def aplanar(valor, ruta=""):
    if isinstance(valor, str):
        yield ruta, valor
    elif isinstance(valor, dict):
        for k, v in valor.items():
            yield from aplanar(v, f"{ruta}.{k}" if ruta else k)
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            yield from aplanar(v, f"{ruta}[{i}]")


def campo_generico(ruta: str) -> str:
    """'aDesc[3].strText' -> 'aDesc[].strText'."""
    return _INDICE.sub("[]", ruta)


def asignar(entrada, ruta: str, texto: str):
    tokens = re.findall(r"[^.\[\]]+|\[\d+\]", ruta)
    obj = entrada
    for i, tok in enumerate(tokens):
        clave = int(tok[1:-1]) if tok.startswith("[") else tok
        if i == len(tokens) - 1:
            obj[clave] = texto
        else:
            obj = obj[clave]
