"""Arma la versión pública del repositorio en la rama `publico`, sin tocar `main` ni el directorio de trabajo.

El repo público no comparte historial con `main`: cada publicación es un commit nuevo sobre `publico`
con una foto del último commit de `main`, sin las carpetas privadas y firmado con el correo noreply
de GitHub (los commits de `main` llevan el correo personal).
    python publicar.py "Mensaje del commit"   -> crea el commit en `publico`
    git push origin publico:main               -> lo sube
"""
import os
import subprocess
import sys
import tempfile

import rutas

RAMA = "publico"
ORIGEN = "main"
PRIVADO = ["planificador"]
AUTOR = {
    "GIT_AUTHOR_NAME": "Jona",
    "GIT_AUTHOR_EMAIL": "143835078+JonathanNavarroV@users.noreply.github.com",
}


def _git(*args, env=None):
    return subprocess.run(["git", *args], cwd=rutas.RAIZ, env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


def _arbol_publico():
    """Árbol de `main` sin las carpetas privadas, armado en un índice temporal."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        _git("read-tree", ORIGEN, env=env)
        _git("rm", "-r", "--cached", "--quiet", "--ignore-unmatch", *PRIVADO, env=env)
        return _git("write-tree", env=env)


def publicar(mensaje):
    arbol = _arbol_publico()
    try:
        anterior = _git("rev-parse", "--verify", "--quiet", f"refs/heads/{RAMA}")
    except subprocess.CalledProcessError:
        anterior = None
    if anterior and _git("rev-parse", f"{anterior}^{{tree}}") == arbol:
        print("No hay cambios desde la última publicación.")
        return
    padres = ["-p", anterior] if anterior else []
    env = {**os.environ, **AUTOR,
           "GIT_COMMITTER_NAME": AUTOR["GIT_AUTHOR_NAME"], "GIT_COMMITTER_EMAIL": AUTOR["GIT_AUTHOR_EMAIL"]}
    commit = _git("commit-tree", arbol, *padres, "-m", mensaje, env=env)
    _git("update-ref", f"refs/heads/{RAMA}", commit)
    print(f"{RAMA} -> {commit[:7]}. Súbelo con: git push origin {RAMA}:main")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    publicar(sys.argv[1])
