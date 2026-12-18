"""Traduce páginas de manuales (imágenes con texto) a partir de especificaciones en manuales/*.json.

Cada especificación indica la imagen original del juego y una lista de bloques. Cada bloque:
    borrar      [x0, y0, x1, y1] (o lista de cajas) zona del texto original que se tapa con el fondo
    fondo       "oscuro" (texto claro) o "claro" (texto oscuro): qué píxeles ignorar al muestrear el fondo
    lados       costados de donde se toma el fondo (por defecto los cuatro: izquierda, derecha, arriba, abajo)
    texto       texto en español; "\\n" fuerza un salto. Si "ajustar" es true, además se ajusta al ancho
    paleta      colores de fondo; si está, el texto se borra por propagación (fondos planos con formas)
    relleno     color liso con que se pinta la caja (en vez de reconstruir el fondo)
    pos         [x, y] inicio de la primera línea (centro si alinear = "centro", borde derecho si "derecha")
    x_resto     x de las líneas siguientes (sangría francesa en listas numeradas)
    fuente o fuentes {normal, b, i, bi}, tam, interlineado, color, max_ancho, max_alto, alinear
    El texto admite <b>, <i>, <bi>, <c=#rrggbb> y </> para cerrar la última marca.
Si el texto no cabe en max_ancho / max_alto, se achica la fuente hasta que quepa.
No se versionan imágenes del juego: se generan en el mod desde el original.
"""
import collections
import json
import re
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import rutas

CARPETA_SPECS = rutas.RAIZ / "manuales"
ASSETS_JUEGO = rutas.DATOS_JUEGO.parent
FUENTES = Path(r"C:\Windows\Fonts")
TAM_MINIMO_RELATIVO = 0.6


def _es_fondo(pixel, fondo):
    luminancia = sum(pixel[:3]) / 3
    return luminancia < 140 if fondo == "oscuro" else luminancia > 150


def _terminos(x, y):
    """Base cuadrática para modelar un degradado suave: 1, x, y, x², y², xy (coordenadas normalizadas)."""
    return (1.0, x, y, x * x, y * y, x * y)


def _resolver(matriz, vector):
    """Eliminación de Gauss con pivoteo parcial (sistemas chicos, sin numpy)."""
    n = len(vector)
    a = [fila[:] + [v] for fila, v in zip(matriz, vector)]
    for col in range(n):
        pivote = max(range(col, n), key=lambda f: abs(a[f][col]))
        a[col], a[pivote] = a[pivote], a[col]
        if abs(a[col][col]) < 1e-12:
            continue
        for f in range(col + 1, n):
            factor = a[f][col] / a[col][col]
            for c in range(col, n + 1):
                a[f][c] -= factor * a[col][c]
    solucion = [0.0] * n
    for f in reversed(range(n)):
        if abs(a[f][f]) < 1e-12:
            continue
        solucion[f] = (a[f][n] - sum(a[f][c] * solucion[c] for c in range(f + 1, n))) / a[f][f]
    return solucion


def _ajustar_degradado(muestras):
    """Mínimos cuadrados por canal sobre [(x, y, (r, g, b))]."""
    filas = [_terminos(x, y) for x, y, _ in muestras]
    n = len(filas[0])
    ata = [[sum(f[i] * f[j] for f in filas) for j in range(n)] for i in range(n)]
    coeficientes = []
    for canal in range(3):
        atb = [sum(f[i] * color[canal] for f, (_, _, color) in zip(filas, muestras)) for i in range(n)]
        coeficientes.append(_resolver(ata, atb))
    return coeficientes


def _evaluar(coeficientes, x, y):
    t = _terminos(x, y)
    return tuple(max(0, min(255, round(sum(c * v for c, v in zip(coef, t))))) for coef in coeficientes)


LADOS = {"izquierda", "derecha", "arriba", "abajo"}


def borrar(imagen, caja, fondo, lados=LADOS, margen=4, anillo=14):
    """Tapa la zona con un degradado ajustado al fondo que la rodea.

    Se toman los píxeles de un anillo alrededor de la caja que parecen fondo (según `fondo`), se ajusta un
    degradado cuadrático y se descartan los que se alejan mucho (líneas, sombras, bordes de objetos).
    lados indica de qué costados del anillo se toman muestras (p. ej. sin "abajo" si debajo hay otro objeto)."""
    pixeles = imagen.load()
    ancho, alto = imagen.size
    x0, y0 = max(caja[0] - margen, 0), max(caja[1] - margen, 0)
    x1, y1 = min(caja[2] + margen, ancho - 1), min(caja[3] + margen, alto - 1)
    escala_x, escala_y = max(x1 - x0, 1), max(y1 - y0, 1)

    def normalizar(x, y):
        return (x - x0) / escala_x, (y - y0) / escala_y

    muestras = []
    for y in range(max(y0 - anillo, 0), min(y1 + anillo, alto - 1) + 1, 2):
        for x in range(max(x0 - anillo, 0), min(x1 + anillo, ancho - 1) + 1, 2):
            dentro = x0 <= x <= x1 and y0 <= y <= y1
            costados = {c for c, fuera in (("izquierda", x < x0), ("derecha", x > x1),
                                           ("arriba", y < y0), ("abajo", y > y1)) if fuera}
            if dentro or not costados <= set(lados):
                continue
            if _es_fondo(pixeles[x, y], fondo):
                muestras.append((*normalizar(x, y), pixeles[x, y][:3]))
    if len(muestras) < 12:
        return
    for _ in range(3):  # descartar valores atípicos y reajustar
        coeficientes = _ajustar_degradado(muestras)
        errores = [sum(abs(a - b) for a, b in zip(color, _evaluar(coeficientes, x, y))) for x, y, color in muestras]
        limite = max(statistics.median(errores) * 3, 6)
        filtradas = [m for m, e in zip(muestras, errores) if e <= limite]
        if len(filtradas) == len(muestras) or len(filtradas) < 12:
            break
        muestras = filtradas
    coeficientes = _ajustar_degradado(muestras)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            pixeles[x, y] = _evaluar(coeficientes, *normalizar(x, y)) + pixeles[x, y][3:]


def borrar_por_propagacion(imagen, caja, paleta, tolerancia=24, dilatacion=2):
    """Para fondos de colores planos con formas (p. ej. una flecha detrás del texto).

    Todo píxel de la caja que no se parezca a ningún color de la paleta se considera texto; se agranda
    esa máscara unos píxeles (bordes suavizados) y se rellena copiando el color de fondo más cercano."""
    pixeles = imagen.load()
    x0, y0, x1, y1 = caja
    vecindad = ((1, 0), (-1, 0), (0, 1), (0, -1))

    def es_fondo(color):
        return any(sum(abs(a - b) for a, b in zip(color[:3], ref)) <= tolerancia for ref in paleta)

    mascara = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if not es_fondo(pixeles[x, y])}
    for _ in range(dilatacion):
        mascara |= {(x + dx, y + dy) for x, y in mascara for dx, dy in vecindad
                    if x0 <= x + dx <= x1 and y0 <= y + dy <= y1}
    vecindad8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]

    def color_mas_frecuente(x, y, excluir):
        vecinos = [pixeles[x + dx, y + dy] for dx, dy in vecindad8
                   if (x + dx, y + dy) not in excluir and 0 <= x + dx < imagen.width and 0 <= y + dy < imagen.height]
        return collections.Counter(vecinos).most_common(1)[0][0] if vecinos else None

    pendientes = set(mascara)
    frontera = [p for p in mascara if any((p[0] + dx, p[1] + dy) not in mascara for dx, dy in vecindad)]
    while frontera:
        rellenados = []
        for x, y in frontera:
            color = color_mas_frecuente(x, y, pendientes)
            if color is not None:
                pixeles[x, y] = color
                rellenados.append((x, y))
        if not rellenados:
            break
        pendientes.difference_update(rellenados)
        frontera = list(dict.fromkeys((x + dx, y + dy) for x, y in rellenados for dx, dy in vecindad
                                      if (x + dx, y + dy) in pendientes))
    for _ in range(2):  # suavizado: cada píxel rellenado toma el color mayoritario de su entorno
        nuevos = {(x, y): color_mas_frecuente(x, y, ()) for x, y in mascara}
        for (x, y), color in nuevos.items():
            if color is not None:
                pixeles[x, y] = color


# --- Texto con formato ---------------------------------------------------------------------------
# Marcas: <b> negrita, <i> cursiva, <bi> negrita cursiva, <c=#rrggbb> color; </> (o </b>, </c>...) cierra la última.
_MARCA = re.compile(r"<(/(?:b|i|bi|c)?|b|i|bi|c=#[0-9a-fA-F]{6})>")
_cache_fuentes = {}


def _fuente(archivo, tam):
    clave = (archivo, tam)
    if clave not in _cache_fuentes:
        _cache_fuentes[clave] = ImageFont.truetype(str(FUENTES / archivo), tam)
    return _cache_fuentes[clave]


def _estado(pila, color_base):
    estilo, color = "normal", color_base
    for marca in pila:
        if marca.startswith("c="):
            color = tuple(int(marca[3 + i:5 + i], 16) for i in (0, 2, 4))
        else:
            estilo = marca
    return estilo, color


def _tramos(texto, color_base):
    """Divide el texto en [(fragmento, estilo, color)] según las marcas."""
    pila, tramos, pos = [], [], 0
    for marca in _MARCA.finditer(texto):
        if marca.start() > pos:
            tramos.append((texto[pos:marca.start()], *_estado(pila, color_base)))
        if marca.group(1).startswith("/"):
            if pila:
                pila.pop()
        else:
            pila.append(marca.group(1))
        pos = marca.end()
    if pos < len(texto):
        tramos.append((texto[pos:], *_estado(pila, color_base)))
    return tramos


def _palabras(tramos):
    """[(palabra, salto_antes)]: palabra = [(fragmento, estilo, color)]; una palabra vacía es línea en blanco."""
    palabras, actual, salto = [], [], False
    for fragmento, estilo, color in tramos:
        for parte in re.split(r"( |\n)", fragmento):
            if parte in (" ", "\n"):
                if actual:
                    palabras.append((actual, salto))
                    actual, salto = [], False
                if parte == "\n":
                    if salto:
                        palabras.append(([], True))
                    salto = True
            elif parte:
                actual.append((parte, estilo, color))
    if actual:
        palabras.append((actual, salto))
    return palabras


def _ancho(fragmentos, fuentes, tam, dibujo):
    return sum(dibujo.textlength(f, font=_fuente(fuentes.get(e, fuentes["normal"]), tam)) for f, e, _ in fragmentos)


def _maquetar(palabras, fuentes, tam, anchos, dibujo):
    """Ajuste de línea; anchos(i) es el ancho disponible de la línea i."""
    lineas, linea, ancho_linea = [], [], 0.0
    espacio = dibujo.textlength(" ", font=_fuente(fuentes["normal"], tam))
    for palabra, salto in palabras:
        ancho_palabra = _ancho(palabra, fuentes, tam, dibujo)
        nuevo = ancho_linea + (espacio if linea else 0) + ancho_palabra
        if salto or (linea and nuevo > anchos(len(lineas))):
            lineas.append(linea)
            linea, nuevo = [], ancho_palabra
        if palabra:
            linea = linea + ([(" ", "normal", None)] if linea else []) + palabra
        ancho_linea = nuevo if palabra else 0.0
    lineas.append(linea)
    return lineas


def _componer(bloque, dibujo):
    """Elige el mayor tamaño con el que el bloque cabe en max_ancho / max_alto."""
    fuentes = dict(bloque.get("fuentes") or {})
    fuentes.setdefault("normal", bloque.get("fuente"))
    palabras = _palabras(_tramos(bloque["texto"], tuple(bloque["color"])))
    x, _ = bloque["pos"]
    x_resto = bloque.get("x_resto", x)
    tam_base, interlineado_base = bloque["tam"], bloque["interlineado"]

    def anchos(i):
        return bloque["max_ancho"] - (x - x_resto if i == 0 else 0)

    tam = tam_base
    while True:
        interlineado = round(interlineado_base * tam / tam_base)
        limite = anchos if bloque.get("ajustar") else (lambda i: float("inf"))
        lineas = _maquetar(palabras, fuentes, tam, limite, dibujo)
        demasiado_ancha = any(_ancho(l, fuentes, tam, dibujo) > anchos(i) + 0.5 for i, l in enumerate(lineas))
        cabe = not demasiado_ancha and interlineado * len(lineas) <= bloque.get("max_alto", float("inf"))
        if cabe or tam <= tam_base * TAM_MINIMO_RELATIVO:
            if not cabe:
                print(f"  aviso: no cabe aun achicado: {bloque['texto'][:40]!r}", file=sys.stderr)
            return fuentes, lineas, interlineado, tam
        tam -= 1


def dibujar(imagen, bloque):
    dibujo = ImageDraw.Draw(imagen)
    fuentes, lineas, interlineado, tam = _componer(bloque, dibujo)
    x, y = bloque["pos"]
    x_resto = bloque.get("x_resto", x)
    alinear = bloque.get("alinear", "izquierda")
    for i, linea in enumerate(lineas):
        inicio = x if i == 0 else x_resto
        ancho = _ancho(linea, fuentes, tam, dibujo)
        if alinear == "centro":
            inicio -= ancho / 2
        elif alinear == "derecha":
            inicio -= ancho
        for fragmento, estilo, color in linea:
            fuente = _fuente(fuentes.get(estilo, fuentes["normal"]), tam)
            if color is not None:
                dibujo.text((inicio, y), fragmento, font=fuente, fill=color)
            inicio += dibujo.textlength(fragmento, font=fuente)
        y += interlineado
    return tam


def dibujar_lista(imagen, bloque):
    """Lista numerada que fluye hacia abajo: cada punto lleva un cuadro con su número.

    Campos: items, pos [x, y], x_resto, max_ancho (desde x_resto), max_alto, separacion, fuentes/fuente,
    tam, interlineado, color y caja_numero {x, ancho, alto, dy, color, color_texto, fuente, tam, dx, dy_texto}."""
    dibujo = ImageDraw.Draw(imagen)
    fuentes = dict(bloque.get("fuentes") or {})
    fuentes.setdefault("normal", bloque.get("fuente"))
    x, y0 = bloque["pos"]
    x_resto = bloque.get("x_resto", x)
    items = [_palabras(_tramos(texto, tuple(bloque["color"]))) for texto in bloque["items"]]

    def anchos(i):
        return bloque["max_ancho"] - (x - x_resto if i == 0 else 0)

    tam_base, tam = bloque["tam"], bloque["tam"]
    while True:
        escala = tam / tam_base
        interlineado = round(bloque["interlineado"] * escala)
        separacion = round(bloque["separacion"] * escala)
        maquetados = [_maquetar(palabras, fuentes, tam, anchos, dibujo) for palabras in items]
        alto = sum(len(l) for l in maquetados) * interlineado + separacion * (len(items) - 1)
        if alto <= bloque["max_alto"] or tam <= tam_base * TAM_MINIMO_RELATIVO:
            break
        tam -= 1
    caja = bloque["caja_numero"]
    fuente_numero = _fuente(caja["fuente"], round(caja["tam"] * escala))
    y = y0
    for numero, lineas in enumerate(maquetados, start=1):
        top = y + round(caja["dy"] * escala)
        dibujo.rectangle((caja["x"], top, caja["x"] + caja["ancho"], top + round(caja["alto"] * escala)),
                         fill=tuple(caja["color"]))
        dibujo.text((caja["x"] + caja["dx"], top + round(caja["dy_texto"] * escala)), f"{numero}.",
                    font=fuente_numero, fill=tuple(caja["color_texto"]))
        for i, linea in enumerate(lineas):
            inicio = x if i == 0 else x_resto
            for fragmento, estilo, color in linea:
                fuente = _fuente(fuentes.get(estilo, fuentes["normal"]), tam)
                if color is not None:
                    dibujo.text((inicio, y), fragmento, font=fuente, fill=color)
                inicio += dibujo.textlength(fragmento, font=fuente)
            y += interlineado
        y += separacion
    return tam


def traducir_pagina(spec, carpeta_mod):
    origen = ASSETS_JUEGO / spec["origen"]
    imagen = Image.open(origen).convert("RGBA")
    for bloque in spec["bloques"]:
        cajas = bloque.get("borrar") or []
        cajas = cajas if not cajas or isinstance(cajas[0], list) else [cajas]
        for caja in cajas:
            if "relleno" in bloque:  # fondo liso: se pinta directo
                ImageDraw.Draw(imagen).rectangle(caja, fill=tuple(bloque["relleno"]))
            elif "paleta" in bloque:
                borrar_por_propagacion(imagen, caja, [tuple(c) for c in bloque["paleta"]])
            else:
                borrar(imagen, caja, bloque.get("fondo", "oscuro"), bloque.get("lados", LADOS))
    tamanos = [dibujar_lista(imagen, bloque) if "items" in bloque else dibujar(imagen, bloque)
               for bloque in spec["bloques"] if bloque.get("texto") or bloque.get("items")]
    destino = carpeta_mod / spec["origen"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    imagen.save(destino)
    return destino, tamanos


def generar(carpeta_mod):
    resultados = []
    for ruta_spec in sorted(CARPETA_SPECS.glob("*.json")):
        with open(ruta_spec, encoding="utf-8") as f:
            spec = json.load(f)
        destino, tamanos = traducir_pagina(spec, carpeta_mod)
        resultados.append((ruta_spec.name, destino, tamanos))
    return resultados


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else rutas.DIST / rutas.NOMBRE_MOD
    for nombre, destino, tamanos in generar(salida):
        print(f"{nombre} -> {destino}  tamaños: {tamanos}")
