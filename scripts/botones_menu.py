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

# Bahnschrift (DIN condensada, viene con Windows 10+) se parece a la letra original de los botones.
DIN = ("bahnschrift.ttf", "SemiBold Condensed")

# caja: dónde va el texto nuevo. Los botones están en perspectiva: las letras siguen verticales, pero
# la línea baja `pendiente` px por cada píxel hacia la derecha; `arriba` es el borde superior a la
# izquierda (None: el de las letras originales). Los tres botones grandes comparten forma; medido a ojo
# en CONTINUE y OPTIONS, porque la detección de letras también recoge brillos del botón.
# En la versión presionada (…In.png) el texto original está corrido 3 px a la derecha y 1 hacia arriba.
PRESIONADO = (3, -1)
CAJA_GRANDE = dict(x0=12, x1=72, arriba=26, alto=15, pendiente=0.09)

# zona: interior del botón donde está el texto original (sin el marco). Cada botón tiene su versión
# presionada (…In.png) con el texto corrido; zona y caja sirven para ambas.
BOTONES = {
    "GUIBtnNew": dict(texto="NUEVA", fuente=DIN, zona=(7, 15, 77, 52), caja=CAJA_GRANDE),
    "GUIBtnOptions": dict(texto="OPCIONES", fuente=DIN, zona=(7, 15, 77, 52), caja=CAJA_GRANDE),
    "GUIBtnContinue": dict(texto="CONTINUAR", fuente=DIN, zona=(7, 15, 77, 52), caja=CAJA_GRANDE),
    "GUIBtnCredits": dict(texto="CRÉDITOS", fuente=("ARIALNBI.TTF", None), zona=(15, 11, 68, 29),
                          caja=dict(x0=17, x1=66, arriba=None, alto=None, pendiente=0.04)),
}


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


def _fuente(fuente, tam):
    archivo, variante = fuente
    f = ImageFont.truetype(str(FUENTES / archivo), tam)
    if variante:
        f.set_variation_by_name(variante)
    return f


def _escribir(imagen, caja, texto, fuente, color, pendiente):
    """Escribe el texto derecho y lo inclina en vertical: las letras quedan verticales y la base baja."""
    x0, y0, x1, y1 = caja
    ancho, alto = (x1 - x0 + 1) * SOBREMUESTREO, (y1 - y0 + 1) * SOBREMUESTREO
    tam = alto * 2
    while True:
        f = _fuente(fuente, tam)
        izq, arr, der, aba = f.getbbox(texto)
        if (der - izq <= ancho and aba - arr <= alto) or tam < 8:
            break
        tam -= 2
    caida = int(abs(pendiente) * ancho) + 1
    capa = Image.new("RGBA", (ancho, alto + caida), (0, 0, 0, 0))
    ImageDraw.Draw(capa).text(((ancho - (der - izq)) // 2 - izq, (alto - (aba - arr)) // 2 - arr),
                              texto, font=f, fill=color + (255,))
    capa = capa.transform(capa.size, Image.AFFINE, (1, 0, 0, -pendiente, 1, 0), resample=Image.BICUBIC)
    capa = capa.resize((x1 - x0 + 1, (alto + caida) // SOBREMUESTREO), Image.LANCZOS)
    imagen.alpha_composite(capa, (x0, y0))


def traducir(imagen, boton, presionado=False):
    imagen = imagen.convert("RGBA")
    letras = _letras(imagen, boton["zona"])
    if not letras:
        return imagen
    _rellenar(imagen, {(x + dx, y + dy) for x, y in letras for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
    t = boton["caja"]
    ys = [y for _, y in letras]
    dx, dy = PRESIONADO if presionado else (0, 0)
    arriba = t["arriba"] + dy if t["arriba"] is not None else min(ys)
    alto = t["alto"] if t["alto"] is not None else max(ys) - min(ys)
    _escribir(imagen, (t["x0"] + dx, arriba, t["x1"] + dx, arriba + alto), boton["texto"], boton["fuente"],
              (12, 12, 12), t["pendiente"])
    return imagen


def generar(carpeta_mod):
    destino = carpeta_mod / "images"
    destino.mkdir(parents=True, exist_ok=True)
    hechos = []
    for nombre, boton in BOTONES.items():
        for variante in (nombre, nombre + "In"):
            origen = IMAGENES / f"{variante}.png"
            if origen.exists():
                traducir(Image.open(origen), boton, variante.endswith("In")).save(destino / origen.name)
                hechos.append(destino / origen.name)
    return hechos
