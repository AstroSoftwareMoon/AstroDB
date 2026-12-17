"""Tipos de datos de AstroDB y su equivalente en MariaDB."""

import datetime
import re
from decimal import Decimal, InvalidOperation

from . import errores
from .valores import a_texto, a_decimal, cuantizar, NUMERICOS

# nombre en AstroDB -> nombre en MariaDB
TIPOS = {
    "ENTERO": "INT",
    "ENTERO_GRANDE": "BIGINT",
    "DECIMAL": "DECIMAL",
    "FLOTANTE": "FLOAT",
    "DOBLE": "DOUBLE",
    "CADENA": "VARCHAR",
    "TEXTO": "TEXT",
    "BOOLEANO": "BOOLEAN",
    "FECHA": "DATE",
    "FECHA_HORA": "DATETIME",
    "HORA": "TIME",
    "ENUMERADO": "ENUM",
}

# Sinónimos que también se aceptan al escribir
SINONIMOS = {"ENTERO_LARGO": "ENTERO_GRANDE", "LOGICO": "BOOLEANO", "BOOL": "BOOLEANO",
             "NUMERICO": "DECIMAL", "REAL": "DOBLE"}

_RANGOS = {
    "ENTERO": (-2147483648, 2147483647),
    "ENTERO_GRANDE": (-9223372036854775808, 9223372036854775807),
    "BOOLEANO": (-128, 127),
}

_RE_NUM_COMPLETO = re.compile(r"\s*[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?\s*")
_RE_FECHA = re.compile(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{1,2})(?::(\d{1,2}))?(?:\.\d+)?)?\s*")
_RE_HORA = re.compile(r"\s*(-?\d{1,3}):(\d{1,2})(?::(\d{1,2}))?(?:\.\d+)?\s*")


def _redondear_entero(v):
    """Redondea a entero 'alejándose del cero' en los .5, como MariaDB."""
    d = a_decimal(v)
    return int(d.quantize(Decimal(1), rounding="ROUND_HALF_UP"))


def _fecha_valida(a, m, d):
    if a == 0 and m == 0 and d == 0:
        return True  # '0000-00-00' es la "fecha cero" de MariaDB
    try:
        datetime.date(a, m, d)
        return True
    except ValueError:
        return False


class TipoDato:
    def __init__(self, nombre, params=None):
        self.nombre = nombre
        self.params = list(params or [])

    # ------------------------------------------------------------------
    def texto(self, idioma="es"):
        nombre = self.nombre if idioma == "es" else TIPOS[self.nombre]
        if self.nombre == "ENUMERADO":
            vals = ",".join("'" + str(p).replace("'", "''") + "'" for p in self.params)
            return f"{nombre}({vals})"
        if self.params:
            return f"{nombre}({','.join(str(p) for p in self.params)})"
        return nombre

    def __repr__(self):
        return self.texto()

    def a_json(self):
        return {"nombre": self.nombre, "params": self.params}

    @classmethod
    def desde_json(cls, d):
        return cls(d["nombre"], d.get("params"))

    @property
    def es_numerico(self):
        return self.nombre in ("ENTERO", "ENTERO_GRANDE", "DECIMAL", "FLOTANTE", "DOBLE", "BOOLEANO")

    @property
    def es_entero(self):
        return self.nombre in ("ENTERO", "ENTERO_GRANDE", "BOOLEANO")

    @property
    def longitud(self):
        if self.nombre == "CADENA":
            return self.params[0] if self.params else 255
        if self.nombre == "TEXTO":
            return 65535
        return None

    def valor_implicito(self):
        """Valor que MariaDB usa cuando una columna NO NULO se añade a una tabla con filas."""
        if self.es_numerico:
            return Decimal(0) if self.nombre == "DECIMAL" else 0
        if self.nombre == "FECHA":
            return "0000-00-00"
        if self.nombre == "FECHA_HORA":
            return "0000-00-00 00:00:00"
        if self.nombre == "HORA":
            return "00:00:00"
        if self.nombre == "ENUMERADO":
            return self.params[0] if self.params else ""
        return ""

    # ------------------------------------------------------------------
    def convertir(self, v, col="?", fila=1):
        """Convierte ``v`` al tipo de la columna o lanza el error que daría MariaDB (modo estricto)."""
        if v is None:
            return None
        n = self.nombre
        if n in ("ENTERO", "ENTERO_GRANDE", "BOOLEANO"):
            if isinstance(v, int):
                r = v
            elif isinstance(v, (Decimal, float)):
                r = _redondear_entero(v)
            else:
                s = str(v)
                if not _RE_NUM_COMPLETO.fullmatch(s):
                    raise errores.valor_incorrecto("entero", s, col, fila)
                r = _redondear_entero(Decimal(s.strip()))
            bajo, alto = _RANGOS[n]
            if not bajo <= r <= alto:
                raise errores.fuera_de_rango(col, fila)
            return r
        if n == "DECIMAL":
            p = self.params[0] if self.params else 10
            s_ = self.params[1] if len(self.params) > 1 else 0
            if isinstance(v, str) and not _RE_NUM_COMPLETO.fullmatch(v):
                raise errores.valor_incorrecto("decimal", v, col, fila)
            try:
                d = cuantizar(a_decimal(v if not isinstance(v, str) else Decimal(v.strip())), s_)
            except InvalidOperation:
                raise errores.valor_incorrecto("decimal", v, col, fila)
            if len(str(abs(int(d)))) > p - s_ and int(d) != 0:
                raise errores.fuera_de_rango(col, fila)
            return d
        if n in ("FLOTANTE", "DOBLE"):
            if isinstance(v, NUMERICOS):
                return float(v)
            s = str(v)
            if not _RE_NUM_COMPLETO.fullmatch(s):
                raise errores.valor_incorrecto("doble", s, col, fila)
            return float(s)
        if n in ("CADENA", "TEXTO"):
            s = a_texto(v)
            if len(s) > self.longitud:
                raise errores.datos_demasiado_largos(col, fila)
            return s
        if n == "FECHA":
            m = _RE_FECHA.fullmatch(a_texto(v))
            if not m or not _fecha_valida(int(m.group(1)), int(m.group(2)), int(m.group(3))):
                raise errores.fecha_incorrecta("fecha", a_texto(v), col, fila)
            return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        if n == "FECHA_HORA":
            m = _RE_FECHA.fullmatch(a_texto(v))
            if not m or not _fecha_valida(int(m.group(1)), int(m.group(2)), int(m.group(3))):
                raise errores.fecha_incorrecta("fecha y hora", a_texto(v), col, fila)
            h, mi, se = (int(m.group(4) or 0), int(m.group(5) or 0), int(m.group(6) or 0))
            if h > 23 or mi > 59 or se > 59:
                raise errores.fecha_incorrecta("fecha y hora", a_texto(v), col, fila)
            return (f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d} "
                    f"{h:02d}:{mi:02d}:{se:02d}")
        if n == "HORA":
            m = _RE_HORA.fullmatch(a_texto(v))
            if not m or int(m.group(2)) > 59 or int(m.group(3) or 0) > 59:
                raise errores.fecha_incorrecta("hora", a_texto(v), col, fila)
            h = int(m.group(1))
            signo = "-" if h < 0 or m.group(1).startswith("-") else ""
            return f"{signo}{abs(h):02d}:{int(m.group(2)):02d}:{int(m.group(3) or 0):02d}"
        if n == "ENUMERADO":
            s = a_texto(v)
            for opcion in self.params:
                if str(opcion).lower() == s.lower():
                    return opcion
            raise errores.datos_truncados(col, fila)
        return v

    def desde_json_valor(self, v):
        if v is None:
            return None
        if self.nombre == "DECIMAL":
            return a_decimal(v["$dec"] if isinstance(v, dict) else v)
        return v
