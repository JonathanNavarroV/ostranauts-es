"""Traduce los manuales largos a partir de los PDF que el juego trae junto a cada manual.

Las páginas del juego (images/manuals/<manual>/NNN.png) son renders de esos PDF. Para cada página:
se extraen los párrafos con su estilo, se borra el texto original del PDF (las imágenes y los trazos
quedan) y se escribe la traducción en la misma caja. La página se renderiza al tamaño del PNG original.

Las traducciones viven en catalogo/es/manuales.json ({texto en inglés: traducción}); el texto en
inglés lleva <b> e <i> para las partes en negrita o cursiva.
    python manuales_pdf.py lotes            exporta a trabajo/manuales_pdf/lotes los párrafos sin traducir
    python manuales_pdf.py incorporar       valida trabajo/manuales_pdf/respuestas y las agrega al catálogo
    python manuales_pdf.py muestra M P      renderiza la página P del manual M en trabajo/manuales_pdf
"""
import hashlib
import html
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf
import pymupdf_fonts

import jsonlax
import rutas

CARPETA_MANUALES = rutas.DATOS_JUEGO.parent / "images" / "manuals"
CATALOGO = rutas.CATALOGO_ES / "manuales.json"
TRABAJO = rutas.TRABAJO / "manuales_pdf"
FUENTES_WINDOWS = Path(r"C:\Windows\Fonts")
TAM_LOTE = 25

# Familia CSS por familia del PDF: archivos (normal, negrita, cursiva, negrita cursiva).
# Las fuentes del PDF vienen recortadas a los caracteres usados (sin ñ ni tildes), por eso se sustituyen.
FAMILIAS = {
    "Arial": ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"),
    "DroidSans": ("notos", "notosbo", "notosit", "notosbi"),  # Noto Sans es la sucesora de Droid Sans
    "RobotoMono": ("fimo", "fimbo", "fimo", "fimbo"),
    "RockSalt": ("Inkfree.ttf",) * 4,
}
VIÑETAS = set("►•●○▪■◦–-o")


@dataclass
class Manual:
    carpeta: str
    unir_renglones: bool = False  # el PDF trae cada renglón como bloque aparte (manual de fusión)
    hueco_palabras: float = 1.5  # hueco máximo entre palabras de un renglón justificado, en tamaños de letra


MANUALES = [
    Manual("Polaris Standard Navigation Console User Manual and Pilot Handbook"),
    Manual("Environmental Control Systems Certification Guide"),
    Manual("Fusion Reactor Manual", unir_renglones=True, hueco_palabras=2.5),
    Manual("DON'T CRASH"),
]


@dataclass
class Parrafo:
    renglones: list = field(default_factory=list)  # listas de spans de PyMuPDF (sin viñetas)

    @property
    def spans(self):
        return [s for renglon in self.renglones for s in renglon]

    @property
    def caja(self):
        return pymupdf.Rect(*_union(s["bbox"] for s in self.spans))

    @property
    def principal(self):
        """Span que define el estilo del párrafo: el de más caracteres."""
        return max(self.spans, key=lambda s: len(s["text"].strip()))

    @property
    def texto(self):
        partes = []
        for i, renglon in enumerate(self.renglones):
            if i and partes and not partes[-1].endswith(("-", " ")):
                partes.append(" ")
            partes.extend(_con_estilo(s, self.principal) for s in renglon)
        return re.sub(r"\s+", " ", _fusionar_etiquetas("".join(partes))).strip()


def _union(cajas):
    cajas = list(cajas)
    return (min(c[0] for c in cajas), min(c[1] for c in cajas), max(c[2] for c in cajas), max(c[3] for c in cajas))


def _familia(span):
    nombre = span["font"].split("+")[-1]
    return next((f for f in FAMILIAS if nombre.startswith(f)), "Arial")


def _negrita(span):
    return bool(span["flags"] & 16) or bool(re.search(r"Bold|Black|Heavy", span["font"]))


def _cursiva(span):
    return bool(span["flags"] & 2) or bool(re.search(r"Italic|Oblique", span["font"]))


def _con_estilo(span, principal):
    texto = html.escape(span["text"], quote=False)
    if not texto.strip():
        return texto
    if _negrita(span) and not _negrita(principal):
        texto = f"<b>{texto}</b>"
    if _cursiva(span) and not _cursiva(principal):
        texto = f"<i>{texto}</i>"
    return texto


def _fusionar_etiquetas(texto):
    return re.sub(r"</(b|i)>(\s*)<\1>", r"\2", texto)


def _sin_viñeta(spans):
    if spans and spans[0]["text"].strip() in VIÑETAS and len(spans) > 1:
        return spans[1:]
    if len(spans) == 1 and spans[0]["text"].strip() in VIÑETAS:
        return []
    return spans


def _bloques_de_texto(pagina, manual):
    """Bloques de texto de la página. En el texto justificado el PDF trae cada palabra como renglón (o bloque)
    aparte: lo que sigue en la misma altura y a poca distancia se junta en un solo renglón."""
    bloques = []
    for bloque in pagina.get_text("dict")["blocks"]:
        if bloque["type"] != 0:
            continue
        renglones = []
        for renglon in bloque["lines"]:
            if renglones and _sigue_en_el_renglon(renglones[-1], renglon, manual):
                _juntar(renglones[-1], renglon)
            else:
                renglones.append(renglon)
        bloque["lines"] = renglones
        anterior = bloques[-1] if bloques else None
        if anterior and len(renglones) == 1 and _sigue_en_el_renglon(anterior["lines"][-1], renglones[0], manual):
            _juntar(anterior["lines"][-1], renglones[0])
            anterior["bbox"] = _union([anterior["bbox"], bloque["bbox"]])
            continue
        bloques.append(bloque)
    return bloques


def _juntar(renglon, siguiente):
    renglon["spans"] = renglon["spans"] + [_espacio(renglon)] + siguiente["spans"]
    renglon["bbox"] = _union([renglon["bbox"], siguiente["bbox"]])


def _sigue_en_el_renglon(renglon, siguiente, manual):
    tam = max(s["size"] for s in renglon["spans"])
    return (abs(renglon["bbox"][1] - siguiente["bbox"][1]) < 1.5
            and 0 <= siguiente["bbox"][0] - renglon["bbox"][2] < manual.hueco_palabras * tam)


def _espacio(renglon):
    ultimo = renglon["spans"][-1]
    x = ultimo["bbox"][2]
    return dict(ultimo, text=" ", bbox=(x, ultimo["bbox"][1], x, ultimo["bbox"][3]))


def _renglones(pagina, manual):
    for bloque in _bloques_de_texto(pagina, manual):
        renglones = [(_sin_viñeta(r["spans"]), r["spans"]) for r in bloque["lines"]]
        # Un renglón que solo tiene la viñeta marca el inicio de un punto: se une al siguiente.
        yield bloque, [(limpio, len(limpio) < len(original) or (i and not renglones[i - 1][0]))
                       for i, (limpio, original) in enumerate(renglones)]


def _texto(renglon):
    return "".join(s["text"] for s in renglon)


def _cabia_en(renglon_anterior, renglon, borde_derecho):
    """¿La primera palabra del renglón cabía al final del anterior? Si cabía, el anterior terminó el párrafo."""
    texto = _texto(renglon).strip()
    caja = _union(s["bbox"] for s in renglon)
    ancho_letra = (caja[2] - caja[0]) / max(len(texto), 1)
    primera_palabra = len(texto.split()[0]) + 1 if texto else 0
    return _union(s["bbox"] for s in renglon_anterior)[2] + primera_palabra * ancho_letra < borde_derecho - 1


def _corta_parrafo(renglon_anterior, renglon, borde_derecho):
    return (bool(re.search(r"[.…�]{3,}\s*\d+\s*$", _texto(renglon_anterior)))
            or _cabia_en(renglon_anterior, renglon, borde_derecho))


def _continua(parrafo, bloque, margen_izquierdo, margen_derecho):
    """En el manual de fusión cada renglón es un bloque: el bloque sigue al párrafo si el renglón anterior
    llegó al margen derecho y este empieza en el margen izquierdo, justo debajo."""
    return (_union(s["bbox"] for s in parrafo.renglones[-1])[2] >= margen_derecho - 12
            and min(abs(bloque["bbox"][0] - margen_izquierdo), abs(bloque["bbox"][0] - parrafo.caja.x0)) < 2 and abs(bloque["bbox"][1] - parrafo.caja.y1) < 6)


def parrafos(pagina, manual):
    resultado = []
    bloques = _bloques_de_texto(pagina, manual)
    margen_derecho = max((b["bbox"][2] for b in bloques), default=0)
    margen_izquierdo = min((b["bbox"][0] for b in bloques), default=0)
    for bloque, renglones in _renglones(pagina, manual):
        nuevo_punto = [viñeta for r, viñeta in renglones if _texto(r).strip()]
        renglones = [r for r, _ in renglones if _texto(r).strip()]
        if not renglones:
            continue
        anterior = resultado[-1] if resultado else None
        if manual.unir_renglones and anterior and _continua(anterior, bloque, margen_izquierdo, margen_derecho):
            anterior.renglones.append(renglones.pop(0))
        else:
            resultado.append(Parrafo([renglones.pop(0)]))
        for renglon, viñeta in zip(renglones, nuevo_punto[1:]):
            actual = resultado[-1]
            if viñeta or _corta_parrafo(actual.renglones[-1], renglon, bloque["bbox"][2]):
                resultado.append(Parrafo([renglon]))
            else:
                actual.renglones.append(renglon)
    return [p for p in resultado if re.search(r"[A-Za-z]{2}", p.texto)]


def clave(texto):
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:12]


def _pdf(manual):
    return next((CARPETA_MANUALES / manual.carpeta).glob("*.pdf"))


def _paginas(manual):
    documento = pymupdf.open(_pdf(manual))
    for numero, pagina in enumerate(documento):
        yield documento, numero, pagina


# --- Render -------------------------------------------------------------------------------------

def _archivo_fuente(nombre):
    if nombre in pymupdf_fonts.fontdescriptors:
        return pymupdf_fonts.myfont(nombre)
    return (FUENTES_WINDOWS / nombre).read_bytes()


def _css_fuentes():
    reglas, archivo = [], pymupdf.Archive()
    for familia, archivos in FAMILIAS.items():
        for (peso, estilo), nombre in zip([("normal", "normal"), ("bold", "normal"), ("normal", "italic"),
                                          ("bold", "italic")], archivos):
            ruta = f"{familia}-{peso}-{estilo}.ttf"
            archivo.add((_archivo_fuente(nombre), ruta), "")
            reglas.append(f"@font-face {{font-family: {familia}; font-weight: {peso}; font-style: {estilo};"
                          f" src: url({ruta});}}")
    return "\n".join(reglas), archivo


def _alineacion(parrafo):
    renglones = [_union(s["bbox"] for s in r) for r in parrafo.renglones]
    if len(renglones) < 2:
        return "left"
    izquierdas = [r[0] for r in renglones]
    centros = [(r[0] + r[2]) / 2 for r in renglones]
    if max(izquierdas) - min(izquierdas) > 4 and max(centros) - min(centros) < 4:
        return "center"
    return "left"


def _html(parrafo, traduccion, centrado, con_sangria=True):
    span = parrafo.principal
    renglones = [_union(s["bbox"] for s in r) for r in parrafo.renglones]
    color = f"#{span['color']:06x}"
    interlineado = (renglones[-1][1] - renglones[0][1]) / (len(renglones) - 1) if len(renglones) > 1 else span["size"] * 1.15
    sangria = renglones[0][0] - min(r[0] for r in renglones) if con_sangria else 0
    estilo = (f"font-family: {_familia(span)}; font-size: {span['size']:.2f}px; color: {color};"
              f" line-height: {interlineado:.2f}px; text-align: {'center' if centrado else 'left'}; text-indent: {sangria:.1f}px;"
              f" font-weight: {'bold' if _negrita(span) else 'normal'};"
              f" font-style: {'italic' if _cursiva(span) else 'normal'}; margin: 0;")
    return f'<p style="{estilo}">{traduccion}</p>'


def _obstaculos(pagina, parrafos_pagina):
    """Lo que el texto traducido no puede pisar: otros párrafos, imágenes y trazos (bordes de tablas)."""
    cajas = [p.caja for p in parrafos_pagina]
    cajas += [pymupdf.Rect(b["bbox"]) for b in pagina.get_text("dict")["blocks"] if b["type"] == 1]
    cajas += [d["rect"] for d in pagina.get_drawings() if d["rect"].width < 2 or d["rect"].height < 2]
    return cajas


def _se_superponen(a0, a1, b0, b1):
    return a0 < b1 - 0.5 and b0 < a1 - 0.5


def _libre_a_los_lados(caja, otros, limite):
    derecha = min([o.x0 for o in otros if o.x0 >= caja.x1 - 0.5 and _se_superponen(o.y0, o.y1, caja.y0, caja.y1)]
                  + [limite.x1]) - 2
    izquierda = max([o.x1 for o in otros if o.x1 <= caja.x0 + 0.5 and _se_superponen(o.y0, o.y1, caja.y0, caja.y1)]
                    + [limite.x0]) + 2
    return izquierda, derecha


def _centrado(parrafo, obstaculos, limite):
    """Varios renglones con el mismo centro, o un renglón solo a igual distancia de lo que tiene a los lados."""
    if _alineacion(parrafo) == "center":
        return True
    caja = parrafo.caja
    if len(parrafo.renglones) > 1:
        return False
    izquierda, derecha = _libre_a_los_lados(caja, _otros(obstaculos, caja), limite)
    a_la_izquierda, a_la_derecha = caja.x0 - izquierda, derecha - caja.x1
    return min(a_la_izquierda, a_la_derecha) > 10 and abs(a_la_izquierda - a_la_derecha) < 0.4 * min(a_la_izquierda, a_la_derecha)


def _otros(obstaculos, caja):
    return [o for o in obstaculos if not (abs(o.x0 - caja.x0) < 0.5 and abs(o.y0 - caja.y0) < 0.5)]


def _caja_disponible(caja, obstaculos, limite, centrado):
    """Agranda la caja hacia la derecha (y a ambos lados si está centrada) y hacia abajo hasta chocar."""
    otros = _otros(obstaculos, caja)
    hacia_izquierda, derecha = _libre_a_los_lados(caja, otros, limite)
    izquierda = caja.x0
    if centrado:
        margen = min(caja.x0 - hacia_izquierda, derecha - caja.x1)
        izquierda, derecha = caja.x0 - margen, caja.x1 + margen
    abajo = min([o.y0 for o in otros if o.y0 >= caja.y1 - 0.5 and _se_superponen(o.x0, o.x1, izquierda, derecha)]
                + [limite.y1]) - 1
    return pymupdf.Rect(izquierda, caja.y0, max(derecha, caja.x1), max(abajo, caja.y1))


def traducir_pagina(documento, pagina, manual, traducciones):
    """Reemplaza en la página los párrafos traducidos. Devuelve cuántos reemplazó."""
    todos = parrafos(pagina, manual)
    reemplazos = [(p, traducciones[p.texto]) for p in todos if p.texto in traducciones]
    if not reemplazos:
        return 0
    obstaculos = _obstaculos(pagina, todos)
    margen = min(p.caja.x0 for p in todos)
    limite = pymupdf.Rect(margen, margen, pagina.rect.width - margen, pagina.rect.height - margen / 2)
    for parrafo, _ in reemplazos:
        for span in parrafo.spans:
            pagina.add_redact_annot(pymupdf.Rect(span["bbox"]))
    pagina.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                            text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    css, archivo = _css_fuentes()
    imagenes = [pymupdf.Rect(b["bbox"]) for b in pagina.get_text("dict")["blocks"] if b["type"] == 1]
    for parrafo, traduccion in reemplazos:
        centrado = _centrado(parrafo, obstaculos, limite)
        caja = parrafo.caja
        # Párrafo que empieza al lado de una imagen y sigue debajo: se escribe entero en la columna de al lado.
        rodea_imagen = any(caja.intersects(imagen) for imagen in imagenes)
        if rodea_imagen:
            caja.x0 = parrafo.renglones[0][0]["bbox"][0]
        amplia = _caja_disponible(caja, obstaculos, limite, centrado)
        caja.y1 += parrafo.principal["size"] * 0.3
        amplia.y1 = max(amplia.y1, caja.y1)
        html_parrafo = _html(parrafo, traduccion, centrado, con_sangria=not rodea_imagen)
        for rect, escala_minima in ((caja, 1), (amplia, 1), (amplia, 0)):
            sobrante, _ = pagina.insert_htmlbox(rect, html_parrafo, css=css, archive=archivo, scale_low=escala_minima)
            if sobrante >= 0:
                break
    return len(reemplazos)


def renderizar(manual, numero, traducciones, destino):
    png = CARPETA_MANUALES / manual.carpeta / f"{numero:03d}.png"
    documento = pymupdf.open(_pdf(manual))
    pagina = documento[numero]
    if not traducir_pagina(documento, pagina, manual, traducciones):
        return None
    ancho, alto = pymupdf.Pixmap(str(png)).width, pymupdf.Pixmap(str(png)).height
    matriz = pymupdf.Matrix(ancho / pagina.rect.width, alto / pagina.rect.height)
    destino.parent.mkdir(parents=True, exist_ok=True)
    pagina.get_pixmap(matrix=matriz, alpha=False).save(destino)
    return destino


def generar(carpeta_mod):
    traducciones = jsonlax.cargar(CATALOGO) if CATALOGO.exists() else {}
    hechos = []
    for manual in MANUALES:
        for _, numero, _ in _paginas(manual):
            destino = carpeta_mod / "images" / "manuals" / manual.carpeta / f"{numero:03d}.png"
            if renderizar(manual, numero, traducciones, destino):
                hechos.append(destino)
    return hechos


# --- Lotes de traducción ------------------------------------------------------------------------

def exportar_lotes():
    traducciones = jsonlax.cargar(CATALOGO) if CATALOGO.exists() else {}
    pendientes = {}
    for manual in MANUALES:
        for _, _, pagina in _paginas(manual):
            for parrafo in parrafos(pagina, manual):
                if parrafo.texto not in traducciones:
                    pendientes[clave(parrafo.texto)] = parrafo.texto
    carpeta = TRABAJO / "lotes"
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("lote_*.json"):
        viejo.unlink()
    items = [{"id": k, "en": v} for k, v in pendientes.items()]
    for n in range(0, len(items), TAM_LOTE):
        jsonlax.guardar(carpeta / f"lote_{n // TAM_LOTE:02d}.json", items[n:n + TAM_LOTE])
    print(f"{len(items)} párrafos en {(len(items) + TAM_LOTE - 1) // TAM_LOTE} lotes")


def problemas(en, es):
    """En las imágenes los corchetes son texto común, no marcas del juego: solo se revisan <b> e <i>."""
    etiquetas = re.compile(r"</?[bi]>")
    if sorted(etiquetas.findall(en)) != sorted(etiquetas.findall(es)):
        return ["etiquetas <b>/<i> distintas"]
    return [] if es.strip() else ["vacía"]


def incorporar():
    traducciones = jsonlax.cargar(CATALOGO) if CATALOGO.exists() else {}
    aceptados, rechazos = 0, []
    for ruta in sorted((TRABAJO / "lotes").glob("lote_*.json")):
        respuesta = TRABAJO / "respuestas" / ruta.name
        resp = jsonlax.cargar(respuesta) if respuesta.exists() else {}
        for item in jsonlax.cargar(ruta):
            es = resp.get(item["id"])
            fallas = ["sin respuesta"] if es is None else problemas(item["en"], es)
            if fallas:
                rechazos.append((item["en"], es, fallas))
                continue
            traducciones[item["en"]] = es
            aceptados += 1
    jsonlax.guardar(CATALOGO, dict(sorted(traducciones.items())))
    for en, es, fallas in rechazos:
        print(f"RECHAZADA {en[:70]!r} -> {(es or '')[:70]!r}: {fallas}")
    print(f"{aceptados} aceptadas, {len(rechazos)} rechazadas; manuales.json tiene {len(traducciones)} párrafos")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    orden = sys.argv[1]
    if orden == "lotes":
        exportar_lotes()
    elif orden == "incorporar":
        incorporar()
    elif orden == "muestra":
        manual = MANUALES[int(sys.argv[2])]
        traducciones = jsonlax.cargar(CATALOGO) if CATALOGO.exists() else {}
        if len(sys.argv) > 4 and sys.argv[4] == "identidad":
            documento = pymupdf.open(_pdf(manual))
            traducciones = {p.texto: p.texto for p in parrafos(documento[int(sys.argv[3])], manual)}
        print(renderizar(manual, int(sys.argv[3]), traducciones, TRABAJO / f"muestra_{sys.argv[2]}_{sys.argv[3]}.png"))
