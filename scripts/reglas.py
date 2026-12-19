"""Reglas de catalogo/campos_traducibles.json: ubican los textos traducibles de cada entrada.

Cada texto se entrega como (clave_estable, texto, asignar), donde asignar(nuevo) reescribe ese
texto en la entrada. Así extraer.py y generar_mod.py comparten exactamente las mismas claves.
Formato de la clave: <archivo relativo>::<strName>::<ubicación>
    campos       -> ruta del campo          (p. ej. aPhaseTitles[1])
    por_paso     -> lista[clave_grupo]#pos  (p. ej. aValues[AllowEnglish]#2)
    clave_valor  -> lista.clave             (p. ej. dictGUIPropMap.strTitle)
    con_prefijo  -> lista|clave             (p. ej. aOverrideValues|strDesc)
    empaquetado  -> campo|clave             (p. ej. strSetPlotObjective|desc, de "name|…|ct|…|desc|…")
Si una clave se repite dentro del archivo (strName duplicado en el juego) se agrega ~2, ~3...
"""
import collections

import jsonlax
import rutas
from aplanar import aplanar, asignar, campo_generico

SEPARADOR = "::"


def _es_texto(valor) -> bool:
    return isinstance(valor, str) and valor.strip() != ""


def _asignador_lista(lista, indice, prefijo=""):
    def asignar_en_lista(nuevo):
        lista[indice] = prefijo + nuevo
    return asignar_en_lista


def textos_por_campos(entrada, campos):
    permitidos = set(campos)
    for ruta, valor in list(aplanar(entrada)):
        if campo_generico(ruta) in permitidos and _es_texto(valor):
            yield ruta, valor, (lambda nuevo, r=ruta: asignar(entrada, r, nuevo))


def textos_por_paso(entrada, regla):
    lista, paso = regla["lista"], regla["paso"]
    valores = entrada.get(lista) or []
    for inicio in range(0, len(valores) - paso + 1, paso):
        for pos in regla["posiciones"]:
            valor = valores[inicio + pos]
            if _es_texto(valor):
                yield f"{lista}[{valores[inicio]}]#{pos}", valor, _asignador_lista(valores, inicio + pos)


def textos_clave_valor(entrada, regla):
    lista = regla["lista"]
    valores = entrada.get(lista) or []
    for i in range(0, len(valores) - 1, 2):
        if valores[i] in regla["claves"] and _es_texto(valores[i + 1]):
            yield f"{lista}.{valores[i]}", valores[i + 1], _asignador_lista(valores, i + 1)


def textos_con_prefijo(entrada, regla):
    lista = regla["lista"]
    valores = entrada.get(lista) or []
    for i, elemento in enumerate(valores):
        if not isinstance(elemento, str) or "|" not in elemento:
            continue
        clave, valor = elemento.split("|", 1)
        if clave in regla["claves"] and _es_texto(valor):
            yield f"{lista}|{clave}", valor, _asignador_lista(valores, i, clave + "|")


def textos_empaquetados(entrada, regla):
    """Campo de texto con pares clave|valor alternados, p. ej. "name|Título|ct|CTx|desc|Detalle"."""
    campo = regla["campo"]
    if not _es_texto(entrada.get(campo)):
        return
    partes = entrada[campo].split("|")
    for i in range(0, len(partes) - 1, 2):
        if partes[i] in regla["claves"] and _es_texto(partes[i + 1]):
            yield f"{campo}|{partes[i]}", partes[i + 1], _asignador_empaquetado(entrada, campo, i + 1)


def _asignador_empaquetado(entrada, campo, indice):
    def asignar_en_campo(nuevo):
        partes = entrada[campo].split("|")
        partes[indice] = nuevo
        entrada[campo] = "|".join(partes)
    return asignar_en_campo


EXTRACTORES = {
    "campos": textos_por_campos,
    "por_paso": textos_por_paso,
    "clave_valor": textos_clave_valor,
    "con_prefijo": textos_con_prefijo,
    "empaquetado": textos_empaquetados,
}


def cargar_reglas():
    return {k: v for k, v in jsonlax.cargar(rutas.CAMPOS).items() if not k.startswith("_")}


def textos_de_entrada(entrada, reglas_carpeta):
    for tipo, extractor in EXTRACTORES.items():
        if tipo in reglas_carpeta:
            yield from extractor(entrada, reglas_carpeta[tipo])


def textos_de_archivo(rel, datos, reglas_carpeta):
    """Recorre un archivo ya cargado: (indice_entrada, clave, texto, asignar)."""
    usadas = collections.Counter()
    for indice, entrada in enumerate(datos if isinstance(datos, list) else []):
        if not isinstance(entrada, dict) or "strName" not in entrada:
            continue
        for ubicacion, texto, asignar_texto in textos_de_entrada(entrada, reglas_carpeta):
            clave = SEPARADOR.join((rel, str(entrada["strName"]), ubicacion))
            usadas[clave] += 1
            if usadas[clave] > 1:
                clave = f"{clave}~{usadas[clave]}"
            yield indice, clave, texto, asignar_texto


def archivos_traducibles(reglas):
    """Archivos del juego cuya carpeta tiene reglas: (rel, ruta, carpeta)."""
    for rel, ruta in rutas.archivos_json(rutas.DATOS_JUEGO):
        carpeta = rutas.carpeta_de(rel)
        if carpeta in reglas:
            yield rel, ruta, carpeta
