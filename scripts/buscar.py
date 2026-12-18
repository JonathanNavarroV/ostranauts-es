"""Busca un texto en inglés (o parte de él) para saber por qué no sale traducido.

Uso: python buscar.py "Getting Up"
Diagnóstico posible:
  1. Está en el catálogo y en la memoria          -> ya traducido (¿falta regenerar o reinstalar el mod?).
  2. Está en el catálogo pero no en la memoria    -> pendiente: entra en el próximo lote.
  3. Está en los datos, pero en un campo que no está en la lista blanca -> agregar el campo
     a catalogo/campos_traducibles.json.
  4. No está en ningún dato del juego             -> lo arma el código del juego o es una imagen;
     no se puede traducir con datos.
"""
import sys

import jsonlax
import memoria
import rutas
from aplanar import aplanar, campo_generico

MAX_RESULTADOS = 15


def buscar_en_catalogo(consulta, mem):
    for carpeta, catalogo in memoria.catalogo_en().items():
        for clave, texto in catalogo.items():
            if consulta in texto.lower():
                yield clave, texto, mem.get(texto)


def buscar_en_datos(consulta):
    for rel, ruta in rutas.archivos_json(rutas.DATOS_JUEGO):
        try:
            datos = jsonlax.cargar(ruta)
        except Exception:
            continue
        for entrada in datos if isinstance(datos, list) else []:
            if not isinstance(entrada, dict):
                continue
            for campo, valor in aplanar(entrada):
                if consulta in valor.lower():
                    yield rel, entrada.get("strName"), campo_generico(campo), valor


def recortar(texto, largo=90):
    texto = texto.replace("\n", "⏎")
    return texto if len(texto) <= largo else texto[:largo] + "…"


def main(consulta):
    consulta = consulta.lower()
    mem = memoria.cargar()
    en_catalogo = list(buscar_en_catalogo(consulta, mem))
    for clave, texto, traduccion in en_catalogo[:MAX_RESULTADOS]:
        estado = "TRADUCIDO" if traduccion is not None else "PENDIENTE"
        print(f"[{estado}] {clave}\n    en: {recortar(texto)}")
        if traduccion is not None:
            print(f"    es: {recortar(traduccion)}")
    if en_catalogo:
        print(f"\n{len(en_catalogo)} coincidencias en el catálogo.")
        return
    print("No está en el catálogo. Buscando en todos los datos del juego…")
    en_datos = list(buscar_en_datos(consulta))
    for rel, nombre, campo, valor in en_datos[:MAX_RESULTADOS]:
        print(f"[CAMPO NO INCLUIDO] {rel} :: {nombre} :: {campo}\n    {recortar(valor)}")
    if en_datos:
        campos = sorted({(rutas.carpeta_de(r), c) for r, _, c, _ in en_datos})
        print("\nCampos a evaluar para campos_traducibles.json:", campos)
    else:
        print("No aparece en los datos: probablemente lo arma el código del juego o es una imagen.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        raise SystemExit('Uso: python buscar.py "texto en inglés"')
    main(" ".join(sys.argv[1:]))
