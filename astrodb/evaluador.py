"""Evaluador de expresiones: calcula el valor de una expresión para una fila."""

import datetime
import math
import random
from decimal import Decimal

from . import errores
from . import sintaxis as S
from .valores import (a_numero, a_texto, a_decimal, escala, cuantizar, verdadero, booleano,
                      comparar, clave_agrupacion, parece, es_numero)
from .vocabulario import AGREGADAS, pista_para

VERSION = "1.0.0-AstroDB"


# ---------------------------------------------------------------------------
# Esquema y contexto
# ---------------------------------------------------------------------------

class Esquema:
    """Las columnas disponibles en una fila: lista de (tabla_o_alias, nombre)."""

    def __init__(self, columnas):
        self.columnas = list(columnas)
        self._por_nombre = {}
        self._por_tabla = {}
        for i, (t, n) in enumerate(self.columnas):
            self._por_nombre.setdefault(n.lower(), []).append(i)
            if t is not None:
                self._por_tabla.setdefault((t.lower(), n.lower()), []).append(i)

    def buscar(self, nombre, tabla=None, clausula="lista de campos"):
        if tabla is not None:
            idx = self._por_tabla.get((tabla.lower(), nombre.lower()))
        else:
            idx = self._por_nombre.get(nombre.lower())
        if not idx:
            return None
        if len(idx) > 1:
            raise errores.columna_ambigua(nombre if tabla is None else f"{tabla}.{nombre}", clausula)
        return idx[0]

    def tablas(self):
        vistas = []
        for t, _ in self.columnas:
            if t is not None and t.lower() not in [v.lower() for v in vistas]:
                vistas.append(t)
        return vistas

    def __add__(self, otro):
        return Esquema(self.columnas + otro.columnas)

    def __len__(self):
        return len(self.columnas)


class Contexto:
    __slots__ = ("esquema", "fila", "grupo", "exterior", "sesion", "clausula", "salida")

    def __init__(self, esquema, fila, sesion, exterior=None, grupo=None,
                 clausula="lista de campos", salida=None):
        self.esquema = esquema
        self.fila = fila
        self.sesion = sesion
        self.exterior = exterior
        self.grupo = grupo
        self.clausula = clausula
        self.salida = salida

    def con_fila(self, fila):
        return Contexto(self.esquema, fila, self.sesion, self.exterior, None, self.clausula, None)


ESQUEMA_VACIO = Esquema([])


def contexto_vacio(sesion, clausula="lista de campos"):
    return Contexto(ESQUEMA_VACIO, [], sesion, clausula=clausula)


# ---------------------------------------------------------------------------
# Evaluación
# ---------------------------------------------------------------------------

def evaluar(e, ctx):
    t = type(e)
    if t is S.Literal:
        return e.valor
    if t is S.Columna:
        return _resolver(e, ctx)
    if t is S.Binaria:
        return _binaria(e, ctx)
    if t is S.Unaria:
        v = evaluar(e.expr, ctx)
        if e.op == "NO":
            b = verdadero(v)
            return None if b is None else booleano(not b)
        if v is None:
            return None
        v = a_numero(v)
        return -v if e.op == "-" else v
    if t is S.EsNulo:
        v = evaluar(e.expr, ctx)
        return booleano((v is None) != e.negado)
    if t is S.En:
        return _en(e, ctx)
    if t is S.Entre:
        v = evaluar(e.expr, ctx)
        a = comparar(v, evaluar(e.bajo, ctx))
        b = comparar(v, evaluar(e.alto, ctx))
        if a is None or b is None:
            if (a is not None and a < 0) or (b is not None and b > 0):
                return booleano(e.negado)
            return None
        r = a >= 0 and b <= 0
        return booleano(r != e.negado)
    if t is S.Parece:
        r = parece(evaluar(e.expr, ctx), evaluar(e.patron, ctx))
        if r is None:
            return None
        return booleano(bool(r) != e.negado)
    if t is S.Existe:
        _, filas = ctx.sesion.ejecutar_consulta(e.consulta, exterior=ctx)
        return booleano(bool(filas) != e.negado)
    if t is S.Funcion:
        return _funcion(e, ctx)
    if t is S.Caso:
        if e.operando is not None:
            op = evaluar(e.operando, ctx)
            for c, r in e.cuandos:
                if comparar(op, evaluar(c, ctx)) == 0:
                    return evaluar(r, ctx)
        else:
            for c, r in e.cuandos:
                if verdadero(evaluar(c, ctx)):
                    return evaluar(r, ctx)
        return evaluar(e.sino, ctx) if e.sino is not None else None
    if t is S.Convertir:
        return convertir(evaluar(e.expr, ctx), e.tipo)
    if t is S.Subconsulta:
        nombres, filas = ctx.sesion.ejecutar_consulta(e.consulta, exterior=ctx)
        if len(nombres) != 1:
            raise errores.operando_columnas(1)
        if len(filas) > 1:
            raise errores.subconsulta_varias_filas()
        return filas[0][0] if filas else None
    if t is S.Estrella:
        raise errores.sintaxis("*", 1)
    raise errores.general(f"Expresión no soportada: {t.__name__}")


def _resolver(col, ctx):
    c = ctx
    while c is not None:
        idx = c.esquema.buscar(col.nombre, col.tabla, ctx.clausula)
        if idx is not None:
            return None if c.fila is None else c.fila[idx]
        if c.salida is not None and col.tabla is None:
            k = col.nombre.lower()
            if k in c.salida:
                return c.salida[k]
        c = c.exterior
    nombre = col.nombre if col.tabla is None else f"{col.tabla}.{col.nombre}"
    raise errores.columna_desconocida(nombre, ctx.clausula)


def aritmetica(op, a, b):
    if a is None or b is None:
        return None
    a = a_numero(a)
    b = a_numero(b)
    if op in ("+", "-", "*"):
        if isinstance(a, float) or isinstance(b, float):
            a, b = float(a), float(b)
        elif isinstance(a, Decimal) or isinstance(b, Decimal):
            a, b = a_decimal(a), a_decimal(b)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        return a * b
    if b == 0:
        return None  # MariaDB devuelve NULL al dividir por cero
    if op == "/":
        if isinstance(a, float) or isinstance(b, float):
            return float(a) / float(b)
        return cuantizar(a_decimal(a) / a_decimal(b), escala(a) + 4)
    if op == "DIV":
        if isinstance(a, float) or isinstance(b, float):
            return int(float(a) / float(b))
        return int(a_decimal(a) / a_decimal(b))
    if op == "%":
        if isinstance(a, float) or isinstance(b, float):
            return math.fmod(float(a), float(b))
        r = a_decimal(a) % a_decimal(b)
        if isinstance(a, int) and isinstance(b, int):
            return int(r)
        return r
    raise errores.general(f"Operador desconocido {op}")


def _binaria(e, ctx):
    op = e.op
    if op == "Y":
        a = verdadero(evaluar(e.izq, ctx))
        if a is False:
            return 0
        b = verdadero(evaluar(e.der, ctx))
        if b is False:
            return 0
        if a is None or b is None:
            return None
        return 1
    if op == "O":
        a = verdadero(evaluar(e.izq, ctx))
        if a is True:
            return 1
        b = verdadero(evaluar(e.der, ctx))
        if b is True:
            return 1
        if a is None or b is None:
            return None
        return 0
    a = evaluar(e.izq, ctx)
    b = evaluar(e.der, ctx)
    if op in ("+", "-", "*", "/", "DIV", "%"):
        return aritmetica(op, a, b)
    c = comparar(a, b)
    if c is None:
        return None
    if op == "=":
        return booleano(c == 0)
    if op == "<>":
        return booleano(c != 0)
    if op == "<":
        return booleano(c < 0)
    if op == ">":
        return booleano(c > 0)
    if op == "<=":
        return booleano(c <= 0)
    if op == ">=":
        return booleano(c >= 0)
    raise errores.general(f"Operador desconocido {op}")


def _en(e, ctx):
    v = evaluar(e.expr, ctx)
    if e.consulta is not None:
        nombres, filas = ctx.sesion.ejecutar_consulta(e.consulta, exterior=ctx)
        if len(nombres) != 1:
            raise errores.operando_columnas(1)
        candidatos = [f[0] for f in filas]
    else:
        candidatos = [evaluar(x, ctx) for x in e.valores]
    if v is None:
        return None if candidatos else booleano(e.negado)
    hay_nulo = False
    for c in candidatos:
        r = comparar(v, c)
        if r is None:
            hay_nulo = True
        elif r == 0:
            return booleano(not e.negado)
    if hay_nulo:
        return None
    return booleano(e.negado)


def convertir(v, tipo):
    """CONVERTIR(x COMO tipo): conversión flexible (sin errores, como CAST en MariaDB)."""
    if v is None:
        return None
    n = tipo.nombre
    try:
        if n in ("ENTERO", "ENTERO_GRANDE", "BOOLEANO"):
            num = a_numero(v)
            return int(a_decimal(num).quantize(Decimal(1), rounding="ROUND_HALF_UP"))
        if n in ("FLOTANTE", "DOBLE"):
            return float(a_numero(v))
        if n == "DECIMAL":
            return tipo.convertir(a_numero(v) if isinstance(v, str) else v)
        if n in ("CADENA", "TEXTO", "ENUMERADO"):
            s = a_texto(v)
            if n == "CADENA" and tipo.params:
                s = s[: tipo.params[0]]
            return s
        return tipo.convertir(v)
    except errores.ErrorAstro:
        return None


# ---------------------------------------------------------------------------
# Funciones
# ---------------------------------------------------------------------------

def _funcion(e, ctx):
    nombre = e.nombre
    if nombre in AGREGADAS:
        return _agregada(e, ctx)
    if nombre == "$DEFECTO":
        raise errores.general("POR DEFECTO solo se puede usar en INSERTAR y ACTUALIZAR")
    info = FUNCIONES.get(nombre)
    if info is None:
        err = errores.funcion_no_existe(ctx.sesion.bd if ctx.sesion else None, e.texto or nombre)
        pista = pista_para(nombre)
        if pista:
            err = errores.ErrorAstro(err.codigo, err.estado, err.mensaje + f" (Pista: {pista})")
        raise err
    fn, minimo, maximo, propaga_nulo = info
    if not (minimo <= len(e.args) <= maximo):
        raise errores.argumentos_incorrectos(e.texto or nombre)
    args = [evaluar(a, ctx) for a in e.args]
    if propaga_nulo and any(a is None for a in args):
        return None
    return fn(ctx.sesion, *args)


def _agregada(e, ctx):
    if ctx.grupo is None:
        raise errores.uso_funcion_grupo()
    nombre = e.nombre
    filas = ctx.grupo
    if nombre == "CONTAR" and e.args and isinstance(e.args[0], S.Estrella):
        return len(filas)
    if not e.args:
        raise errores.argumentos_incorrectos(e.texto or nombre)
    if nombre != "GRUPO_CONCATENAR" and len(e.args) != 1 and not (nombre == "CONTAR" and e.distinto):
        raise errores.argumentos_incorrectos(e.texto or nombre)
    valores = []
    for f in filas:
        sub = ctx.con_fila(f)
        vs = [evaluar(a, sub) for a in e.args]
        if any(v is None for v in vs):
            continue
        valores.append(vs[0] if len(vs) == 1 else (vs if nombre == "CONTAR" else vs))
    if e.distinto:
        vistos = set()
        unicos = []
        for v in valores:
            k = tuple(clave_agrupacion(x) for x in v) if isinstance(v, list) else clave_agrupacion(v)
            if k not in vistos:
                vistos.add(k)
                unicos.append(v)
        valores = unicos
    if nombre == "CONTAR":
        return len(valores)
    if nombre == "GRUPO_CONCATENAR":
        if not valores:
            return None
        sep = "," if e.separador is None else e.separador
        return sep.join("".join(a_texto(x) for x in v) if isinstance(v, list) else a_texto(v)
                        for v in valores)
    if not valores:
        return None
    if nombre in ("MINIMO", "MAXIMO"):
        mejor = valores[0]
        for v in valores[1:]:
            c = comparar(v, mejor)
            if (nombre == "MINIMO" and c < 0) or (nombre == "MAXIMO" and c > 0):
                mejor = v
        return mejor
    nums = [a_numero(v) for v in valores]
    if nombre == "SUMAR":
        if any(isinstance(n, float) for n in nums):
            return float(sum(float(n) for n in nums))
        if any(isinstance(n, Decimal) for n in nums):
            return sum((a_decimal(n) for n in nums), Decimal(0))
        return sum(nums)
    if nombre == "PROMEDIO":
        if any(isinstance(n, float) for n in nums):
            return sum(float(n) for n in nums) / len(nums)
        esc = max(escala(n) for n in nums)
        total = sum((a_decimal(n) for n in nums), Decimal(0))
        return cuantizar(total / len(nums), esc + 4)
    raise errores.general(f"Agregación desconocida {nombre}")


# --- utilidades de fechas ----------------------------------------------------

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def _a_fecha(v):
    s = a_texto(v).strip()
    try:
        if len(s) > 10:
            return datetime.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S"), True
        return datetime.datetime.strptime(s[:10], "%Y-%m-%d"), False
    except ValueError:
        try:
            return datetime.datetime.strptime(s[:16], "%Y-%m-%d %H:%M"), True
        except ValueError:
            return None, False


def _parte_fecha(fn):
    def f(_s, v):
        d, _ = _a_fecha(v)
        return None if d is None else fn(d)
    return f


def _parte_hora(indice):
    def f(_s, v):
        d, con_hora = _a_fecha(v)
        if d is not None:
            return [d.hour, d.minute, d.second][indice]
        partes = a_texto(v).split(":")
        try:
            return abs(int(partes[indice]))
        except (ValueError, IndexError):
            return None
    return f


def _formato_fecha(_s, v, fmt):
    d, _ = _a_fecha(v)
    if d is None:
        return None
    reemplazos = {
        "Y": f"{d.year:04d}", "y": f"{d.year % 100:02d}", "m": f"{d.month:02d}", "c": str(d.month),
        "d": f"{d.day:02d}", "e": str(d.day), "H": f"{d.hour:02d}", "k": str(d.hour),
        "h": f"{(d.hour % 12) or 12:02d}", "I": f"{(d.hour % 12) or 12:02d}", "l": str((d.hour % 12) or 12),
        "i": f"{d.minute:02d}", "s": f"{d.second:02d}", "S": f"{d.second:02d}",
        "p": "AM" if d.hour < 12 else "PM", "M": MESES[d.month - 1], "b": MESES[d.month - 1][:3],
        "W": DIAS[d.weekday()], "a": DIAS[d.weekday()][:3], "j": f"{d.timetuple().tm_yday:03d}",
        "T": d.strftime("%H:%M:%S"), "%": "%",
    }
    salida = []
    i = 0
    fmt = a_texto(fmt)
    while i < len(fmt):
        if fmt[i] == "%" and i + 1 < len(fmt):
            salida.append(reemplazos.get(fmt[i + 1], fmt[i + 1]))
            i += 2
        else:
            salida.append(fmt[i])
            i += 1
    return "".join(salida)


def _sumar_dias(_s, v, n):
    d, con_hora = _a_fecha(v)
    if d is None:
        return None
    r = d + datetime.timedelta(days=int(a_numero(n)))
    return r.strftime("%Y-%m-%d %H:%M:%S" if con_hora else "%Y-%m-%d")


def _diferencia_dias(_s, a, b):
    da, _ = _a_fecha(a)
    db, _ = _a_fecha(b)
    if da is None or db is None:
        return None
    return (da.date() - db.date()).days


# --- utilidades numéricas ----------------------------------------------------

def _redondear(_s, x, d=0):
    x = a_numero(x)
    d = int(a_numero(d))
    if isinstance(x, float):
        r = round(x, d)
        return r
    r = a_decimal(x).quantize(Decimal(1).scaleb(-max(d, 0)), rounding="ROUND_HALF_UP")
    if d < 0:
        q = Decimal(10) ** (-d)
        r = (a_decimal(x) / q).quantize(Decimal(1), rounding="ROUND_HALF_UP") * q
        return int(r)
    if isinstance(x, int):
        return int(r)
    return r


def _truncar(_s, x, d):
    x = a_numero(x)
    d = int(a_numero(d))
    if isinstance(x, float):
        f = 10 ** d
        return math.trunc(x * f) / f
    r = a_decimal(x).quantize(Decimal(1).scaleb(-max(d, 0)), rounding="ROUND_DOWN")
    if isinstance(x, int):
        return int(r)
    return r


def _entero_o_float(v):
    if isinstance(v, float):
        return v
    return int(v)


def _subcadena(_s, s, pos, longitud=None):
    s = a_texto(s)
    pos = int(a_numero(pos))
    if pos == 0:
        return ""
    inicio = pos - 1 if pos > 0 else len(s) + pos
    if inicio < 0:
        return ""
    if longitud is None:
        return s[inicio:]
    longitud = int(a_numero(longitud))
    if longitud <= 0:
        return ""
    return s[inicio:inicio + longitud]


def _posicion(_s, sub, s, inicio=1):
    from .valores import normalizar_texto
    sub_n = normalizar_texto(a_texto(sub))
    s_n = normalizar_texto(a_texto(s))
    i = s_n.find(sub_n, max(int(a_numero(inicio)) - 1, 0))
    return i + 1


def _rellenar(izquierda):
    def f(_s, s, n, relleno):
        s = a_texto(s)
        n = int(a_numero(n))
        relleno = a_texto(relleno)
        if len(s) >= n:
            return s[:n]
        if not relleno:
            return None
        falta = n - len(s)
        pad = (relleno * (falta // len(relleno) + 1))[:falta]
        return pad + s if izquierda else s + pad
    return f


def _coalescer(_s, *args):
    for a in args:
        if a is not None:
            return a
    return None


def _concatenar_sep(_s, sep, *args):
    if sep is None:
        return None
    return a_texto(sep).join(a_texto(a) for a in args if a is not None)


def _si(_s, c, a, b):
    return a if verdadero(c) else b


def _nulo_si(_s, a, b):
    return None if comparar(a, b) == 0 else a


def _raiz(_s, x):
    x = float(a_numero(x))
    return None if x < 0 else math.sqrt(x)


def _aleatorio(_s, semilla=None):
    if semilla is not None:
        return random.Random(int(a_numero(semilla))).random()
    return random.random()


def _signo(_s, x):
    x = a_numero(x)
    return (x > 0) - (x < 0)


INF = 10 ** 6

# nombre: (función, mínimo de argumentos, máximo, devuelve NULO si algún argumento es NULO)
FUNCIONES = {
    # textos
    "MAYUSCULAS": (lambda s, x: a_texto(x).upper(), 1, 1, True),
    "MINUSCULAS": (lambda s, x: a_texto(x).lower(), 1, 1, True),
    "LONGITUD": (lambda s, x: len(a_texto(x)), 1, 1, True),
    "CONCATENAR": (lambda s, *xs: "".join(a_texto(x) for x in xs), 1, INF, True),
    "CONCATENAR_SEP": (_concatenar_sep, 2, INF, False),
    "SUBCADENA": (_subcadena, 2, 3, True),
    "IZQUIERDA": (lambda s, x, n: a_texto(x)[:max(int(a_numero(n)), 0)], 2, 2, True),
    "DERECHA": (lambda s, x, n: a_texto(x)[-int(a_numero(n)):] if int(a_numero(n)) > 0 else "", 2, 2, True),
    "RECORTAR": (lambda s, x: a_texto(x).strip(" "), 1, 1, True),
    "RECORTAR_IZQ": (lambda s, x: a_texto(x).lstrip(" "), 1, 1, True),
    "RECORTAR_DER": (lambda s, x: a_texto(x).rstrip(" "), 1, 1, True),
    "REEMPLAZAR": (lambda s, x, a, b: a_texto(x).replace(a_texto(a), a_texto(b)) if a_texto(a) else a_texto(x),
                   3, 3, True),
    "INVERTIR": (lambda s, x: a_texto(x)[::-1], 1, 1, True),
    "REPETIR": (lambda s, x, n: a_texto(x) * max(int(a_numero(n)), 0), 2, 2, True),
    "POSICION": (_posicion, 2, 3, True),
    "RELLENAR_IZQ": (_rellenar(True), 3, 3, True),
    "RELLENAR_DER": (_rellenar(False), 3, 3, True),
    # números
    "ABSOLUTO": (lambda s, x: abs(a_numero(x)), 1, 1, True),
    "REDONDEAR": (_redondear, 1, 2, True),
    "TRUNCAR": (_truncar, 2, 2, True),
    "TECHO": (lambda s, x: _entero_o_float(math.ceil(a_numero(x))), 1, 1, True),
    "PISO": (lambda s, x: _entero_o_float(math.floor(a_numero(x))), 1, 1, True),
    "POTENCIA": (lambda s, x, y: float(a_numero(x)) ** float(a_numero(y)), 2, 2, True),
    "RAIZ": (_raiz, 1, 1, True),
    "MODULO": (lambda s, a, b: aritmetica("%", a, b), 2, 2, True),
    "ALEATORIO": (_aleatorio, 0, 1, False),
    "PI": (lambda s: math.pi, 0, 0, False),
    "SIGNO": (_signo, 1, 1, True),
    # fechas
    "AHORA": (lambda s: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 0, 0, False),
    "FECHA_ACTUAL": (lambda s: datetime.date.today().isoformat(), 0, 0, False),
    "HORA_ACTUAL": (lambda s: datetime.datetime.now().strftime("%H:%M:%S"), 0, 0, False),
    "FECHA": (_parte_fecha(lambda d: d.strftime("%Y-%m-%d")), 1, 1, True),
    "AÑO": (_parte_fecha(lambda d: d.year), 1, 1, True),
    "ANIO": (_parte_fecha(lambda d: d.year), 1, 1, True),
    "MES": (_parte_fecha(lambda d: d.month), 1, 1, True),
    "DIA": (_parte_fecha(lambda d: d.day), 1, 1, True),
    "HORA": (_parte_hora(0), 1, 1, True),
    "MINUTO": (_parte_hora(1), 1, 1, True),
    "SEGUNDO": (_parte_hora(2), 1, 1, True),
    "DIA_SEMANA": (_parte_fecha(lambda d: (d.weekday() + 1) % 7 + 1), 1, 1, True),
    "NOMBRE_DIA": (_parte_fecha(lambda d: DIAS[d.weekday()]), 1, 1, True),
    "NOMBRE_MES": (_parte_fecha(lambda d: MESES[d.month - 1]), 1, 1, True),
    "DIFERENCIA_DIAS": (_diferencia_dias, 2, 2, True),
    "SUMAR_DIAS": (_sumar_dias, 2, 2, True),
    "FORMATO_FECHA": (_formato_fecha, 2, 2, True),
    # control de flujo
    "SI": (_si, 3, 3, False),
    "SI_NULO": (lambda s, a, b: b if a is None else a, 2, 2, False),
    "COALESCER": (_coalescer, 1, INF, False),
    "NULO_SI": (_nulo_si, 2, 2, False),
    # información
    "BASE_DATOS": (lambda s: s.bd if s else None, 0, 0, False),
    "VERSION": (lambda s: VERSION, 0, 0, False),
    "ULTIMO_ID_INSERTADO": (lambda s: s.ultimo_id if s else 0, 0, 0, False),
}


def contiene_agregada(e):
    """¿Usa la expresión alguna función de agregación (fuera de subconsultas)?"""
    if e is None:
        return False
    if isinstance(e, S.Funcion):
        if e.nombre in AGREGADAS:
            return True
        return any(contiene_agregada(a) for a in e.args)
    if isinstance(e, (S.Subconsulta, S.Existe)):
        return False
    if isinstance(e, S.Binaria):
        return contiene_agregada(e.izq) or contiene_agregada(e.der)
    if isinstance(e, (S.Unaria, S.EsNulo, S.Convertir)):
        return contiene_agregada(e.expr)
    if isinstance(e, S.En):
        return contiene_agregada(e.expr) or any(contiene_agregada(v) for v in (e.valores or []))
    if isinstance(e, S.Entre):
        return any(contiene_agregada(x) for x in (e.expr, e.bajo, e.alto))
    if isinstance(e, S.Parece):
        return contiene_agregada(e.expr) or contiene_agregada(e.patron)
    if isinstance(e, S.Caso):
        partes = [e.operando, e.sino] + [x for par in e.cuandos for x in par]
        return any(contiene_agregada(x) for x in partes)
    return False
