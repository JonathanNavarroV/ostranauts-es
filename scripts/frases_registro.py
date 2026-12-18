"""Reglas de XUnity para frases del registro de eventos que el código del juego arma en inglés.

El juego pega trozos fijos en inglés ("now considers", "'s", "with a") con datos que el mod ya
traduce (nombres de relación, partes del cuerpo, ataques), así que la frase sale mezclada:
    "Kiara now considers Amy a(n) Conocido!"
    "Kiara scratched Amy's brazo superior izquierdo with a puñalada de cuchilla."
Como el orden de las palabras cambia, se reescribe la frase entera con una regex por verbo.
"""
import re
import sys

import jsonlax
import rutas

LOOT_HERIDAS = rutas.DATOS_JUEGO / "loot" / "loot_wounds.json"
LISTAS_DE_VERBOS = ("TXTBluntVerbs", "TXTCutVerbs")

# Verbo en pasado (Wound.Damage) -> (verbo con complemento de persona, sustantivo para la forma pasiva).
# El sustantivo evita concordar un participio con el género de la víctima, que no conocemos.
VERBOS = {
    # golpes
    "bruised": ("magulló a", "magulladura"),
    "whipped": ("azotó a", "azote"),
    "battered": ("apaleó a", "paliza"),
    "pelted": ("golpeó a", "golpe"),
    "smacked": ("le dio un golpazo a", "golpazo"),
    "pounded": ("aporreó a", "aporreo"),
    "crushed": ("aplastó a", "aplastamiento"),
    "smashed": ("machacó a", "machacadura"),
    "whaled on": ("molió a golpes a", "molienda a golpes"),
    "demolished": ("hizo pedazos a", "destrozo total"),
    # cortes
    "grazed": ("rozó a", "roce"),
    "scratched": ("rasguñó a", "rasguño"),
    "cut": ("cortó a", "corte"),
    "slashed": ("acuchilló a", "cuchillada"),
    "lacerated": ("laceró a", "laceración"),
    "gashed": ("le abrió un tajo a", "tajo"),
    "carved into": ("le hizo un tajo profundo a", "tajo profundo"),
    "tore open": ("desgarró a", "desgarro"),
    "mauled": ("destrozó a", "destrozo"),
    "shredded": ("despedazó a", "despedazamiento"),
    # fijos del código
    "damaged": ("dañó a", "daño"),
    "barely affected": ("apenas afectó a", "apenas afectada"),
}
PARTES_FIJAS = {"armor": "armadura"}


def verbos_del_juego():
    datos = jsonlax.cargar(LOOT_HERIDAS)
    verbos = []
    for entrada in datos:
        if entrada.get("strName") in LISTAS_DE_VERBOS:
            verbos += [co.split("=")[0] for co in entrada.get("aCOs", [])]
    return verbos + ["damaged", "barely affected"]


def _regla(patron, reemplazo):
    # XUnity separa clave y valor en el primer "=" sin escapar; en el valor "$$" es un "$" literal.
    return f'r:"{patron.replace("=", chr(92) + "=")}"={reemplazo.replace("=", chr(92) + "=")}'


def reglas_heridas(verbos):
    lineas = []
    for verbo in verbos:
        activo, sustantivo = VERBOS[verbo]
        v = re.escape(verbo)
        # "armor" viene fijo en inglés del código; va antes que la regla general de la parte.
        for parte_en, parte_es in [("armor", PARTES_FIJAS["armor"]), ("(?<parte>.+?)", "${parte}")]:
            # Con atacante: "A verbo B's parte[ with a arma]."
            lineas.append(_regla(f"^(?<a>.+?) {v} (?<b>.+)'s {parte_en} with a (?<arma>.+)\\.$",
                                 f"${{a}} {activo} ${{b}} ({parte_es}, con ${{arma}})."))
            lineas.append(_regla(f"^(?<a>.+?) {v} (?<b>.+)'s {parte_en}\\.$",
                                 f"${{a}} {activo} ${{b}} ({parte_es})."))
            # Sin atacante: "B's parte was verbo[ with a arma]."
            lineas.append(_regla(f"^(?<b>.+)'s {parte_en} was {v} with a (?<arma>.+)\\.$",
                                 f"${{b}} ({parte_es}): {sustantivo}, con ${{arma}}."))
            lineas.append(_regla(f"^(?<b>.+)'s {parte_en} was {v}\\.$",
                                 f"${{b}} ({parte_es}): {sustantivo}."))
    return lineas


def reglas_relaciones():
    return [
        _regla(r"^(?<a>.+?) now considers (?<b>.+) a\(n\) (?<rel>.+)!$", "¡${a} ahora considera a ${b} como ${rel}!"),
        _regla(r"^(?<a>.+?) no longer considers (?<b>.+) a\(n\) (?<rel>.+)!$", "${a} ya no considera a ${b} como ${rel}."),
        # Reputación entre personas y facciones (CondOwner.ApplyFactionReps); el número va con 2 decimales.
        _regla(r"^(?<a>.+?) changed their view of (?<b>.+) by (?<n>[-+]?[0-9.,]+)$", "${a} cambió su opinión de ${b} en ${n}"),
    ]


def reglas():
    verbos = verbos_del_juego()
    faltan = [v for v in verbos if v not in VERBOS]
    if faltan:
        print(f"aviso: verbos de heridas sin traducir en frases_registro.py: {faltan}", file=sys.stderr)
    return reglas_relaciones() + reglas_heridas([v for v in verbos if v in VERBOS])
