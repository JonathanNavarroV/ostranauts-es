"""Marcas dentro de los textos y validación de traducciones.

El motor del juego reemplaza las marcas entre corchetes. Hay tres clases:
  - conservar: roles que se reemplazan por un nombre o dato ([us], [them], [3rd], [itm],
    [them-shipfriendly], [us-firstname]...). Deben quedar idénticas en la traducción.
  - pronombre: [us-pos], [them-subj], [3rd-obj], [us-reflexive]... El juego produce
    his/her/their, he/she... en inglés, así que en español se reemplazan por texto.
  - verbo: [is], [has], [says], [us-asks], [them-contractIs]... El juego conjuga el verbo
    en inglés, así que en español se reemplazan por el verbo ya conjugado.
Este criterio se dedujo de los datos (y coincide con lo que hace el mod chino).
"""
import collections
import re

CORCHETES = re.compile(r"\[[^\[\]\s|]{1,40}\]")
# Marca con una opción por género: [us-custom-characterGenderCond|him|her|them]. Las opciones se traducen.
CONDICIONALES = re.compile(r"\[([A-Za-z0-9]+-custom-[A-Za-z]+)((?:\|[^\[\]|]*)+)\]")
ETIQUETAS = re.compile(r"</?[A-Za-z][^<>]{0,60}>")

ROLES = {
    "us", "them", "3rd", "they", "contact", "target", "protag", "data", "x", "itm", "object",
    "purple", "Pin", "Unpin", "txt1", "DOCKID", "lead_detective", "deadbody", "racing_icon",
}
ATRIBUTOS_DE_NOMBRE = {
    "regID", "shipfriendly", "shipname", "firstname", "surname", "fullname", "captain",
    "age", "homeworld", "friendly",
}
ATRIBUTOS_PRONOMBRE = {"pos", "subj", "obj", "reflexive"}

CONSERVAR, PRONOMBRE, VERBO = "conservar", "pronombre", "verbo"


def _rol(marca: str) -> str:
    return marca[1:-1].partition("-")[0]


def clasificar(marca: str) -> str:
    interior = marca[1:-1]
    rol, _, atributo = interior.partition("-")
    if rol not in ROLES:
        return VERBO
    if not atributo or atributo in ATRIBUTOS_DE_NOMBRE:
        return CONSERVAR
    if atributo in ATRIBUTOS_PRONOMBRE:
        return PRONOMBRE
    return VERBO  # [them-needs], [us-contractIs]...


def marcas_a_conservar(texto: str) -> collections.Counter:
    return collections.Counter(m for m in CORCHETES.findall(texto) if clasificar(m) == CONSERVAR)


def marcas_a_reemplazar(texto: str) -> list:
    return [m for m in CORCHETES.findall(texto) if clasificar(m) != CONSERVAR]


def _espacio_inicial(texto):
    return texto[: len(texto) - len(texto.lstrip())]


def _espacio_final(texto):
    return texto[len(texto.rstrip()):]


def _diferencia(nombre, esperado: collections.Counter, obtenido: collections.Counter):
    if esperado == obtenido:
        return []
    faltan = esperado - obtenido
    sobran = obtenido - esperado
    detalle = []
    if faltan:
        detalle.append("faltan " + " ".join(sorted(faltan.elements())))
    if sobran:
        detalle.append("sobran " + " ".join(sorted(sobran.elements())))
    return [f"{nombre}: {'; '.join(detalle)}"]


def validar(original: str, traduccion) -> list:
    """Devuelve la lista de problemas (vacía si la traducción es válida)."""
    if not isinstance(traduccion, str) or not traduccion.strip():
        return ["traducción vacía"]
    problemas = []
    # Cada marca del original debe aparecer al menos una vez; repetirla u omitir una repetición es
    # válido en español. Se puede agregar un rol que el original ya nombra en otra forma
    # ("[them-pos] errors" → "los errores de [them]"), pero no uno nuevo.
    esperadas, obtenidas = set(marcas_a_conservar(original)), set(marcas_a_conservar(traduccion))
    roles_del_original = {_rol(m) for m in CORCHETES.findall(original)}
    faltan = sorted(esperadas - obtenidas)
    sobran = sorted(m for m in obtenidas - esperadas if _rol(m) not in roles_del_original)
    if faltan:
        problemas.append("marcas: faltan " + " ".join(faltan))
    if sobran:
        problemas.append("marcas: sobran " + " ".join(sobran))
    problemas += _diferencia("etiquetas",
                             collections.Counter(ETIQUETAS.findall(original)),
                             collections.Counter(ETIQUETAS.findall(traduccion)))
    problemas += _diferencia("marcas de género",
                             collections.Counter(f"[{p}|×{o.count('|')}]" for p, o in CONDICIONALES.findall(original)),
                             collections.Counter(f"[{p}|×{o.count('|')}]" for p, o in CONDICIONALES.findall(traduccion)))
    en_ingles = marcas_a_reemplazar(traduccion)
    if en_ingles:
        problemas.append("quedaron marcas que el juego mostraría en inglés: " + " ".join(en_ingles))
    if original.count("\n") != traduccion.count("\n"):
        problemas.append(f"saltos de línea: {original.count(chr(10))} → {traduccion.count(chr(10))}")
    if _espacio_inicial(original) != _espacio_inicial(traduccion) or _espacio_final(original) != _espacio_final(traduccion):
        problemas.append("no conserva los espacios o saltos del inicio/final")
    return problemas
