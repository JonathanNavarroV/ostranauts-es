"""Reglas del complemento para frases que el código del juego arma pegando piezas.

- Ficha de un tripulante (GUITooltip.SetTooltipCrew): "Nombre, <b>Captain</b>, <b>Active Shift:</b> Work".
- Motivo de una tarea fallida (Interaction.FailReasons y WorkManager): "Last attempt by Nombre" y
  "<motivos> Missing item: Is X. Item present but, Not Enough: Y".
- Contactos nuevos al elegir carrera (Interaction.ApplyEffects): "New Padre: Nombre, Carrera from Colonia."
- Pantalla de carga (StarSystem.Init): "Spawning Station: VLA00".
- Avance rápido (GUIFFWD.GetCollisionInfo): "Checking flight path... DANGER: Nave (ID) will collide with X in T".
Las etiquetas sueltas de la ficha ("<b>Current:</b>", "none"…) están en catalogo/es/interfaz.json.
"""
import itertools

from frases_registro import _regla

ROLES = {"Captain": "Capitán", "Crew": "Tripulante"}
TURNOS = {"Work": "Trabajo", "Sleep": "Descanso", "Free": "Libre"}

# El juego repite cada pieza por objeto faltante; hasta tres de cada una cubre los casos reales.
MAX_PIEZAS = 3


def reglas_ficha():
    lineas = []
    roles = [(f", <b>{en}</b>", f", <b>{es}</b>") for en, es in ROLES.items()] + [("", "")]
    for (rol_en, rol_es), (turno_en, turno_es) in itertools.product(roles, TURNOS.items()):
        lineas.append(_regla(
            rf"^(?<n>.+?){rol_en}, <b>Active Shift:</b> {turno_en}$",
            f"${{n}}{rol_es}, <b>Turno activo:</b> {turno_es}"))
    return lineas


def _pieza_falta(i):
    return (rf" Missing item(?<fx{i}> x\d+)?: (?:Is )?(?<f{i}>.+?)",
            f" Falta${{fx{i}}}: ${{f{i}}}")


def _pieza_insuficiente(i):
    return (rf" Item present but,(?<ix{i}> \d+ x)? Not Enough: (?<i{i}>.+?)",
            f" Insuficiente${{ix{i}}}: ${{i{i}}}")


def reglas_fallos():
    lineas = [
        _regla(r"^Last attempt by (?<n>.+)$", "Último intento: ${n}"),
        _regla(r"^Claimed by (?<n>.+)$", "Tomada por ${n}"),
    ]
    # Las reglas r: se prueban en orden y la primera que calza gana: primero las de más piezas.
    for faltas, insuficientes in sorted(itertools.product(range(MAX_PIEZAS + 1), repeat=2),
                                        key=sum, reverse=True):
        if not faltas and not insuficientes:
            continue
        piezas = [_pieza_falta(i) for i in range(faltas)] + [_pieza_insuficiente(i) for i in range(insuficientes)]
        patron = "^(?<pre>.*?)" + "".join(p for p, _ in piezas) + "$"
        reemplazo = "${pre}" + "".join(r for _, r in piezas)
        lineas.append(_regla(patron, reemplazo))
    return lineas


def reglas_sueltas():
    return [
        # "New" se omite: "Nuevo"/"Nueva" dependería del parentesco, que ya llega traducido.
        _regla(r"^New (?<r>[^:]+): (?<n>[^,]+), (?<c>.+?) from (?<h>.+)$", "${r}: ${n}, ${c} de ${h}"),
        _regla(r"^Spawning Station: (?<s>.+)$", "Cargando estación: ${s}"),
        _regla(r"^Checking flight path\.\.\. DANGER: (?<n>.+?) \((?<id>[^)]+)\) will collide with (?<x>.+?) in (?<t>.+)$",
               "Verificando trayectoria de vuelo... PELIGRO: ${n} (${id}) chocará con ${x} en ${t}"),
        _regla(r"^Checking flight path\.\.\. DANGER: Atmospheric Entry with (?<x>.+?) in (?<t>.+)$",
               "Verificando trayectoria de vuelo... PELIGRO: entrada atmosférica en ${x} en ${t}"),
        _regla(r"^Checking flight path\.\.\. DANGER: Collision predicted with (?<x>.+?) in (?<t>.+)$",
               "Verificando trayectoria de vuelo... PELIGRO: colisión prevista con ${x} en ${t}"),
        _regla(r"^Checking flight path\.\.\.ALL CLEAR: Closest approach to (?<x>.+?) at (?<d>.+)$",
               "Verificando trayectoria de vuelo... DESPEJADO: máxima aproximación a ${x} a ${d}"),
    ]


def reglas():
    return reglas_ficha() + reglas_fallos() + reglas_sueltas()
