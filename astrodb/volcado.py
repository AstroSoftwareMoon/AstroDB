"""astrodb-volcado: copia de seguridad en forma de guion SQL (como mariadb-dump).

    astrodb-volcado tienda > tienda.sql            # en AstroSQL (español)
    astrodb-volcado --ingles tienda > tienda.sql   # listo para importar en MariaDB
"""

import argparse
import datetime
import sys

from . import errores
from . import sintaxis as S
from .analizador import analizar
from .evaluador import VERSION
from .motor import Motor, ddl_tabla
from .traductor import renderizar

FILAS_POR_INSERT = 100


def _orden_por_dependencias(tablas):
    """Ordena las tablas para que cada tabla vaya después de las que referencia."""
    por_nombre = {t.nombre.lower(): t for t in tablas}
    orden, visitadas, en_curso = [], set(), set()

    def visitar(t):
        k = t.nombre.lower()
        if k in visitadas or k in en_curso:
            return
        en_curso.add(k)
        for fk in t.foraneas:
            padre = por_nombre.get(fk["tabla_ref"].lower())
            if padre is not None and padre is not t:
                visitar(padre)
        en_curso.discard(k)
        visitadas.add(k)
        orden.append(t)

    for t in tablas:
        visitar(t)
    return orden


def volcar(motor, bases, ingles=False, sin_datos=False):
    idioma = "en" if ingles else "es"
    r = lambda nodo: renderizar(nodo, idioma) + ";"
    lineas = [
        f"-- Volcado de AstroDB {VERSION}",
        f"-- Fecha: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
        "-- Formato: " + ("SQL de MariaDB (inglés)" if ingles else "AstroSQL (español)"),
        "",
    ]
    almacen = motor.almacen
    for nombre in bases:
        bd = almacen.nombre_bd(nombre)
        if bd is None:
            raise errores.bd_desconocida(nombre)
        lineas += [f"-- {'Database' if ingles else 'Base de datos'}: {bd}", "",
                   r(S.CrearBaseDatos(bd, True)), r(S.Usar(bd)), ""]
        tablas = _orden_por_dependencias(almacen.tablas(bd))
        vistas = sorted(almacen.vistas(bd).values(), key=lambda v: v["nombre"].lower())
        for v in vistas:
            lineas.append(r(S.BorrarVista([(None, v["nombre"])], True)))
        for t in reversed(tablas):
            lineas.append(r(S.BorrarTabla([(None, t.nombre)], True)))
        lineas.append("")
        for t in tablas:
            lineas.append(f"-- {'Table structure' if ingles else 'Estructura de la tabla'} `{t.nombre}`")
            lineas.append(ddl_tabla(t, idioma) + ";")
            if t.filas and not sin_datos:
                lineas.append(f"-- {'Data for' if ingles else 'Datos de'} `{t.nombre}`")
                for i in range(0, len(t.filas), FILAS_POR_INSERT):
                    lote = t.filas[i:i + FILAS_POR_INSERT]
                    filas = [[S.Literal(v) for v in f] for f in lote]
                    lineas.append(r(S.Insertar(t.nombre, None, t.nombres_columnas(), filas)))
            lineas.append("")
        for v in vistas:
            consulta = analizar(v["sql"])[0]
            lineas.append(r(S.CrearVista(v["nombre"], None, consulta, True)))
        if vistas:
            lineas.append("")
    lineas.append("-- Fin del volcado")
    return "\n".join(lineas) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="astrodb-volcado",
                                description="Copia de seguridad de bases de datos AstroDB como guion SQL "
                                            "(el equivalente a mariadb-dump).")
    p.add_argument("bases", nargs="*", help="bases de datos a volcar")
    p.add_argument("--todas", action="store_true", help="vuelca todas las bases de datos")
    p.add_argument("--datos", help="directorio de datos (por defecto ~/.astrodb/datos)")
    p.add_argument("--ingles", action="store_true", help="genera SQL de MariaDB (inglés) en lugar de AstroSQL")
    p.add_argument("--sin-datos", action="store_true", help="solo la estructura, sin las filas")
    p.add_argument("-o", "--salida", help="archivo de salida (por defecto, la pantalla)")
    args = p.parse_args(argv)
    motor = Motor(args.datos)
    bases = motor.almacen.bases_datos() if args.todas else args.bases
    if not bases:
        p.error("indica al menos una base de datos o usa --todas")
    try:
        texto = volcar(motor, bases, args.ingles, args.sin_datos)
    except errores.ErrorAstro as e:
        print(e, file=sys.stderr)
        return 1
    if args.salida:
        with open(args.salida, "w", encoding="utf-8") as f:
            f.write(texto)
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
