"""AstroDB: una base de datos relacional estilo MariaDB con el lenguaje SQL en español.

Uso desde Python::

    import astrodb

    con = astrodb.conectar(datos="./misdatos")
    con.ejecutar("CREAR BASE DE DATOS SI NO EXISTE tienda")
    con.ejecutar("USAR tienda")
    filas = con.consultar("SELECCIONAR * DE clientes DONDE ciudad = ?", ["Madrid"])
"""

from .errores import ErrorAstro
from .evaluador import VERSION
from .motor import Motor, Resultado, Sesion
from .traductor import a_mariadb

__version__ = "1.0.0"
__all__ = ["conectar", "Conexion", "Motor", "Sesion", "Resultado", "ErrorAstro", "VERSION", "a_mariadb"]


class Conexion:
    """Una conexión a AstroDB, local (en el mismo proceso) o remota (a astrodb-servidor)."""

    def __init__(self, interna):
        self._interna = interna

    @property
    def bd(self):
        return self._interna.bd

    def ejecutar(self, sql, parametros=None):
        """Ejecuta sentencias y devuelve el ``Resultado`` de la última."""
        resultados = self._interna.ejecutar(sql, parametros)
        return resultados[-1] if resultados else None

    def ejecutar_todo(self, sql, parametros=None):
        """Ejecuta sentencias y devuelve la lista de resultados."""
        return self._interna.ejecutar(sql, parametros)

    def consultar(self, sql, parametros=None):
        """Ejecuta una consulta y devuelve las filas como diccionarios {columna: valor}."""
        r = self.ejecutar(sql, parametros)
        return r.como_diccionarios() if r is not None and r.es_consulta else []

    def cerrar(self):
        self._interna.cerrar()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cerrar()


def conectar(datos=None, base_datos=None, anfitrion=None, puerto=3307):
    """Abre una conexión.

    * Sin ``anfitrion``: usa el directorio de datos ``datos`` directamente (modo incrustado).
    * Con ``anfitrion``: se conecta a un ``astrodb-servidor`` por la red.
    """
    if anfitrion:
        from .red import ConexionRemota
        return Conexion(ConexionRemota(anfitrion, puerto, base_datos))
    return Conexion(Motor(datos).sesion(base_datos))
