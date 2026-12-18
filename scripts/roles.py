"""Ajuste de las marcas de rol para el español.

Cuando el rol es el jugador, el juego cambia `[us]` por "You" (o "you"), escrito en el código y
pensado para conjugar en inglés: en español queda "You tiene exceso de confianza". Con el atributo
`-fullname` el juego pone el nombre del personaje también para el jugador, y la frase en tercera
persona queda bien para todos: "Jona Navarro tiene exceso de confianza".
"""
import re

ROL_SIN_ATRIBUTO = re.compile(r"\[(us|them|3rd)\]")


def nombrar_roles(texto: str) -> str:
    return ROL_SIN_ATRIBUTO.sub(r"[\1-fullname]", texto)
