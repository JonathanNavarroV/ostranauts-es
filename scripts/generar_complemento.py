"""Genera el complemento de interfaz: BepInEx 5 + XUnity.AutoTranslator con nuestras traducciones.

Traduce los textos escritos en el código del juego (menús, tutorial, etiquetas), que el mod de
datos no alcanza. Las traducciones salen de catalogo/es/interfaz.json ({inglés: español}).
    python generar_complemento.py  -> dist/OstranautsES-Interfaz/ y dist/OstranautsES-Interfaz-v<versión>.zip
"""
import hashlib
import re
import shutil
import sys
import urllib.request
import zipfile

import frases_codigo
import frases_registro
import jsonlax
import memoria
import reglas
import rutas
from generar_mod import MARCA_SIN_XUNITY, VERSION_MOD

INTERFAZ = rutas.CATALOGO_ES / "interfaz.json"
SEGUNDA_PERSONA = rutas.CATALOGO_ES / "segunda_persona.json"
DESCARGAS = rutas.TRABAJO / "descargas"
PLANTILLAS = rutas.RAIZ / "complemento"
DESTINO = rutas.DIST / "OstranautsES-Interfaz"
ARCHIVO_TRADUCCIONES = "BepInEx/Translation/es/Text/OstranautsES.txt"

PAQUETES = [
    ("https://github.com/BepInEx/BepInEx/releases/download/v5.4.23.6/BepInEx_win_x64_5.4.23.6.zip",
     "6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755"),
    ("https://github.com/bbepis/XUnity.AutoTranslator/releases/download/v5.6.4/XUnity.AutoTranslator-BepInEx-5.6.4.zip",
     "95e242dc842f09ef1fda87c2d3092fcae5e79141c030f32b7a1fb570065865d7"),
]
# Sin traductores en línea: el complemento solo usa nuestras traducciones.
EXCLUIR = re.compile(r"XUnity\.AutoTranslator/Translators/|^changelog\.txt$|README \(AutoTranslator\)\.md$")

# Etiqueta a la que el juego le pega un valor ("Mass: " + "1200 t"). Solo las que terminan en ":";
# con fragmentos de frase ("Press ") la regla traduciría la primera palabra y dejaría el resto.
FRAGMENTO_PREFIJO = re.compile(r":\s*\$?$")

def _patron_sin_igual(texto):
    """Regex literal de texto sin "=" ni "#", que en el archivo de XUnity separan o comentan."""
    return "".join("." if c in "=#" else re.escape(c) for c in texto)


# Frases armadas por partes alrededor de íconos ("Press " + <sprite> + " on your portrait…"):
# se separan en el ícono y cada parte se busca por su cuenta.
_SIN_MARCA = f"(?!{_patron_sin_igual(MARCA_SIN_XUNITY)})"


# Los saltos que separan las partes van en un grupo "_i" (XUnity no lo traduce): si una parte empezara
# con un salto (línea en blanco), XUnity no la traduce y la deja en inglés.
_SALTOS = r"(?:\r?\n)+"


def _divisor_bloques(lineas):
    return (rf'sr:"^{_SIN_MARCA}(?<bloque{lineas}>[^\r\n]*(?:\r?\n[^\r\n]*){{{lineas - 1}}})'
            rf'(?<saltos{lineas}_i>{_SALTOS})(?<resto{lineas}>[\s\S]+)$"=${{bloque{lineas}}}${{saltos{lineas}_i}}${{resto{lineas}}}')


# XUnity prueba las reglas r: y sr: de la ÚLTIMA a la primera del archivo (lo confirmamos en su
# código). Aquí se listan de mayor a menor prioridad y al escribir el archivo se invierten.

# Paneles de varias líneas ("Make: X\nModel: Y"): se traduce cada línea por separado. El juego usa \r\n,
# así que el \r no puede quedar pegado a la línea. XUnity consulta IgnoreTextStartingWith recién después
# de aplicar estos divisores: los textos marcados se excluyen aquí mismo. Grupos con nombre: con $1/$2,
# un monto como "$102" en el texto se tomaba como marcador. Cada división gasta un nivel de
# MaxTextParserRecursion, así que una lista larga (tareas de la PDA) se corta antes en bloques de 32 y 8.
DIVISORES = [
    *(_divisor_bloques(n) for n in (32, 8)),
    rf'sr:"^{_SIN_MARCA}(?<linea>[^\r\n]+)(?<saltos_i>{_SALTOS})(?<resto>[\s\S]+)$"=${{linea}}${{saltos_i}}${{resto}}',
    # Tarea en curso con su velocidad ("install (x1.0)"): se traduce la tarea y se deja el número.
    r'sr:"^(?<tarea>[A-Za-z ]+)(?<ritmo_i> \(x[0-9.,]+\))$"=${tarea}${ritmo_i}',
    # Aviso del registro: el prefijo viene del mod de datos y el objetivo del código.
    r'sr:"^(?<prefijo_i>Objetivo completado: )(?<objetivo>[\s\S]+)$"=${prefijo_i}${objetivo}',
    r'sr:"^(?<antes>[\s\S]*?)(?<icono_i><sprite[^>]*>)(?<despues>[\s\S]*)$"=${antes}${icono_i}${despues}',
]


def _descargar(url, sha256):
    ruta = DESCARGAS / url.rsplit("/", 1)[1]
    if not ruta.exists():
        DESCARGAS.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, ruta)
    if hashlib.sha256(ruta.read_bytes()).hexdigest() != sha256:
        raise SystemExit(f"Hash incorrecto en {ruta}; bórralo y vuelve a ejecutar")
    return ruta


def _extraer(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        for nombre in z.namelist():
            if nombre.endswith("/") or EXCLUIR.search(nombre):
                continue
            destino = DESTINO / nombre
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(z.read(nombre))


def _escapar(texto):
    return texto.replace("\\", "\\\\").replace("\n", "\\n").replace("=", "\\=")


def lineas_traduccion(interfaz):
    exactas, patrones, vistas = [], [], set()
    for en, es in sorted(interfaz.items()):
        if es == en or not en.strip():
            continue
        if en.strip() not in vistas:  # XUnity compara sin espacios en los bordes: una sola entrada por clave
            vistas.add(en.strip())
            exactas.append(f"{_escapar(en.strip())}={_escapar(es.strip())}")
        # Un patrón tiene que caber en una línea del archivo: las etiquetas de varias líneas ya las
        # cubre el divisor de líneas, renglón por renglón.
        if (FRAGMENTO_PREFIJO.search(en) and not en[:1].isspace() and len(en.strip()) > 2
                and "\n" not in en and "\r" not in en):
            # Etiqueta seguida de un valor: "Mass: 1200 t" -> "Masa: 1200 t".
            patron = "^" + re.escape(en) + "(.+)$"
            reemplazo = es.replace("$", "$$") + "$1"
            # Las regex van tal cual (XUnity no desescapa sus barras), salvo el "=" separador.
            clave, valor = patron.replace("=", r"\="), reemplazo.replace("=", r"\=")
            patrones.append(f'r:"{clave}"={valor}')
    # Entre prefijos, el más largo primero ("Mass of stack:" antes que "Mass:").
    patrones.sort(key=len, reverse=True)
    reglas = frases_codigo.reglas() + frases_registro.reglas() + patrones
    return exactas, reglas[::-1] + DIVISORES[::-1]


def lineas_segunda_persona(segunda):
    """En la hoja del personaje el juego cambia [us] por "You" aunque lleve -fullname:
    "You ha pasado la mayor parte de su vida…" -> "Has pasado la mayor parte de tu vida…"."""
    return [f"{_escapar('You ' + tercera[len('[us] '):].strip())}={_escapar(tu.strip())}"
            for tercera, tu in sorted(segunda.items())]


# Campos que la partida copia al guardarse: el mod solo traduce los que aparecen después de
# instalarlo, así que el complemento traduce en pantalla los que ya estaban guardados en inglés.
CAMPOS_GUARDADOS = ("::strSetPlotObjective|",)


def textos_guardados():
    mem = memoria.cargar()
    reglas_carpeta = reglas.cargar_reglas()
    textos = {}
    for rel, ruta, carpeta in reglas.archivos_traducibles(reglas_carpeta):
        for _, clave, texto, _ in reglas.textos_de_archivo(rel, jsonlax.cargar(ruta), reglas_carpeta[carpeta]):
            if any(c in clave for c in CAMPOS_GUARDADOS) and mem.get(texto, texto) != texto:
                textos[texto] = mem[texto]
    return textos


def generar():
    interfaz = {**textos_guardados(), **jsonlax.cargar(INTERFAZ)}
    segunda = jsonlax.cargar(SEGUNDA_PERSONA) if SEGUNDA_PERSONA.exists() else {}
    shutil.rmtree(DESTINO, ignore_errors=True)
    for url, sha in PAQUETES:
        _extraer(_descargar(url, sha))
    shutil.copytree(PLANTILLAS, DESTINO, dirs_exist_ok=True)
    exactas, patrones = lineas_traduccion(interfaz)
    exactas += lineas_segunda_persona(segunda)
    archivo = DESTINO / ARCHIVO_TRADUCCIONES
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text("\n".join(exactas + patrones) + "\n", encoding="utf-8")
    # El zip trae la carpeta adentro: al descomprimirlo, todo queda junto y no regado por Descargas.
    zip_final = shutil.make_archive(str(DESTINO) + f"-v{VERSION_MOD}", "zip", DESTINO.parent, DESTINO.name)
    print(f"{len(exactas)} traducciones exactas, {len(patrones)} patrones")
    print(f"Complemento en {DESTINO} y {zip_final}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    generar()
