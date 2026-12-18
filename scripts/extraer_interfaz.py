"""Extrae los textos escritos en el código del juego (heap #US de Assembly-CSharp.dll).

No descompila: lee la tabla de cadenas literales de los metadatos .NET.
    python extraer_interfaz.py  -> trabajo/interfaz/_interfaz_bruto.json (lista de cadenas únicas)
"""
import struct
import sys

import jsonlax
import rutas

DLL = rutas.DATOS_JUEGO.parent.parent / "Managed" / "Assembly-CSharp.dll"
SALIDA = rutas.TRABAJO / "interfaz" / "_interfaz_bruto.json"


def _rva_a_offset(datos, rva):
    pe = struct.unpack_from("<I", datos, 0x3C)[0]
    secciones = struct.unpack_from("<H", datos, pe + 6)[0]
    opcional = struct.unpack_from("<H", datos, pe + 20)[0]
    tabla = pe + 24 + opcional
    for i in range(secciones):
        base = tabla + 40 * i
        tam_virtual, rva_virtual, _, crudo = struct.unpack_from("<IIII", datos, base + 8)
        if rva_virtual <= rva < rva_virtual + tam_virtual:
            return rva - rva_virtual + crudo
    raise ValueError(f"RVA fuera de secciones: {rva:#x}")


def _heap_us(datos):
    pe = struct.unpack_from("<I", datos, 0x3C)[0]
    magia = struct.unpack_from("<H", datos, pe + 24)[0]
    directorios = pe + 24 + (96 if magia == 0x10B else 112)
    cli_rva = struct.unpack_from("<I", datos, directorios + 14 * 8)[0]
    cli = _rva_a_offset(datos, cli_rva)
    meta = _rva_a_offset(datos, struct.unpack_from("<I", datos, cli + 8)[0])
    largo_version = struct.unpack_from("<I", datos, meta + 12)[0]
    pos = meta + 16 + largo_version + 2
    flujos = struct.unpack_from("<H", datos, pos)[0]
    pos += 2
    for _ in range(flujos):
        desplazamiento, tam = struct.unpack_from("<II", datos, pos)
        fin_nombre = datos.index(b"\0", pos + 8)
        nombre = datos[pos + 8:fin_nombre].decode()
        pos = (fin_nombre + 4) & ~3
        if nombre == "#US":
            return datos[meta + desplazamiento:meta + desplazamiento + tam]
    raise ValueError("Sin heap #US")


def _largo_comprimido(heap, pos):
    b = heap[pos]
    if b & 0x80 == 0:
        return b, 1
    if b & 0xC0 == 0x80:
        return ((b & 0x3F) << 8) | heap[pos + 1], 2
    return ((b & 0x1F) << 24) | (heap[pos + 1] << 16) | (heap[pos + 2] << 8) | heap[pos + 3], 4


def cadenas(heap):
    pos = 1
    while pos < len(heap):
        largo, prefijo = _largo_comprimido(heap, pos)
        pos += prefijo
        if largo:
            yield heap[pos:pos + largo - 1].decode("utf-16-le", errors="replace")
        pos += largo


def main():
    heap = _heap_us(DLL.read_bytes())
    unicas = list(dict.fromkeys(cadenas(heap)))
    jsonlax.guardar(SALIDA, unicas)
    print(f"{len(unicas)} cadenas en {SALIDA}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
