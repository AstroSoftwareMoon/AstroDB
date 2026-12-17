import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import astrodb  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def con(tmp_path):
    c = astrodb.conectar(datos=str(tmp_path / "datos"))
    c.ejecutar("CREAR BASE DE DATOS prueba; USAR prueba;")
    return c


@pytest.fixture
def tienda(tmp_path):
    c = astrodb.conectar(datos=str(tmp_path / "datos"))
    with open(os.path.join(RAIZ, "ejemplos", "tienda.sql"), encoding="utf-8") as f:
        c.ejecutar_todo(f.read())
    return c


def filas(con, sql):
    return con.ejecutar(sql).filas


def error(con, sql):
    with pytest.raises(astrodb.ErrorAstro) as e:
        con.ejecutar_todo(sql)
    return e.value
