"""Rutas del proyecto. Se pueden cambiar con variables de entorno."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

DATOS_JUEGO = Path(os.environ.get(
    "OSTRA_DATOS",
    r"C:\Program Files (x86)\Steam\steamapps\common\Ostranauts\Ostranauts_Data\StreamingAssets\data",
))
MOD_CHINO = Path(os.environ.get(
    "OSTRA_MOD_CHINO",
    r"C:\Program Files (x86)\Steam\steamapps\workshop\content\1022980\3755968626\data",
))

CATALOGO = RAIZ / "catalogo"
CATALOGO_EN = CATALOGO / "en"
CATALOGO_ES = CATALOGO / "es"
MEMORIA = CATALOGO_ES / "memoria.json"
TRABAJO = RAIZ / "trabajo"
LOTES = TRABAJO / "lotes"
RESPUESTAS = TRABAJO / "respuestas"
HECHO = TRABAJO / "hecho"
FALLIDOS = TRABAJO / "fallidos.json"
CAMPOS = CATALOGO / "campos_traducibles.json"
NO_TRADUCIR = CATALOGO / "no_traducir.json"
DIST = RAIZ / "dist"
NOMBRE_MOD = "OstranautsES"

# Carpetas que el juego no carga como datos o que son fuentes de otras salidas.
CARPETAS_EXCLUIDAS = {"schemas", "tsv/input", "archived_content"}


def ruta_relativa(ruta: Path, base: Path) -> str:
    return ruta.relative_to(base).as_posix()


def carpeta_de(rel: str) -> str:
    """Carpeta lógica de un archivo: primer nivel, o dos niveles en carpetas agrupadoras."""
    partes = rel.split("/")
    if partes[0] in {"attackmodes", "blueprints", "jobs", "market", "racing", "tsv"} and len(partes) > 2:
        if partes[0] == "tsv":
            return "/".join(partes[:4]) if len(partes) > 4 else "/".join(partes[:-1])
        return "/".join(partes[:2])
    return partes[0]


def archivos_json(base: Path):
    for ruta in sorted(base.rglob("*.json")):
        rel = ruta_relativa(ruta, base)
        if any(rel == c or rel.startswith(c + "/") for c in CARPETAS_EXCLUIDAS):
            continue
        yield rel, ruta
