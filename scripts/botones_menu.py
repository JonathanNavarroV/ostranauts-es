"""Dibuja en español los botones del tablero del menú principal (StreamingAssets/images/GUIBtn*.png).

El juego carga esas imágenes desde su carpeta de datos, así que el mod las reemplaza igual que las
páginas del manual: se generan en <mod>/images/ al ejecutar generar_mod.py.
"""
import statistics
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import rutas

IMAGENES = rutas.DATOS_JUEGO.parent / "images"
FUENTES = Path(r"C:\Windows\Fonts")
SOBREMUESTREO = 8

# zona: interior del botón donde está el texto (sin el marco). Cada botón tiene su versión
# presionada (…In.png) con el texto corrido; la zona sirve para ambas.
BOTONES = {
    "GUIBtnNew": dict(texto="NUEVA", fuente="ARIALNB.TTF", zona=(7, 15, 77, 52)),
    "GUIBtnOptions": dict(texto="OPCIONES", fuente="ARIALNB.TTF", zona=(7, 15, 77, 52)),
    "GUIBtnContinue": dict(texto="CONTINUAR", fuente="ARIALNB.TTF", zona=(7, 15, 77, 52)),
    "GUIBtnCredits": dict(texto="CRÉDITOS", fuente="ARIALNBI.TTF", zona=(15, 11, 68, 29)),
}
INCLINACION = -2.5  # los botones están en perspectiva: el texto baja un poco hacia la derecha
MARGEN_LETRAS = 2


def _luminancia(pixel):
    return (pixel[0] * 299 + pixel[1] * 587 + pixel[2] * 114) / 1000


def _letras(imagen, zona):
    """Píxeles oscuros de la zona (las letras negras sobre el botón iluminado).

    Las manchas oscuras que tocan el borde de la zona son el marco del botón, no letras."""
    p = imagen.load()
    x0, y0, x1, y1 = zona
    puntos = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    mediana = statistics.median(_luminancia(p[punto]) for punto in puntos)
    oscuros = {punto for punto in puntos if mediana - _luminancia(p[punto]) > 45}
    letras = set()
    for mancha in _manchas(oscuros):
        if not any(x in (x0, x1) or y in (y0, y1) for x, y in mancha):
            letras |= mancha
    return letras


def _manchas(puntos):
    restantes = set(puntos)
    while restantes:
        pila, mancha = [restantes.pop()], set()
        while pila:
            x, y = pila.pop()
            mancha.add((x, y))
            for vecino in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if vecino in restantes:
                    restantes.remove(vecino)
                    pila.append(vecino)
        yield mancha


def _rellenar(imagen, mascara):
    """Rellena la máscara desde afuera hacia adentro con el promedio de los vecinos ya conocidos."""
    p = imagen.load()
    pendientes = set(mascara)
    vecindad = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]
    while pendientes:
        resueltos = {}
        for x, y in pendientes:
            vecinos = [p[x + dx, y + dy] for dx, dy in vecindad
                       if (x + dx, y + dy) not in pendientes
                       and 0 <= x + dx < imagen.width and 0 <= y + dy < imagen.height
                       and p[x + dx, y + dy][3] == 255]
            if len(vecinos) >= 2:
                resueltos[(x, y)] = tuple(sum(c[i] for c in vecinos) // len(vecinos) for i in range(4))
        if not resueltos:
            break
        for punto, color in resueltos.items():
            p[punto] = color
        pendientes -= resueltos.keys()


def _escribir(imagen, caja, texto, fuente_archivo, color):
    x0, y0, x1, y1 = caja
    ancho, alto = (x1 - x0 + 1) * SOBREMUESTREO, (y1 - y0 + 1) * SOBREMUESTREO
    tam = alto * 2
    while True:
        fuente = ImageFont.truetype(str(FUENTES / fuente_archivo), tam)
        izq, arr, der, aba = fuente.getbbox(texto)
        if (der - izq <= ancho and aba - arr <= alto) or tam < 8:
            break
        tam -= 2
    capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    ImageDraw.Draw(capa).text(((ancho - (der - izq)) // 2 - izq, (alto - (aba - arr)) // 2 - arr),
                              texto, font=fuente, fill=color + (255,))
    capa = capa.rotate(INCLINACION, resample=Image.BICUBIC).resize((x1 - x0 + 1, y1 - y0 + 1), Image.LANCZOS)
    imagen.alpha_composite(capa, (x0, y0))


def traducir(imagen, boton):
    imagen = imagen.convert("RGBA")
    letras = _letras(imagen, boton["zona"])
    if not letras:
        return imagen
    xs, ys = [x for x, _ in letras], [y for _, y in letras]
    alto_letras = max(ys) - min(ys)
    _rellenar(imagen, {(x + dx, y + dy) for x, y in letras for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
    # El texto en español es más largo: se usa todo el ancho de la zona, a la altura de las letras originales.
    zx0, _, zx1, _ = boton["zona"]
    caja = (zx0 + MARGEN_LETRAS, min(ys), zx1 - MARGEN_LETRAS, min(ys) + alto_letras)
    _escribir(imagen, caja, boton["texto"], boton["fuente"], (12, 12, 12))
    return imagen


def generar(carpeta_mod):
    destino = carpeta_mod / "images"
    destino.mkdir(parents=True, exist_ok=True)
    hechos = []
    for nombre, boton in BOTONES.items():
        for variante in (nombre, nombre + "In"):
            origen = IMAGENES / f"{variante}.png"
            if origen.exists():
                traducir(Image.open(origen), boton).save(destino / origen.name)
                hechos.append(destino / origen.name)
    return hechos
