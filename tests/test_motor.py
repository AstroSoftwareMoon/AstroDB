from decimal import Decimal

import pytest

import astrodb
from conftest import filas, error


# --- bases de datos y tablas ---------------------------------------------------

def test_bases_de_datos(con):
    con.ejecutar("CREAR BASE DE DATOS otra")
    assert ["otra"] in filas(con, "MOSTRAR BASES DE DATOS")
    assert error(con, "CREAR BASE DE DATOS otra").codigo == 1007
    con.ejecutar("CREAR BASE DE DATOS SI NO EXISTE otra")
    con.ejecutar("BORRAR BASE DE DATOS otra")
    assert error(con, "BORRAR BASE DE DATOS otra").codigo == 1008
    assert error(con, "USAR nada").codigo == 1049


def test_sin_base_de_datos(tmp_path):
    c = astrodb.conectar(datos=str(tmp_path))
    assert error(c, "CREAR TABLA t (a ENTERO)").codigo == 1046
    assert filas(c, "SELECCIONAR BASE_DATOS()") == [[None]]


def test_crear_tabla_y_describir(con):
    con.ejecutar("CREAR TABLA t (id ENTERO AUTO_INCREMENTO CLAVE PRIMARIA, n CADENA(10) NO NULO, "
                 "e CADENA(20) UNICO, x DECIMAL(5,2) POR DEFECTO 1.5)")
    d = filas(con, "DESCRIBIR t")
    assert d[0] == ["id", "entero", "NO", "PRI", None, "auto_incremento"]
    assert d[2][3] == "UNI"
    assert d[3][4] == "1.5"
    assert error(con, "CREAR TABLA t (a ENTERO)").codigo == 1050
    con.ejecutar("CREAR TABLA SI NO EXISTE t (a ENTERO)")
    assert error(con, "CREAR TABLA u (a ENTERO, A TEXTO)").codigo == 1060
    assert error(con, "CREAR TABLA u (a ENTERO CLAVE PRIMARIA, b ENTERO CLAVE PRIMARIA)").codigo == 1068
    assert error(con, "CREAR TABLA u (a ENTERO AUTO_INCREMENTO)").codigo == 1075
    assert error(con, "CREAR TABLA u (a ENTERO, CLAVE PRIMARIA (b))").codigo == 1072


def test_columna_llamada_clave(con):
    con.ejecutar("CREAR TABLA usuarios (clave CADENA(50), indice ENTERO, fecha FECHA)")
    con.ejecutar("INSERTAR EN usuarios VALORES ('secreto', 1, '2024-01-02')")
    assert filas(con, "SELECCIONAR clave, fecha DE usuarios DONDE indice = 1") == [["secreto", "2024-01-02"]]


def test_borrar_tabla(con):
    con.ejecutar("CREAR TABLA t (a ENTERO)")
    con.ejecutar("BORRAR TABLA t")
    assert error(con, "BORRAR TABLA t").codigo == 1051
    con.ejecutar("BORRAR TABLA SI EXISTE t")
    assert error(con, "SELECCIONAR * DE t").codigo == 1146


# --- insertar ------------------------------------------------------------------

def test_insertar_y_auto_incremento(con):
    con.ejecutar("CREAR TABLA t (id ENTERO AUTO_INCREMENTO CLAVE PRIMARIA, n CADENA(5))")
    r = con.ejecutar("INSERTAR EN t (n) VALORES ('a'), ('b')")
    assert r.afectadas == 2 and r.info.startswith("Registros: 2")
    con.ejecutar("INSERTAR EN t VALORES (10, 'c')")
    con.ejecutar("INSERTAR EN t (n) VALORES ('d')")
    assert filas(con, "SELECCIONAR id DE t") == [[1], [2], [10], [11]]
    assert filas(con, "SELECCIONAR ULTIMO_ID_INSERTADO()") == [[11]]


def test_errores_de_insercion(con):
    con.ejecutar("CREAR TABLA t (id ENTERO CLAVE PRIMARIA, n CADENA(3) NO NULO, e ENTERO)")
    assert error(con, "INSERTAR EN t VALORES (1, 'abcd', 1)").codigo == 1406
    assert error(con, "INSERTAR EN t VALORES (1, NULO, 1)").codigo == 1048
    assert error(con, "INSERTAR EN t (id) VALORES (1)").codigo == 1364
    assert error(con, "INSERTAR EN t VALORES (1, 'a')").codigo == 1136
    assert error(con, "INSERTAR EN t VALORES (1, 'a', 'xyz')").codigo == 1366
    assert error(con, "INSERTAR EN t (zz) VALORES (1)").codigo == 1054
    con.ejecutar("INSERTAR EN t VALORES (1, 'a', '42')")
    e = error(con, "INSERTAR EN t VALORES (1, 'b', 2)")
    assert e.codigo == 1062 and "PRIMARIA" in e.mensaje
    # la sentencia con error no deja filas a medias
    assert error(con, "INSERTAR EN t VALORES (2, 'b', 2), (1, 'c', 3)").codigo == 1062
    assert filas(con, "SELECCIONAR CONTAR(*) DE t") == [[1]]
    r = con.ejecutar("INSERTAR IGNORAR EN t VALORES (2, 'b', 2), (1, 'c', 3)")
    assert r.afectadas == 1


def test_unico_no_distingue_mayusculas(con):
    con.ejecutar("CREAR TABLA t (e CADENA(20) UNICO)")
    con.ejecutar("INSERTAR EN t VALORES ('Ana'), (NULO), (NULO)")
    assert error(con, "INSERTAR EN t VALORES ('ANA')").codigo == 1062


def test_tipos(con):
    con.ejecutar("CREAR TABLA t (f FECHA, fh FECHA_HORA, h HORA, b BOOLEANO, d DECIMAL(6,2), "
                 "color ENUMERADO('rojo','verde'), x DOBLE)")
    con.ejecutar("INSERTAR EN t VALORES ('2024-2-3', '2024-01-01 10:20', '9:05', VERDADERO, 3.14159, 'VERDE', 2)")
    assert filas(con, "SELECCIONAR * DE t") == [["2024-02-03", "2024-01-01 10:20:00", "09:05:00", 1,
                                                  Decimal("3.14"), "verde", 2.0]]
    assert error(con, "INSERTAR EN t (f) VALORES ('2024-02-30')").codigo == 1292
    assert error(con, "INSERTAR EN t (color) VALORES ('azul')").codigo == 1265
    assert error(con, "INSERTAR EN t (d) VALORES (123456)").codigo == 1264


# --- consultas ------------------------------------------------------------------

def test_seleccionar_basico(tienda):
    assert filas(tienda, "SELECCIONAR nombre DE clientes DONDE ciudad = 'madrid' ORDENAR POR nombre DESC") == \
        [["Marta Sánchez"], ["Ana García"]]
    assert filas(tienda, "SELECCIONAR CONTAR(*) DE clientes DONDE ciudad ES NULO") == [[1]]
    assert filas(tienda, "SELECCIONAR CONTAR(ciudad), CONTAR(DISTINTO ciudad) DE clientes") == [[5, 4]]
    assert filas(tienda, "SELECCIONAR nombre DE productos DONDE precio ENTRE 20 Y 30 ORDENAR POR 1") == \
        [["Balón de fútbol"], ["Libro de SQL"]]
    assert filas(tienda, "SELECCIONAR nombre DE clientes DONDE nombre PARECE '%ñez'") == [["Pablo Núñez"]]
    assert filas(tienda, "SELECCIONAR nombre DE clientes DONDE nombre PARECE '%nez'") == []
    assert filas(tienda, "SELECCIONAR nombre DE clientes DONDE nombre PARECE 'lucia%'") == [["Lucía Romero"]]
    assert filas(tienda, "SELECCIONAR id DE productos ORDENAR POR precio DESC LIMITE 2 DESPLAZAR 1") == [[3], [5]]
    assert filas(tienda, "SELECCIONAR id DE productos ORDENAR POR id LIMITE 1, 2") == [[2], [3]]
    assert filas(tienda, "SELECCIONAR DISTINTO ciudad DE clientes ORDENAR POR ciudad") == \
        [[None], ["Barcelona"], ["Madrid"], ["Sevilla"], ["Valencia"]]


def test_alias_y_nombres_de_columna(tienda):
    r = tienda.ejecutar("SELECCIONAR c.nombre, precio * 2 COMO doble, 1+1 DE productos c LIMITE 1")
    assert r.columnas == ["nombre", "doble", "1+1"]


def test_agrupar(tienda):
    r = filas(tienda, "SELECCIONAR ciudad, CONTAR(*) COMO n DE clientes DONDE ciudad NO ES NULO "
                      "AGRUPAR POR ciudad TENIENDO n > 1")
    assert r == [["Madrid", 2]]
    r = filas(tienda, "SELECCIONAR categoria_id, SUMAR(stock) DE productos AGRUPAR POR categoria_id")
    assert r[0] == [None, 12]
    assert filas(tienda, "SELECCIONAR GRUPO_CONCATENAR(nombre SEPARADOR '|') DE categorias") == \
        [["Informática|Hogar|Libros|Deportes"]]
    assert error(tienda, "SELECCIONAR * DE clientes DONDE CONTAR(*) > 1").codigo == 1111
    assert filas(tienda, "SELECCIONAR CONTAR(*), SUMAR(stock) DE productos DONDE id > 100") == [[0, None]]


def test_uniones(tienda):
    r = filas(tienda, "SELECCIONAR c.nombre, p.id DE clientes c UNIR IZQUIERDA pedidos p SOBRE p.cliente_id = c.id "
                      "DONDE p.id ES NULO")
    assert sorted(x[0] for x in r) == ["Jorge Ruiz", "Pablo Núñez"]
    r = filas(tienda, "SELECCIONAR CONTAR(*) DE clientes UNIR pedidos SOBRE pedidos.cliente_id = clientes.id")
    assert r == [[6]]
    r = filas(tienda, "SELECCIONAR CONTAR(*) DE categorias c UNIR DERECHA productos p SOBRE p.categoria_id = c.id")
    assert r == [[9]]
    r = filas(tienda, "SELECCIONAR CONTAR(*) DE categorias UNIR CRUZADA clientes")
    assert r == [[24]]
    r = filas(tienda, "SELECCIONAR CONTAR(*) DE categorias, clientes")
    assert r == [[24]]
    assert error(tienda, "SELECCIONAR id DE clientes UNIR pedidos SOBRE cliente_id = clientes.id").codigo == 1052


def test_subconsultas(tienda):
    assert filas(tienda, "SELECCIONAR nombre DE productos DONDE precio = (SELECCIONAR MAXIMO(precio) DE productos)") \
        == [["Portátil 14\""]]
    r = filas(tienda, "SELECCIONAR nombre DE clientes c DONDE EXISTE (SELECCIONAR 1 DE pedidos p "
                      "DONDE p.cliente_id = c.id Y p.estado = 'pendiente')")
    assert r == [["Marta Sánchez"]]
    r = filas(tienda, "SELECCIONAR nombre DE clientes c DONDE NO EXISTE (SELECCIONAR 1 DE pedidos p "
                      "DONDE p.cliente_id = c.id)")
    assert len(r) == 2
    r = filas(tienda, "SELECCIONAR t.ciudad, t.n DE (SELECCIONAR ciudad, CONTAR(*) COMO n DE clientes "
                      "AGRUPAR POR ciudad) COMO t DONDE t.n = 2")
    assert r == [["Madrid", 2]]
    assert error(tienda, "SELECCIONAR (SELECCIONAR id DE clientes)").codigo == 1242
    assert error(tienda, "SELECCIONAR * DE (SELECCIONAR 1)").codigo == 1248


def test_union(tienda):
    r = filas(tienda, "SELECCIONAR ciudad DE clientes UNION SELECCIONAR 'Madrid' ORDENAR POR ciudad")
    assert len(r) == 5
    r = filas(tienda, "SELECCIONAR 1 UNION TODO SELECCIONAR 1")
    assert r == [[1], [1]]
    assert error(tienda, "SELECCIONAR 1 UNION SELECCIONAR 1, 2").codigo == 1222


def test_expresiones_y_funciones(con):
    def v(expr):
        return filas(con, f"SELECCIONAR {expr}")[0][0]
    assert v("7/2") == Decimal("3.5000")
    assert v("1/0") is None
    assert v("-7 DIV 2") == -3
    assert v("-7 % 3") == -1
    assert v("2.5 * 2") == Decimal("5.0")
    assert v("NULO Y FALSO") == 0
    assert v("NULO O VERDADERO") == 1
    assert v("NO NULO") is None
    assert v("3 EN (1, NULO)") is None
    assert v("3 NO EN (1, 2)") == 1
    assert v("'10' + 5") == 15
    assert v("CASO 2 CUANDO 1 ENTONCES 'uno' CUANDO 2 ENTONCES 'dos' SINO 'otro' FIN") == "dos"
    assert v("CASO CUANDO 1 > 2 ENTONCES 'a' FIN") is None
    assert v("SUBCADENA('Hola mundo', 6)") == "mundo"
    assert v("SUBCADENA('Hola mundo', -5, 3)") == "mun"
    assert v("REEMPLAZAR('aXbX', 'X', '-')") == "a-b-"
    assert v("LONGITUD('ñandú')") == 5
    assert v("CONCATENAR_SEP('-', 'a', NULO, 'b')") == "a-b"
    assert v("CONCATENAR('a', NULO)") is None
    assert v("REDONDEAR(2.345, 2)") == Decimal("2.35")
    assert v("REDONDEAR(1234, -2)") == 1200
    assert v("TRUNCAR(2.349, 2)") == Decimal("2.34")
    assert v("TECHO(1.2)") == 2 and v("PISO(-1.2)") == -2
    assert v("SI(1 > 0, 'si', 'no')") == "si"
    assert v("SI_NULO(NULO, 'x')") == "x"
    assert v("COALESCER(NULO, NULO, 3)") == 3
    assert v("NULO_SI(1, 1)") is None
    assert v("AÑO('2024-05-06')") == 2024 and v("MES('2024-05-06')") == 5 and v("DIA('2024-05-06')") == 6
    assert v("NOMBRE_DIA('2024-05-06')") == "lunes"
    assert v("NOMBRE_MES('2024-05-06')") == "mayo"
    assert v("DIFERENCIA_DIAS('2024-03-01', '2024-02-01')") == 29
    assert v("SUMAR_DIAS('2024-02-28', 2)") == "2024-03-01"
    assert v("FORMATO_FECHA('2024-05-06 13:07:00', '%d/%m/%Y %H:%i')") == "06/05/2024 13:07"
    assert v("CONVERTIR('42' COMO ENTERO) + 1") == 43
    assert v("CONVERTIR(3.7 COMO ENTERO)") == 4
    assert v("RELLENAR_IZQ('7', 3, '0')") == "007"
    assert v("POSICION('mun', 'Hola mundo')") == 6
    assert v("VERSION()").endswith("AstroDB")
    assert v("'canción' = 'CANCION'") == 1
    assert v("'año' = 'ano'") == 0
    e = error(con, "SELECCIONAR COUNT(*)")
    assert e.codigo == 1305 and "CONTAR" in e.mensaje


def test_errores_de_sintaxis(con):
    e = error(con, "SELECT * FROM t")
    assert e.codigo == 1064 and "SELECCIONAR" in e.mensaje
    e = error(con, "SELECCIONAR * DE")
    assert e.codigo == 1064
    e = error(con, "CREAR TABLA t (a INT)")
    assert e.codigo == 1064 and "ENTERO" in e.mensaje
    assert error(con, "SELECCIONAR 'sin cerrar").codigo == 1064


def test_columna_desconocida(tienda):
    e = error(tienda, "SELECCIONAR nombres DE clientes")
    assert e.codigo == 1054 and "lista de campos" in e.mensaje
    e = error(tienda, "SELECCIONAR * DE clientes DONDE edad > 3")
    assert "cláusula DONDE" in e.mensaje


# --- actualizar y eliminar -----------------------------------------------------------

def test_actualizar(tienda):
    r = tienda.ejecutar("ACTUALIZAR productos ESTABLECER precio = precio * 1.10 DONDE categoria_id = 1")
    assert r.afectadas == 3 and "Filas coincidentes: 3" in r.info
    assert filas(tienda, "SELECCIONAR precio DE productos DONDE id = 1") == [[Decimal("878.90")]]
    r = tienda.ejecutar("ACTUALIZAR productos ESTABLECER stock = stock DONDE id = 1")
    assert r.afectadas == 0
    assert error(tienda, "ACTUALIZAR productos ESTABLECER precio = -1 DONDE id = 1").codigo == 4025
    assert error(tienda, "ACTUALIZAR clientes ESTABLECER email = 'ana@correo.es' DONDE id = 2").codigo == 1062
    # ESTABLECER se evalúa de izquierda a derecha, como en MariaDB
    tienda.ejecutar("ACTUALIZAR productos ESTABLECER stock = 5, precio = stock DONDE id = 2")
    assert filas(tienda, "SELECCIONAR stock, precio DE productos DONDE id = 2") == [[5, Decimal("5.00")]]


def test_eliminar(tienda):
    assert tienda.ejecutar("ELIMINAR DE productos DONDE stock = 0 Y id NO EN (SELECCIONAR producto_id DE lineas_pedido)").afectadas == 1
    assert tienda.ejecutar("ELIMINAR DE productos DONDE id = 9").afectadas == 1
    assert tienda.ejecutar("ELIMINAR DE productos DONDE id = 9").afectadas == 0
    assert tienda.ejecutar("ELIMINAR DE pedidos ORDENAR POR fecha DESC LIMITE 1").afectadas == 1
    assert filas(tienda, "SELECCIONAR MAXIMO(fecha) DE pedidos") == [["2024-06-15"]]


def test_claves_foraneas(tienda):
    # hija sin padre
    e = error(tienda, "INSERTAR EN pedidos (cliente_id, fecha) VALORES (99, '2024-01-01')")
    assert e.codigo == 1452
    # RESTRINGIR: hay productos de la categoría 1
    assert error(tienda, "ELIMINAR DE categorias DONDE id = 1").codigo == 1451
    assert error(tienda, "ACTUALIZAR categorias ESTABLECER id = 100 DONDE id = 1").codigo == 1451
    # CASCADA: al eliminar un cliente se van sus pedidos y sus líneas
    tienda.ejecutar("ELIMINAR DE clientes DONDE id = 1")
    assert filas(tienda, "SELECCIONAR CONTAR(*) DE pedidos DONDE cliente_id = 1") == [[0]]
    assert filas(tienda, "SELECCIONAR CONTAR(*) DE lineas_pedido DONDE pedido_id EN (1, 2)") == [[0]]
    assert error(tienda, "BORRAR TABLA clientes").codigo == 1451
    assert error(tienda, "VACIAR TABLA clientes").codigo == 1701


def test_fk_establecer_nulo_y_cascada_al_actualizar(con):
    con.ejecutar_todo("""
        CREAR TABLA padre (id ENTERO CLAVE PRIMARIA);
        CREAR TABLA hijo (id ENTERO CLAVE PRIMARIA, p ENTERO REFERENCIA padre (id) AL ELIMINAR ESTABLECER NULO AL ACTUALIZAR CASCADA);
        INSERTAR EN padre VALORES (1), (2);
        INSERTAR EN hijo VALORES (10, 1), (20, 2);
        ACTUALIZAR padre ESTABLECER id = 5 DONDE id = 2;
        ELIMINAR DE padre DONDE id = 1;
    """)
    assert filas(con, "SELECCIONAR * DE hijo") == [[10, None], [20, 5]]


def test_fk_autorreferencia(con):
    con.ejecutar_todo("""
        CREAR TABLA empleados (id ENTERO CLAVE PRIMARIA, nombre TEXTO, jefe_id ENTERO,
            CLAVE FORANEA (jefe_id) REFERENCIA empleados (id) AL ELIMINAR CASCADA);
        INSERTAR EN empleados VALORES (1, 'Jefa', NULO), (2, 'Ana', 1), (3, 'Luis', 2);
    """)
    r = filas(con, "SELECCIONAR e.nombre, j.nombre DE empleados e UNIR IZQUIERDA empleados j SOBRE j.id = e.jefe_id ORDENAR POR e.id")
    assert r == [["Jefa", None], ["Ana", "Jefa"], ["Luis", "Ana"]]
    con.ejecutar("ELIMINAR DE empleados DONDE id = 1")
    assert filas(con, "SELECCIONAR CONTAR(*) DE empleados") == [[0]]


# --- alterar, índices, vistas ------------------------------------------------------

def test_alterar_tabla(con):
    con.ejecutar_todo("""
        CREAR TABLA t (id ENTERO CLAVE PRIMARIA, n CADENA(10));
        INSERTAR EN t VALORES (1, 'a'), (2, 'b');
        ALTERAR TABLA t AGREGAR COLUMNA activo BOOLEANO NO NULO POR DEFECTO VERDADERO;
        ALTERAR TABLA t AGREGAR COLUMNA primera ENTERO PRIMERO;
        ALTERAR TABLA t RENOMBRAR COLUMNA n A nombre, MODIFICAR COLUMNA nombre CADENA(20) NO NULO;
    """)
    r = con.ejecutar("SELECCIONAR * DE t")
    assert r.columnas == ["primera", "id", "nombre", "activo"]
    assert r.filas == [[None, 1, "a", 1], [None, 2, "b", 1]]
    con.ejecutar("ALTERAR TABLA t BORRAR COLUMNA primera, RENOMBRAR A t2")
    assert filas(con, "SELECCIONAR * DE t2 DONDE id = 2") == [[2, "b", 1]]
    assert error(con, "ALTERAR TABLA t2 AGREGAR UNICO (activo)").codigo == 1062
    con.ejecutar("ALTERAR TABLA t2 AGREGAR RESTRICCION chk_id VERIFICAR (id < 100)")
    assert error(con, "INSERTAR EN t2 VALORES (100, 'x', 1)").codigo == 4025
    con.ejecutar("ALTERAR TABLA t2 BORRAR RESTRICCION chk_id")
    con.ejecutar("INSERTAR EN t2 VALORES (100, 'x', 1)")
    assert error(con, "ALTERAR TABLA t2 MODIFICAR COLUMNA nombre CADENA(0)").codigo == 1406


def test_indices(con):
    con.ejecutar_todo("CREAR TABLA t (a ENTERO, b ENTERO); CREAR UNICO INDICE ia SOBRE t (a); "
                      "CREAR INDICE ib SOBRE t (b);")
    assert [x[2] for x in filas(con, "MOSTRAR INDICES DE t")] == ["ia", "ib"]
    con.ejecutar("INSERTAR EN t VALORES (1, 1), (2, 1)")
    assert error(con, "INSERTAR EN t VALORES (1, 5)").codigo == 1062
    con.ejecutar("BORRAR INDICE ia SOBRE t")
    con.ejecutar("INSERTAR EN t VALORES (1, 5)")


def test_vistas(tienda):
    r = filas(tienda, "SELECCIONAR nombre, total_gastado DE resumen_clientes ORDENAR POR total_gastado DESC LIMITE 1")
    assert r == [["Ana García", Decimal("868.79")]]
    tienda.ejecutar("CREAR O REEMPLAZAR VISTA baratos COMO SELECCIONAR nombre DE productos DONDE precio < 20")
    assert len(filas(tienda, "SELECCIONAR * DE baratos")) == 3
    assert error(tienda, "INSERTAR EN baratos VALORES ('x')").codigo == 1288
    tienda.ejecutar("BORRAR VISTA baratos")
    assert error(tienda, "BORRAR VISTA baratos").codigo == 4092


# --- transacciones y persistencia --------------------------------------------------------

def test_transacciones(tmp_path):
    datos = str(tmp_path / "d")
    c = astrodb.conectar(datos=datos)
    c.ejecutar_todo("CREAR BASE DE DATOS b; USAR b; CREAR TABLA t (a ENTERO); INSERTAR EN t VALORES (1);")
    c.ejecutar_todo("INICIAR TRANSACCION; INSERTAR EN t VALORES (2); ELIMINAR DE t DONDE a = 1;")
    assert filas(c, "SELECCIONAR * DE t") == [[2]]
    # otra conexión (otro proceso) aún no ve los cambios en disco
    otra = astrodb.conectar(datos=datos, base_datos="b")
    assert filas(otra, "SELECCIONAR * DE t") == [[1]]
    c.ejecutar("REVERTIR")
    assert filas(c, "SELECCIONAR * DE t") == [[1]]
    c.ejecutar_todo("INICIAR TRANSACCION; INSERTAR EN t VALORES (3); CONFIRMAR;")
    otra = astrodb.conectar(datos=datos, base_datos="b")
    assert filas(otra, "SELECCIONAR * DE t") == [[1], [3]]


def test_persistencia(tmp_path):
    datos = str(tmp_path / "d")
    c = astrodb.conectar(datos=datos)
    c.ejecutar_todo("CREAR BASE DE DATOS b; USAR b; CREAR TABLA t (d DECIMAL(8,3), f FECHA);"
                    "INSERTAR EN t VALORES (1.5, '2024-01-01');")
    c2 = astrodb.conectar(datos=datos, base_datos="b")
    assert filas(c2, "SELECCIONAR * DE t") == [[Decimal("1.500"), "2024-01-01"]]


def test_parametros(con):
    con.ejecutar("CREAR TABLA t (n TEXTO)")
    malicioso = "x'); BORRAR TABLA t; --"
    con.ejecutar("INSERTAR EN t VALORES (?)", [malicioso])
    assert con.consultar("SELECCIONAR n DE t DONDE n = ?", [malicioso]) == [{"n": malicioso}]


def test_mostrar(tienda):
    assert filas(tienda, "MOSTRAR TABLAS PARECE 'p%'") == [["pedidos"], ["productos"]]
    ddl = filas(tienda, "MOSTRAR CREAR TABLA pedidos")[0][1]
    assert "AL ELIMINAR CASCADA" in ddl and "ENUMERADO('pendiente','enviado','entregado')" in ddl
    assert filas(tienda, "MOSTRAR COLUMNAS DE categorias")[1][0] == "nombre"
    assert "CREAR VISTA" in filas(tienda, "MOSTRAR CREAR VISTA resumen_clientes")[0][1]


def test_indice_unico_en_los_dos_ordenes(con):
    con.ejecutar("CREAR TABLA t (a ENTERO, b ENTERO)")
    con.ejecutar("CREAR INDICE UNICO ia SOBRE t (a)")
    con.ejecutar("CREAR UNICO INDICE ib SOBRE t (b)")
    con.ejecutar("INSERTAR EN t VALORES (1, 1)")
    assert error(con, "INSERTAR EN t VALORES (1, 2)").codigo == 1062
    assert error(con, "INSERTAR EN t VALORES (2, 1)").codigo == 1062
    assert astrodb.a_mariadb("CREAR INDICE UNICO ia SOBRE t (a)") == "CREATE UNIQUE INDEX ia ON t (a);"


def test_acciones_fk_no_accion_y_establecer_nulo(con):
    con.ejecutar("CREAR TABLA p (id ENTERO CLAVE PRIMARIA)")
    con.ejecutar("CREAR TABLA h (id ENTERO, p ENTERO, CLAVE FORANEA (p) REFERENCIA p (id) AL ELIMINAR NO ACCION)")
    con.ejecutar_todo("INSERTAR EN p VALORES (1); INSERTAR EN h VALORES (1, 1)")
    assert error(con, "ELIMINAR DE p").codigo == 1451
    # ESTABLECER NULO no tiene sentido sobre una columna NO NULO (MariaDB: errno 150)
    e = error(con, "CREAR TABLA h2 (p ENTERO NO NULO, CLAVE FORANEA (p) REFERENCIA p (id) AL ELIMINAR ESTABLECER NULO)")
    assert e.codigo == 1005
