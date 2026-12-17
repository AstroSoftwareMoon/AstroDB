"""Almacenamiento en disco.

Igual que MariaDB guarda cada base de datos como una carpeta dentro de su
directorio de datos (``/var/lib/mysql``), AstroDB usa:

    <directorio de datos>/
        tienda/                     <- base de datos
            clientes.tabla.json     <- definición + filas de la tabla
            pedidos.tabla.json
            _vistas.json            <- vistas de la base de datos

Los archivos son JSON legibles para que puedas abrirlos y ver cómo se guardan los datos.
"""

import json
import os
import shutil
from pathlib import Path

from . import errores
from .tipos import TipoDato
from .valores import a_json, desde_json

SUFIJO = ".tabla.json"
ARCHIVO_VISTAS = "_vistas.json"


def validar_nombre(nombre, es_bd=True):
    malo = (not nombre or len(nombre) > 64 or nombre.startswith(".") or nombre.strip() != nombre
            or any(c in nombre for c in '/\\\0:*?"<>|'))
    if malo:
        raise errores.nombre_bd_incorrecto(nombre) if es_bd else errores.nombre_tabla_incorrecto(nombre)


class ColumnaTabla:
    def __init__(self, nombre, tipo, nulo=True, defecto=None, auto_incremento=False):
        self.nombre = nombre
        self.tipo = tipo
        self.nulo = nulo
        self.defecto = defecto              # texto AstroSQL de la expresión, o None
        self.auto_incremento = auto_incremento
        self._defecto_expr = None

    def expr_defecto(self):
        if self.defecto is None:
            return None
        if self._defecto_expr is None:
            from .analizador import analizar_expresion
            self._defecto_expr = analizar_expresion(self.defecto)
        return self._defecto_expr

    def copia(self):
        return ColumnaTabla(self.nombre, TipoDato(self.tipo.nombre, list(self.tipo.params)),
                            self.nulo, self.defecto, self.auto_incremento)

    def a_json(self):
        return {"nombre": self.nombre, "tipo": self.tipo.a_json(), "nulo": self.nulo,
                "defecto": self.defecto, "auto_incremento": self.auto_incremento}

    @classmethod
    def desde_json(cls, d):
        return cls(d["nombre"], TipoDato.desde_json(d["tipo"]), d.get("nulo", True),
                   d.get("defecto"), d.get("auto_incremento", False))


class Tabla:
    def __init__(self, bd, nombre):
        self.bd = bd
        self.nombre = nombre
        self.columnas = []
        self.clave_primaria = []        # nombres de columnas
        self.indices = []               # {"nombre", "columnas", "unico"}
        self.foraneas = []              # {"nombre", "columnas", "tabla_ref", "columnas_ref", "al_eliminar", "al_actualizar"}
        self.verificaciones = []        # {"nombre", "expr"}
        self.filas = []
        self.auto_incremento = 1
        self._cache_verif = {}

    # --- columnas ---------------------------------------------------------
    def indice_columna(self, nombre):
        n = nombre.lower()
        for i, c in enumerate(self.columnas):
            if c.nombre.lower() == n:
                return i
        return None

    def columna(self, nombre):
        i = self.indice_columna(nombre)
        return None if i is None else self.columnas[i]

    def nombres_columnas(self):
        return [c.nombre for c in self.columnas]

    def nombre_real(self, col):
        c = self.columna(col)
        return c.nombre if c else col

    def claves_unicas(self):
        """[(nombre_clave, [índices de columna])] de la clave primaria y los índices únicos."""
        res = []
        if self.clave_primaria:
            res.append(("PRIMARIA", [self.indice_columna(c) for c in self.clave_primaria]))
        for ind in self.indices:
            if ind["unico"]:
                res.append((ind["nombre"], [self.indice_columna(c) for c in ind["columnas"]]))
        return res

    def expr_verificacion(self, v):
        clave = v["expr"]
        if clave not in self._cache_verif:
            from .analizador import analizar_expresion
            self._cache_verif[clave] = analizar_expresion(clave)
        return self._cache_verif[clave]

    # --- copia / serialización -----------------------------------------------
    def copia(self):
        t = Tabla(self.bd, self.nombre)
        t.columnas = [c.copia() for c in self.columnas]
        t.clave_primaria = list(self.clave_primaria)
        t.indices = [dict(i, columnas=list(i["columnas"])) for i in self.indices]
        t.foraneas = [dict(f, columnas=list(f["columnas"]), columnas_ref=list(f["columnas_ref"]))
                      for f in self.foraneas]
        t.verificaciones = [dict(v) for v in self.verificaciones]
        t.filas = list(self.filas)
        t.auto_incremento = self.auto_incremento
        return t

    def a_json(self):
        return {
            "formato": "astrodb-tabla-1",
            "nombre": self.nombre,
            "columnas": [c.a_json() for c in self.columnas],
            "clave_primaria": self.clave_primaria,
            "indices": self.indices,
            "foraneas": self.foraneas,
            "verificaciones": self.verificaciones,
            "auto_incremento": self.auto_incremento,
            "filas": [[a_json(v) for v in f] for f in self.filas],
        }

    @classmethod
    def desde_json(cls, bd, d):
        t = cls(bd, d["nombre"])
        t.columnas = [ColumnaTabla.desde_json(c) for c in d["columnas"]]
        t.clave_primaria = d.get("clave_primaria", [])
        t.indices = d.get("indices", [])
        t.foraneas = d.get("foraneas", [])
        t.verificaciones = d.get("verificaciones", [])
        t.auto_incremento = d.get("auto_incremento", 1)
        tipos = [c.tipo for c in t.columnas]
        t.filas = [[tipo.desde_json_valor(desde_json(v)) for tipo, v in zip(tipos, f)] for f in d.get("filas", [])]
        return t


class Almacen:
    def __init__(self, directorio):
        self.dir = Path(directorio).expanduser()
        self.dir.mkdir(parents=True, exist_ok=True)
        self._tablas = {}
        self._vistas = {}

    # --- bases de datos ---------------------------------------------------------
    def bases_datos(self):
        return sorted((p.name for p in self.dir.iterdir() if p.is_dir() and not p.name.startswith(".")),
                      key=str.lower)

    def nombre_bd(self, nombre):
        """Nombre real de la base de datos (sin distinguir mayúsculas) o None."""
        if nombre is None:
            return None
        n = nombre.lower()
        for b in self.bases_datos():
            if b.lower() == n:
                return b
        return None

    def crear_bd(self, nombre):
        validar_nombre(nombre)
        (self.dir / nombre).mkdir()

    def borrar_bd(self, nombre):
        real = self.nombre_bd(nombre)
        n = len(self.nombres_tablas(real))
        shutil.rmtree(self.dir / real)
        for k in [k for k in self._tablas if k[0] == real.lower()]:
            del self._tablas[k]
        self._vistas.pop(real.lower(), None)
        return n

    # --- tablas ---------------------------------------------------------------
    def nombres_tablas(self, bd):
        ruta = self.dir / bd
        if not ruta.is_dir():
            return []
        nombres = []
        for p in ruta.iterdir():
            if p.name.endswith(SUFIJO):
                nombres.append(p.name[: -len(SUFIJO)])
        return sorted(nombres, key=str.lower)

    def nombre_tabla(self, bd, nombre):
        n = nombre.lower()
        for t in self.nombres_tablas(bd):
            if t.lower() == n:
                return t
        return None

    def tabla(self, bd, nombre):
        clave = (bd.lower(), nombre.lower())
        t = self._tablas.get(clave)
        if t is not None:
            return t
        real = self.nombre_tabla(bd, nombre)
        if real is None:
            return None
        with open(self.dir / bd / (real + SUFIJO), encoding="utf-8") as f:
            t = Tabla.desde_json(bd, json.load(f))
        self._tablas[clave] = t
        return t

    def tablas(self, bd):
        return [self.tabla(bd, n) for n in self.nombres_tablas(bd)]

    def guardar(self, tabla):
        ruta = self.dir / tabla.bd / (tabla.nombre + SUFIJO)
        _escribir_json(ruta, tabla.a_json())
        self._tablas[(tabla.bd.lower(), tabla.nombre.lower())] = tabla

    def borrar_tabla(self, bd, nombre):
        real = self.nombre_tabla(bd, nombre)
        (self.dir / bd / (real + SUFIJO)).unlink()
        self._tablas.pop((bd.lower(), nombre.lower()), None)

    def renombrar_tabla(self, tabla, nuevo):
        validar_nombre(nuevo, False)
        viejo = tabla.nombre
        os.replace(self.dir / tabla.bd / (viejo + SUFIJO), self.dir / tabla.bd / (nuevo + SUFIJO))
        self._tablas.pop((tabla.bd.lower(), viejo.lower()), None)
        tabla.nombre = nuevo
        self.guardar(tabla)

    # --- vistas ---------------------------------------------------------------
    def vistas(self, bd):
        clave = bd.lower()
        if clave not in self._vistas:
            ruta = self.dir / bd / ARCHIVO_VISTAS
            datos = {}
            if ruta.exists():
                with open(ruta, encoding="utf-8") as f:
                    for v in json.load(f):
                        datos[v["nombre"].lower()] = v
            self._vistas[clave] = datos
        return self._vistas[clave]

    def guardar_vistas(self, bd):
        datos = sorted(self.vistas(bd).values(), key=lambda v: v["nombre"].lower())
        _escribir_json(self.dir / bd / ARCHIVO_VISTAS, datos)


def _escribir_json(ruta, datos):
    tmp = ruta.with_name(ruta.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ruta)
