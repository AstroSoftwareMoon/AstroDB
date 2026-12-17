"""Analizador léxico: convierte el texto AstroSQL en una lista de *tokens*.

Un token es la pieza mínima con significado: una palabra (SELECCIONAR, clientes),
un número (42), un texto entre comillas ('hola') o un símbolo (, ( ) = ...).
"""

import unicodedata
from decimal import Decimal

from . import errores


class Token:
    __slots__ = ("tipo", "valor", "clave", "pos", "fin", "linea")

    # Tipos posibles
    PALABRA = "PALABRA"      # palabra clave o identificador sin comillas
    IDENT = "IDENT"          # identificador entre `acentos graves`
    CADENA = "CADENA"        # 'texto' o "texto"
    NUMERO = "NUMERO"
    SIMBOLO = "SIMBOLO"
    FIN = "FIN"

    def __init__(self, tipo, valor, pos, fin, linea):
        self.tipo = tipo
        self.valor = valor
        self.clave = normalizar(valor) if tipo == Token.PALABRA else None
        self.pos = pos
        self.fin = fin
        self.linea = linea

    def __repr__(self):
        return f"Token({self.tipo}, {self.valor!r})"


def normalizar(palabra):
    """Mayúsculas y sin tildes (la Ñ se conserva): 'Selección' -> 'SELECCION'."""
    p = palabra.upper().replace("Ñ", "\0")
    p = "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn")
    return p.replace("\0", "Ñ")


_SIMBOLOS_DOBLES = ("<=", ">=", "<>", "!=", "||", "&&")
_SIMBOLOS = set(",()*;.+-/%=<>?")
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", "'": "'", '"': '"',
            "%": "\\%", "_": "\\_", "b": "\b", "Z": "\x1a"}


def _es_letra(c):
    return c.isalpha() or c == "_" or c == "$"


def tokenizar(texto):
    toks = []
    i = 0
    n = len(texto)
    linea = 1

    def error(pos):
        cerca = texto[pos:pos + 60]
        raise errores.sintaxis(cerca, texto.count("\n", 0, pos) + 1)

    while i < n:
        c = texto[i]
        if c == "\n":
            linea += 1
            i += 1
            continue
        if c.isspace():
            i += 1
            continue
        # Comentarios: -- hasta fin de línea, # hasta fin de línea, /* ... */
        if texto.startswith("--", i) and (i + 2 >= n or texto[i + 2].isspace()):
            while i < n and texto[i] != "\n":
                i += 1
            continue
        if c == "#":
            while i < n and texto[i] != "\n":
                i += 1
            continue
        if texto.startswith("/*", i):
            j = texto.find("*/", i + 2)
            if j < 0:
                error(i)
            linea += texto.count("\n", i, j)
            i = j + 2
            continue
        inicio = i
        # Textos entre comillas
        if c in ("'", '"'):
            q = c
            i += 1
            partes = []
            while True:
                if i >= n:
                    error(inicio)
                ch = texto[i]
                if ch == "\\" and i + 1 < n:
                    partes.append(_ESCAPES.get(texto[i + 1], texto[i + 1]))
                    i += 2
                    continue
                if ch == q:
                    if i + 1 < n and texto[i + 1] == q:
                        partes.append(q)
                        i += 2
                        continue
                    i += 1
                    break
                partes.append(ch)
                i += 1
            valor = "".join(partes)
            toks.append(Token(Token.CADENA, valor, inicio, i, linea))
            linea += texto.count("\n", inicio, i)
            continue
        # Identificadores entre acentos graves
        if c == "`":
            j = i + 1
            partes = []
            while True:
                if j >= n:
                    error(inicio)
                if texto[j] == "`":
                    if j + 1 < n and texto[j + 1] == "`":
                        partes.append("`")
                        j += 2
                        continue
                    break
                partes.append(texto[j])
                j += 1
            toks.append(Token(Token.IDENT, "".join(partes), inicio, j + 1, linea))
            i = j + 1
            continue
        # Números
        if c.isdigit() or (c == "." and i + 1 < n and texto[i + 1].isdigit()):
            j = i
            while j < n and texto[j].isdigit():
                j += 1
            es_decimal = False
            if j < n and texto[j] == "." and not (j + 1 < n and _es_letra(texto[j + 1])):
                es_decimal = True
                j += 1
                while j < n and texto[j].isdigit():
                    j += 1
            exponente = False
            if j < n and texto[j] in "eE":
                k = j + 1
                if k < n and texto[k] in "+-":
                    k += 1
                if k < n and texto[k].isdigit():
                    exponente = True
                    j = k
                    while j < n and texto[j].isdigit():
                        j += 1
            if j < n and _es_letra(texto[j]):
                # algo como 1abc es un identificador en MariaDB
                while j < n and (texto[j].isalnum() or texto[j] in "_$"):
                    j += 1
                toks.append(Token(Token.PALABRA, texto[i:j], i, j, linea))
                i = j
                continue
            txt = texto[i:j]
            if exponente:
                valor = float(txt)
            elif es_decimal:
                valor = Decimal(txt)
            else:
                valor = int(txt)
            toks.append(Token(Token.NUMERO, valor, i, j, linea))
            i = j
            continue
        # Palabras
        if _es_letra(c):
            j = i
            while j < n and (texto[j].isalnum() or texto[j] in "_$"):
                j += 1
            toks.append(Token(Token.PALABRA, texto[i:j], i, j, linea))
            i = j
            continue
        # Símbolos
        dos = texto[i:i + 2]
        if dos in _SIMBOLOS_DOBLES:
            toks.append(Token(Token.SIMBOLO, dos, i, i + 2, linea))
            i += 2
            continue
        if c in _SIMBOLOS:
            toks.append(Token(Token.SIMBOLO, c, i, i + 1, linea))
            i += 1
            continue
        error(i)
    toks.append(Token(Token.FIN, "", n, n, linea))
    return toks


def dividir_sentencias(texto):
    """Divide un guion en sentencias separadas por ';' (respetando comillas y comentarios)."""
    sentencias = []
    actual = []
    i = 0
    n = len(texto)
    while i < n:
        c = texto[i]
        if c in ("'", '"', "`"):
            q = c
            actual.append(c)
            i += 1
            while i < n:
                ch = texto[i]
                actual.append(ch)
                if ch == "\\" and q != "`" and i + 1 < n:
                    actual.append(texto[i + 1])
                    i += 2
                    continue
                i += 1
                if ch == q:
                    if i < n and texto[i] == q:
                        actual.append(q)
                        i += 1
                        continue
                    break
            continue
        if texto.startswith("--", i) and (i + 2 >= n or texto[i + 2].isspace()) or c == "#":
            while i < n and texto[i] != "\n":
                actual.append(texto[i])
                i += 1
            continue
        if texto.startswith("/*", i):
            j = texto.find("*/", i + 2)
            j = n if j < 0 else j + 2
            actual.append(texto[i:j])
            i = j
            continue
        if c == ";":
            sentencias.append("".join(actual))
            actual = []
            i += 1
            continue
        actual.append(c)
        i += 1
    sentencias.append("".join(actual))
    return [s.strip() for s in sentencias if _tiene_codigo(s)]


def _tiene_codigo(s):
    try:
        return len(tokenizar(s)) > 1
    except errores.ErrorAstro:
        return bool(s.strip())
