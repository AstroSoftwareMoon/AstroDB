"""Valores de AstroDB y sus reglas (comparación, conversión y formato).

Tipos de Python que usa el motor:

* ``None``      -> NULO (NULL)
* ``int``       -> enteros y booleanos (VERDADERO es 1 y FALSO es 0, como en MariaDB)
* ``Decimal``   -> números exactos (DECIMAL y literales con punto, p. ej. 3.14)
* ``float``     -> números aproximados (FLOTANTE / DOBLE)
* ``str``       -> textos, fechas ('2024-05-01'), fechas con hora y horas

Las comparaciones de texto no distinguen mayúsculas ni tildes, igual que la
intercalación (collation) por defecto de MariaDB: 'Ana' = 'ANA' y 'canción' = 'cancion'.
La Ñ sí es una letra distinta de la N, como en ``utf8mb4_spanish_ci``.
"""

import math
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from functools import lru_cache

NUMERICOS = (int, float, Decimal)

_RE_NUMERO = re.compile(r"\s*[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?")


@lru_cache(maxsize=4096)
def normalizar_texto(s):
    """Minúsculas y sin tildes (conserva la ñ)."""
    s = s.lower().replace("ñ", "\0")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return s.replace("\0", "ñ")


def clave_texto(s):
    """Normaliza un texto para comparar: minúsculas, sin tildes y sin espacios finales."""
    return normalizar_texto(s).rstrip(" ")


def es_numero(v):
    return isinstance(v, NUMERICOS) and not isinstance(v, bool)


def a_numero(v):
    """Convierte un valor a número como hace MariaDB ('12abc' -> 12, 'abc' -> 0)."""
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, NUMERICOS):
        return v
    m = _RE_NUMERO.match(str(v))
    if not m:
        return 0
    txt = m.group(0).strip()
    if m.group(2) is None and m.group(3) is None and "." not in txt:
        return int(txt)
    if m.group(3) is not None:
        return float(txt)
    return float(txt)


def a_texto(v):
    """Texto de un valor tal como lo mostraría MariaDB."""
    if v is None:
        return None
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, Decimal):
        return format(v, "f")
    if isinstance(v, float):
        if math.isinf(v) or math.isnan(v):
            return str(v)
        if v.is_integer() and abs(v) < 1e15:
            return str(int(v))
        r = repr(v)
        if "e" in r:
            mant, exp = r.split("e")
            return f"{mant}e{int(exp)}"
        return r
    return str(v)


def formatear(v):
    """Representación para mostrar en el cliente (NULO se muestra como NULL, igual que MariaDB)."""
    if v is None:
        return "NULL"
    return a_texto(v)


def a_decimal(v):
    if isinstance(v, Decimal):
        return v
    if isinstance(v, int):
        return Decimal(v)
    if isinstance(v, float):
        return Decimal(repr(v))
    try:
        return Decimal(str(a_numero(v)))
    except InvalidOperation:
        return Decimal(0)


def escala(v):
    if isinstance(v, Decimal):
        e = v.as_tuple().exponent
        return -e if isinstance(e, int) and e < 0 else 0
    return 0


def cuantizar(d, decimales):
    return d.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)


def verdadero(v):
    """Valor de verdad con lógica de tres valores: devuelve True, False o None (desconocido)."""
    if v is None:
        return None
    if isinstance(v, str):
        v = a_numero(v)
    return v != 0


def booleano(b):
    """Convierte True/False/None al valor SQL 1/0/NULO."""
    if b is None:
        return None
    return 1 if b else 0


def _igualar(a, b):
    """Prepara dos valores no nulos para compararlos."""
    if isinstance(a, str) and isinstance(b, str):
        return clave_texto(a), clave_texto(b)
    if isinstance(a, str):
        a = a_numero(a)
    if isinstance(b, str):
        b = a_numero(b)
    if isinstance(a, float) or isinstance(b, float):
        return float(a), float(b)
    return a, b


def comparar(a, b):
    """-1, 0 o 1; ``None`` si alguno es NULO."""
    if a is None or b is None:
        return None
    a, b = _igualar(a, b)
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


def clave_agrupacion(v):
    """Clave para AGRUPAR POR, DISTINTO e índices únicos ('Ana' y 'ana' son iguales)."""
    if isinstance(v, str):
        return ("t", clave_texto(v))
    if isinstance(v, float) and v.is_integer():
        return ("n", int(v))
    if isinstance(v, NUMERICOS):
        return ("n", v)
    return ("x", v)


def clave_orden(v):
    """Clave de ordenación: NULO primero, luego números y después textos."""
    if v is None:
        return (0, 0)
    if isinstance(v, NUMERICOS):
        return (1, float(v) if isinstance(v, Decimal) and abs(v) > 10 ** 15 else v)
    return (2, clave_texto(v))


def parece(texto, patron, escape="\\"):
    """Implementa PARECE (LIKE): % = cualquier secuencia, _ = un carácter."""
    if texto is None or patron is None:
        return None
    return 1 if _regex_parece(normalizar_texto(a_texto(patron)), escape).fullmatch(
        normalizar_texto(a_texto(texto))) else 0


@lru_cache(maxsize=512)
def _regex_parece(patron, escape):
    partes = []
    i = 0
    while i < len(patron):
        c = patron[i]
        if c == escape and i + 1 < len(patron):
            partes.append(re.escape(patron[i + 1]))
            i += 2
            continue
        if c == "%":
            partes.append(".*")
        elif c == "_":
            partes.append(".")
        else:
            partes.append(re.escape(c))
        i += 1
    return re.compile("".join(partes), re.DOTALL)


def a_json(v):
    """Valor -> algo que JSON sabe guardar."""
    if isinstance(v, Decimal):
        return {"$dec": format(v, "f")}
    if isinstance(v, float) and (math.isinf(v) or math.isnan(v)):
        return None
    return v


def desde_json(v):
    if isinstance(v, dict) and "$dec" in v:
        return Decimal(v["$dec"])
    return v
