"""Cliente de línea de comandos ``astrodb`` (el equivalente al cliente ``mariadb``)."""

import argparse
import os
import sys
import time
from decimal import Decimal

from . import errores
from .ayuda import ayuda
from .evaluador import VERSION
from .motor import Motor
from .traductor import a_mariadb
from .valores import formatear

PROMPT_CONTINUAR = "    -> "


# ---------------------------------------------------------------------------
# Formato de resultados
# ---------------------------------------------------------------------------

def _plural(n, singular, plural):
    return f"{n} {singular if n == 1 else plural}"


def _segundos(dt):
    return f"{dt:.3f}".replace(".", ",") + " seg"


def _ancho(texto):
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 0 if unicodedata.combining(c) else 1
               for c in texto)


def _es_num(v):
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


def tabla_texto(columnas, filas):
    """Dibuja una tabla con bordes, como el cliente de MariaDB."""
    textos = [[formatear(v).replace("\n", "\\n") for v in f] for f in filas]
    anchos = [_ancho(c) for c in columnas]
    for f in textos:
        for i, t in enumerate(f):
            anchos[i] = max(anchos[i], _ancho(t))
    borde = "+" + "+".join("-" * (a + 2) for a in anchos) + "+"

    def celda(t, a, derecha):
        relleno = " " * (a - _ancho(t))
        return " " + (relleno + t if derecha else t + relleno) + " "

    lineas = [borde, "|" + "|".join(celda(c, a, False) for c, a in zip(columnas, anchos)) + "|", borde]
    for f, fila_original in zip(textos, filas):
        lineas.append("|" + "|".join(celda(t, a, _es_num(v)) for t, a, v in zip(f, anchos, fila_original)) + "|")
    lineas.append(borde)
    return "\n".join(lineas)


def vertical_texto(columnas, filas):
    ancho = max((_ancho(c) for c in columnas), default=0)
    lineas = []
    for n, f in enumerate(filas, 1):
        lineas.append(f"{'*' * 27} {n}. fila {'*' * 27}")
        for c, v in zip(columnas, f):
            lineas.append(f"{' ' * (ancho - _ancho(c))}{c}: {formatear(v)}")
    return "\n".join(lineas)


def lote_texto(columnas, filas):
    """Formato separado por tabuladores (modo por lotes, como `mariadb -B`)."""
    lineas = ["\t".join(columnas)]
    for f in filas:
        lineas.append("\t".join(formatear(v).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")
                                for v in f))
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Separar la entrada en sentencias
# ---------------------------------------------------------------------------

def extraer_sentencias(texto):
    """Devuelve ([(sentencia, vertical)], resto_sin_terminar, comilla_abierta)."""
    sentencias = []
    actual = []
    i = 0
    n = len(texto)
    comilla = None
    while i < n:
        c = texto[i]
        if comilla:
            actual.append(c)
            if c == "\\" and comilla != "`" and i + 1 < n:
                actual.append(texto[i + 1])
                i += 2
                continue
            if c == comilla:
                if i + 1 < n and texto[i + 1] == comilla:
                    actual.append(texto[i + 1])
                    i += 2
                    continue
                comilla = None
            i += 1
            continue
        if c in ("'", '"', "`"):
            comilla = c
            actual.append(c)
            i += 1
            continue
        if (texto.startswith("--", i) and (i + 2 >= n or texto[i + 2].isspace())) or c == "#":
            j = texto.find("\n", i)
            j = n if j < 0 else j
            actual.append(texto[i:j])
            i = j
            continue
        if texto.startswith("/*", i):
            j = texto.find("*/", i + 2)
            if j < 0:
                actual.append(texto[i:])
                return sentencias, "".join(actual), "/*"
            actual.append(texto[i:j + 2])
            i = j + 2
            continue
        if c == ";" or (c == "\\" and i + 1 < n and texto[i + 1] in "gG"):
            vertical = c == "\\" and texto[i + 1] == "G"
            s = "".join(actual).strip()
            if s:
                sentencias.append((s, vertical))
            actual = []
            i += 1 if c == ";" else 2
            continue
        actual.append(c)
        i += 1
    return sentencias, "".join(actual), comilla


# ---------------------------------------------------------------------------
# Cliente
# ---------------------------------------------------------------------------

class Cliente:
    def __init__(self, conexion, descripcion, lote=False, ingles=False, forzar=False,
                 salida=None, errores_a=None):
        self.con = conexion
        self.descripcion = descripcion
        self.lote = lote
        self.ingles = ingles
        self.forzar = forzar
        self.out = salida or sys.stdout
        self.err = errores_a or (sys.stderr if lote else self.out)
        self.salir = False

    def escribir(self, texto=""):
        print(texto, file=self.out)

    # --- ejecución ----------------------------------------------------------
    def ejecutar_sql(self, texto, vertical=False, linea=None):
        """Ejecuta una sentencia y muestra el resultado. Devuelve False si hubo error."""
        if self.ingles:
            try:
                self.escribir("-- MariaDB: " + a_mariadb(texto).replace("\n", " "))
            except errores.ErrorAstro:
                pass
        t0 = time.perf_counter()
        try:
            resultados = self.con.ejecutar(texto)
        except errores.ErrorAstro as e:
            for r in getattr(e, "resultados_parciales", []):
                self.mostrar(r, 0.0, vertical)
            donde = f" en la línea {linea}" if (self.lote and linea) else ""
            print(f"ERROR {e.codigo} ({e.estado}){donde}: {e.mensaje}", file=self.err)
            return False
        dt = time.perf_counter() - t0
        for r in resultados:
            self.mostrar(r, dt, vertical)
        return True

    def mostrar(self, r, dt, vertical=False):
        if self.lote:
            if r.es_consulta and r.filas:
                self.escribir(vertical_texto(r.columnas, r.filas) if vertical else lote_texto(r.columnas, r.filas))
            return
        if r.es_consulta:
            if r.filas:
                self.escribir(vertical_texto(r.columnas, r.filas) if vertical else tabla_texto(r.columnas, r.filas))
                self.escribir(f"{_plural(len(r.filas), 'fila', 'filas')} en el conjunto ({_segundos(dt)})")
            else:
                self.escribir(f"Conjunto vacío ({_segundos(dt)})")
        elif r.mensaje:
            self.escribir(r.mensaje)
        else:
            self.escribir(f"Consulta OK, {_plural(r.afectadas, 'fila afectada', 'filas afectadas')} "
                          f"({_segundos(dt)})")
            if r.info:
                self.escribir(r.info)
        self.escribir()

    # --- comandos del cliente --------------------------------------------------
    def comando(self, linea):
        """Procesa un comando del cliente. Devuelve True si la línea era un comando."""
        s = linea.strip()
        if not s:
            return False
        palabra, _, resto = s.partition(" ")
        p = palabra.lower().rstrip(";")
        resto = resto.strip()
        if p in ("salir", "\\q", "exit", "quit"):
            self.salir = True
            if not self.lote:
                self.escribir("¡Adiós!")
            return True
        if p in ("ayuda", "\\h", "?", "\\?", "help"):
            self.escribir(ayuda(resto or None))
            return True
        if p in ("estado", "\\s"):
            self.estado()
            return True
        if p in ("fuente", "\\.", "source"):
            self.fuente(resto.rstrip(";").strip())
            return True
        if p in ("traducir", "\\t"):
            try:
                self.escribir(a_mariadb(resto))
            except errores.ErrorAstro as e:
                self.escribir(str(e))
            return True
        if p == "\\ingles":
            self.ingles = not self.ingles
            self.escribir("Equivalente MariaDB: " + ("ACTIVADO" if self.ingles else "DESACTIVADO"))
            return True
        return False

    def estado(self):
        self.escribir("-" * 50)
        self.escribir(f"astrodb  Ver {VERSION}")
        self.escribir(f"Conexión:            {self.descripcion}")
        self.escribir(f"Base de datos actual: {self.con.bd or ''}")
        self.escribir(f"Equivalente MariaDB: {'activado' if self.ingles else 'desactivado'}")
        self.escribir("-" * 50)

    def fuente(self, archivo):
        if not archivo:
            self.escribir("Uso: fuente <archivo.sql>")
            return
        try:
            with open(os.path.expanduser(archivo), encoding="utf-8") as f:
                texto = f.read()
        except OSError as e:
            print(f"ERROR: no se pudo abrir el archivo '{archivo}': {e.strerror}", file=self.err)
            return
        self.ejecutar_guion(texto)

    def ejecutar_guion(self, texto):
        """Ejecuta un guion completo (archivo o entrada estándar). Devuelve 0 o 1."""
        lineas = texto.splitlines(keepends=True)
        buffer = ""
        linea_inicio = 1
        error = False
        for num, linea in enumerate(lineas, 1):
            if not buffer.strip():
                if self.comando(linea):
                    if self.salir:
                        break
                    continue
                linea_inicio = num
            buffer += linea
            sentencias, buffer, _ = extraer_sentencias(buffer)
            for s, vertical in sentencias:
                if not self.ejecutar_sql(s, vertical, linea_inicio):
                    error = True
                    if not self.forzar:
                        return 1
            if sentencias:
                linea_inicio = num
        if buffer.strip():
            if not self.ejecutar_sql(buffer.strip(), False, linea_inicio):
                error = True
        return 1 if error else 0

    # --- modo interactivo -----------------------------------------------------
    def interactivo(self):
        try:
            import readline  # noqa: F401  (historial y edición de línea)
            historial = os.path.expanduser("~/.astrodb_historial")
            try:
                readline.read_history_file(historial)
            except OSError:
                pass
            import atexit
            atexit.register(lambda: _guardar_historial(readline, historial))
        except ImportError:
            pass
        self.escribir("Bienvenido al monitor de AstroDB.  Las sentencias terminan con ; o \\g.")
        self.escribir(f"Versión del servidor: {VERSION} ({self.descripcion})")
        self.escribir()
        self.escribir("AstroDB es un clon educativo de MariaDB con el lenguaje SQL en español.")
        self.escribir()
        self.escribir("Escribe 'ayuda;' o '\\h' para ver la ayuda. Escribe '\\c' para descartar la sentencia actual.")
        self.escribir("Escribe '\\ingles' para ver cómo se escribe cada sentencia en MariaDB.")
        self.escribir()
        buffer = ""
        comilla = None
        while not self.salir:
            if buffer.strip():
                prompt = f"    {comilla}> " if comilla else PROMPT_CONTINUAR
            else:
                prompt = f"AstroDB [{self.con.bd or '(ninguna)'}]> "
            try:
                linea = input(prompt)
            except EOFError:
                self.escribir("¡Adiós!")
                break
            except KeyboardInterrupt:
                self.escribir("^C")
                buffer = ""
                comilla = None
                continue
            if not buffer.strip() and self.comando(linea):
                continue
            if not comilla and linea.rstrip().endswith("\\c"):
                buffer = ""
                continue
            buffer += linea + "\n"
            sentencias, buffer, comilla = extraer_sentencias(buffer)
            for s, vertical in sentencias:
                self.ejecutar_sql(s, vertical)
            if comilla == "/*":
                comilla = None


def _guardar_historial(readline, ruta):
    try:
        readline.write_history_file(ruta)
    except OSError:
        pass


def main(argv=None):
    p = argparse.ArgumentParser(prog="astrodb", add_help=False,
                                description="Cliente de AstroDB: la base de datos con SQL en español "
                                            "(el equivalente al cliente `mariadb`).")
    p.add_argument("bd", nargs="?", help="base de datos a usar al conectar")
    p.add_argument("-?", "--ayuda", action="help", help="muestra esta ayuda y sale")
    p.add_argument("-e", "--ejecutar", metavar="SQL", help="ejecuta las sentencias y sale")
    p.add_argument("-d", "--datos", metavar="DIR", help="directorio de datos (modo local; por defecto ~/.astrodb/datos)")
    p.add_argument("-h", "--anfitrion", metavar="HOST", help="conecta a un astrodb-servidor en ese anfitrión")
    p.add_argument("-P", "--puerto", type=int, default=3307, help="puerto del servidor (3307)")
    p.add_argument("-B", "--lote", action="store_true", help="salida separada por tabuladores, sin bordes")
    p.add_argument("-t", "--tabla", action="store_true", help="fuerza la salida en tabla aunque no sea interactivo")
    p.add_argument("-f", "--forzar", action="store_true", help="sigue ejecutando aunque haya errores")
    p.add_argument("--ingles", action="store_true", help="muestra el equivalente MariaDB de cada sentencia")
    p.add_argument("-V", "--version", action="version", version=f"astrodb Ver {VERSION}")
    args = p.parse_args(argv)

    try:
        if args.anfitrion:
            from .red import ConexionRemota
            con = ConexionRemota(args.anfitrion, args.puerto, args.bd)
            descripcion = f"{args.anfitrion} vía TCP/IP, puerto {args.puerto}"
        else:
            motor = Motor(args.datos)
            con = motor.sesion(args.bd)
            descripcion = f"local, datos en {motor.directorio}"
    except errores.ErrorAstro as e:
        print(f"ERROR {e.codigo} ({e.estado}): {e.mensaje}", file=sys.stderr)
        return 1

    interactivo = args.ejecutar is None and sys.stdin.isatty()
    lote = args.lote or (not interactivo and not args.tabla and args.ejecutar is None)
    cliente = Cliente(con, descripcion, lote=lote, ingles=args.ingles, forzar=args.forzar)
    try:
        if args.ejecutar is not None:
            return cliente.ejecutar_guion(args.ejecutar)
        if not interactivo:
            return cliente.ejecutar_guion(sys.stdin.read())
        cliente.interactivo()
        return 0
    finally:
        con.cerrar()


if __name__ == "__main__":
    sys.exit(main())
