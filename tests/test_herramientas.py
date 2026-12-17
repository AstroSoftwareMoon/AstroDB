import io
import os
import threading

import pytest

import astrodb
from astrodb.cliente import Cliente, extraer_sentencias
from astrodb.red import ServidorAstro, ConexionRemota
from astrodb.traductor import a_mariadb, a_astrosql
from astrodb.volcado import volcar
from conftest import RAIZ, filas


# --- traductor -------------------------------------------------------------------

@pytest.mark.parametrize("es, en", [
    ("SELECCIONAR * DE clientes DONDE ciudad = 'Madrid' Y edad >= 18 ORDENAR POR nombre DESC LIMITE 10",
     "SELECT * FROM clientes WHERE ciudad = 'Madrid' AND edad >= 18 ORDER BY nombre DESC LIMIT 10;"),
    ("CREAR BASE DE DATOS SI NO EXISTE tienda",
     "CREATE DATABASE IF NOT EXISTS tienda;"),
    ("INSERTAR EN t (a, b) VALORES (1, 'x'), (2, NULO)",
     "INSERT INTO t (a, b) VALUES (1, 'x'), (2, NULL);"),
    ("ACTUALIZAR t ESTABLECER a = a + 1 DONDE b NO ES NULO",
     "UPDATE t SET a = a + 1 WHERE b IS NOT NULL;"),
    ("ELIMINAR DE t DONDE a EN (1, 2) O b PARECE 'x%'",
     "DELETE FROM t WHERE a IN (1, 2) OR b LIKE 'x%';"),
    ("SELECCIONAR c.nombre, CONTAR(*) COMO n DE clientes c UNIR IZQUIERDA pedidos p SOBRE p.cliente_id = c.id "
     "AGRUPAR POR c.nombre TENIENDO CONTAR(*) > 1",
     "SELECT c.nombre, COUNT(*) AS n FROM clientes AS c LEFT JOIN pedidos AS p ON p.cliente_id = c.id "
     "GROUP BY c.nombre HAVING COUNT(*) > 1;"),
    ("CREAR TABLA t (id ENTERO AUTO_INCREMENTO CLAVE PRIMARIA, fecha FECHA NO NULO, precio DECIMAL(10,2) POR DEFECTO 0)",
     "CREATE TABLE t (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  fecha DATE NOT NULL,\n"
     "  precio DECIMAL(10,2) DEFAULT 0\n);"),
    ("SELECCIONAR CASO CUANDO x ENTRE 1 Y 5 ENTONCES 'bajo' SINO 'alto' FIN DE t",
     "SELECT CASE WHEN x BETWEEN 1 AND 5 THEN 'bajo' ELSE 'alto' END FROM t;"),
    ("SELECCIONAR MAYUSCULAS(nombre), SI_NULO(ciudad, '?'), CONVERTIR(precio COMO ENTERO) DE t",
     "SELECT UPPER(nombre), IFNULL(ciudad, '?'), CAST(precio AS SIGNED) FROM t;"),
    ("ALTERAR TABLA t AGREGAR COLUMNA c CADENA(20) DESPUES b, RENOMBRAR COLUMNA a A z",
     "ALTER TABLE t ADD COLUMN c VARCHAR(20) AFTER b, RENAME COLUMN a TO z;"),
    ("INICIAR TRANSACCION; CONFIRMAR; REVERTIR",
     "START TRANSACTION;\nCOMMIT;\nROLLBACK;"),
    ("SELECCIONAR `order` DE `select`", "SELECT `order` FROM `select`;"),
    ("SELECCIONAR (a + b) * c, a + b * c", "SELECT (a + b) * c, a + b * c;"),
    ("MOSTRAR TABLAS", "SHOW TABLES;"),
    ("SELECCIONAR 1 UNION TODO SELECCIONAR 2", "SELECT 1 UNION ALL SELECT 2;"),
])
def test_traducir(es, en):
    assert a_mariadb(es) == en


def test_traduccion_ida_y_vuelta():
    with open(os.path.join(RAIZ, "ejemplos", "tienda.sql"), encoding="utf-8") as f:
        texto = f.read()
    normalizado = a_astrosql(texto)
    assert a_astrosql(normalizado) == normalizado


# --- cliente ---------------------------------------------------------------------

def test_extraer_sentencias():
    s, resto, comilla = extraer_sentencias("SELECCIONAR 1; SELECCIONAR ';'\\G SELECCIONAR")
    assert s == [("SELECCIONAR 1", False), ("SELECCIONAR ';'", True)]
    assert resto.strip() == "SELECCIONAR"
    s, resto, comilla = extraer_sentencias("SELECCIONAR 'abierta")
    assert comilla == "'"


def _cliente(tmp_path, lote=False):
    salida = io.StringIO()
    con = astrodb.Motor(str(tmp_path / "datos")).sesion()
    return Cliente(con, "prueba", lote=lote, salida=salida, errores_a=salida), salida


def test_cliente_tabla(tmp_path):
    cli, out = _cliente(tmp_path)
    cli.ejecutar_guion("CREAR BASE DE DATOS b; USAR b; CREAR TABLA t (id ENTERO, n TEXTO);"
                       "INSERTAR EN t VALORES (1, 'Ana'), (22, NULO); SELECCIONAR * DE t; SELECCIONAR * DE t DONDE id > 99;")
    texto = out.getvalue()
    assert "Consulta OK, 1 fila afectada" in texto
    assert "Base de datos cambiada" in texto
    assert "|  1 | Ana  |" in texto and "| 22 | NULL |" in texto
    assert "2 filas en el conjunto" in texto
    assert "Conjunto vacío" in texto


def test_cliente_lote_y_errores(tmp_path):
    cli, out = _cliente(tmp_path, lote=True)
    codigo = cli.ejecutar_guion("SELECCIONAR 1 COMO a, 'x' COMO b;\nSELECCIONAR nada;\nSELECCIONAR 2;")
    texto = out.getvalue()
    assert codigo == 1
    assert "a\tb\n1\tx" in texto
    assert "ERROR 1054 (42S22) en la línea 2" in texto
    assert "\n2\n" not in texto  # se detiene en el primer error


def test_cliente_comandos(tmp_path):
    cli, out = _cliente(tmp_path)
    cli.ejecutar_guion("traducir SELECCIONAR 1 DE t DONDE a ES NULO\nayuda UNIR\n")
    texto = out.getvalue()
    assert "SELECT 1 FROM t WHERE a IS NULL;" in texto
    assert "LEFT JOIN" in texto


# --- servidor ----------------------------------------------------------------------

def test_servidor(tmp_path):
    motor = astrodb.Motor(str(tmp_path / "datos"))
    servidor = ServidorAstro(("127.0.0.1", 0), motor)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        puerto = servidor.server_address[1]
        c1 = astrodb.conectar(anfitrion="127.0.0.1", puerto=puerto)
        c1.ejecutar_todo("CREAR BASE DE DATOS b; USAR b; CREAR TABLA t (d DECIMAL(5,2), n TEXTO);")
        c1.ejecutar("INSERTAR EN t VALORES (?, ?)", [1.25, "uno"])
        assert c1.bd == "b"
        c2 = ConexionRemota("127.0.0.1", puerto, "b")
        from decimal import Decimal
        assert c2.ejecutar("SELECCIONAR * DE t")[0].filas == [[Decimal("1.25"), "uno"]]
        with pytest.raises(astrodb.ErrorAstro) as e:
            c2.ejecutar("SELECCIONAR * DE nada")
        assert e.value.codigo == 1146
        c1.cerrar()
        c2.cerrar()
    finally:
        servidor.shutdown()
        servidor.server_close()


# --- volcado -----------------------------------------------------------------------

def test_volcado_y_restauracion(tienda, tmp_path):
    motor = tienda._interna.motor
    texto = volcar(motor, ["tienda"])
    assert "CREAR TABLA" in texto and "INSERTAR EN" in texto
    nueva = astrodb.conectar(datos=str(tmp_path / "otra"))
    nueva.ejecutar_todo(texto)
    for t in ("clientes", "productos", "pedidos", "lineas_pedido", "resumen_clientes"):
        assert filas(nueva, f"SELECCIONAR * DE {t}") == filas(tienda, f"SELECCIONAR * DE {t}")
    ingles = volcar(motor, ["tienda"], ingles=True)
    assert "CREATE TABLE" in ingles and "FOREIGN KEY" in ingles and "INSERT INTO" in ingles
    assert "CREAR" not in ingles.replace("-- ", "")
