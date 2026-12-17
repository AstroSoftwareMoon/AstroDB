"""Errores de AstroDB.

Cada error lleva el mismo código numérico y el mismo estado SQL (SQLSTATE)
que usaría MariaDB para el mismo problema, así lo que aprendas aquí te sirve
para reconocer los errores de MariaDB/MySQL.
"""


class ErrorAstro(Exception):
    """Error devuelto por el motor: ``ERROR código (estado): mensaje``."""

    def __init__(self, codigo, estado, mensaje):
        super().__init__(f"ERROR {codigo} ({estado}): {mensaje}")
        self.codigo = codigo
        self.estado = estado
        self.mensaje = mensaje

    def a_dict(self):
        return {"codigo": self.codigo, "estado": self.estado, "mensaje": self.mensaje}

    @classmethod
    def desde_dict(cls, d):
        return cls(d["codigo"], d["estado"], d["mensaje"])


# ---------------------------------------------------------------------------
# Catálogo de errores (código MariaDB, estado SQL, mensaje en español)
# ---------------------------------------------------------------------------

def bd_ya_existe(n):
    return ErrorAstro(1007, "HY000", f"No se puede crear la base de datos '{n}'; la base de datos ya existe")


def bd_no_existe_al_borrar(n):
    return ErrorAstro(1008, "HY000", f"No se puede borrar la base de datos '{n}'; la base de datos no existe")


def bd_desconocida(n):
    return ErrorAstro(1049, "42000", f"Base de datos desconocida '{n}'")


def sin_bd():
    return ErrorAstro(1046, "3D000", "No se ha seleccionado ninguna base de datos")


def nombre_bd_incorrecto(n):
    return ErrorAstro(1102, "42000", f"Nombre de base de datos incorrecto '{n}'")


def nombre_tabla_incorrecto(n):
    return ErrorAstro(1103, "42000", f"Nombre de tabla incorrecto '{n}'")


def tabla_ya_existe(n):
    return ErrorAstro(1050, "42S01", f"La tabla '{n}' ya existe")


def tabla_desconocida(n):
    return ErrorAstro(1051, "42S02", f"Tabla desconocida '{n}'")


def tabla_no_existe(bd, n):
    return ErrorAstro(1146, "42S02", f"La tabla '{bd}.{n}' no existe")


def columna_desconocida(n, clausula):
    return ErrorAstro(1054, "42S22", f"Columna desconocida '{n}' en '{clausula}'")


def columna_ambigua(n, clausula):
    return ErrorAstro(1052, "23000", f"La columna '{n}' en {clausula} es ambigua")


def entrada_duplicada(valor, clave):
    return ErrorAstro(1062, "23000", f"Entrada duplicada '{valor}' para la clave '{clave}'")


def columna_no_nula(n):
    return ErrorAstro(1048, "23000", f"La columna '{n}' no puede ser nula")


def sin_valor_defecto(n):
    return ErrorAstro(1364, "HY000", f"El campo '{n}' no tiene un valor por defecto")


def conteo_columnas(fila):
    return ErrorAstro(1136, "21S01",
                      f"El número de columnas no coincide con el número de valores en la fila {fila}")


def datos_demasiado_largos(col, fila):
    return ErrorAstro(1406, "22001", f"Datos demasiado largos para la columna '{col}' en la fila {fila}")


def valor_incorrecto(tipo, valor, col, fila):
    return ErrorAstro(1366, "22007",
                      f"Valor {tipo} incorrecto: '{valor}' para la columna `{col}` en la fila {fila}")


def fecha_incorrecta(tipo, valor, col, fila):
    return ErrorAstro(1292, "22007",
                      f"Valor de {tipo} incorrecto: '{valor}' para la columna `{col}` en la fila {fila}")


def fuera_de_rango(col, fila):
    return ErrorAstro(1264, "22003", f"Valor fuera de rango para la columna '{col}' en la fila {fila}")


def datos_truncados(col, fila):
    return ErrorAstro(1265, "01000", f"Datos truncados para la columna '{col}' en la fila {fila}")


def sintaxis(cerca, linea, pista=None):
    msg = ("Tienes un error en tu sintaxis AstroSQL; consulta la wiki de AstroDB para ver "
           f"la sintaxis correcta cerca de '{cerca}' en la línea {linea}")
    if pista:
        msg += f" (Pista: {pista})"
    return ErrorAstro(1064, "42000", msg)


def funcion_no_existe(bd, n):
    return ErrorAstro(1305, "42000", f"La FUNCION {bd or 'astrodb'}.{n} no existe")


def argumentos_incorrectos(n):
    return ErrorAstro(1582, "42000", f"Número de parámetros incorrecto en la llamada a la función nativa '{n}'")


def uso_funcion_grupo():
    return ErrorAstro(1111, "HY000", "Uso no válido de una función de grupo")


def subconsulta_varias_filas():
    return ErrorAstro(1242, "21000", "La subconsulta devuelve más de 1 fila")


def operando_columnas(n):
    return ErrorAstro(1241, "21000", f"El operando debe contener {n} columna(s)")


def union_columnas():
    return ErrorAstro(1222, "21000",
                      "Las sentencias SELECCIONAR utilizadas tienen un número diferente de columnas")


def fk_padre(detalle):
    return ErrorAstro(1451, "23000",
                      "No se puede eliminar o actualizar una fila padre: falla una restricción "
                      f"de clave foránea ({detalle})")


def fk_hija(detalle):
    return ErrorAstro(1452, "23000",
                      "No se puede agregar o actualizar una fila hija: falla una restricción "
                      f"de clave foránea ({detalle})")


def fk_mal_formada(bd, t, motivo="La restricción de clave foránea está mal formada"):
    return ErrorAstro(1005, "HY000", f"No se puede crear la tabla `{bd}`.`{t}` (errno: 150 \"{motivo}\")")


def vaciar_referenciada(detalle):
    return ErrorAstro(1701, "42000",
                      f"No se puede vaciar una tabla referenciada en una restricción de clave foránea ({detalle})")


def verificar_fallida(nombre, bd, t):
    return ErrorAstro(4025, "23000", f"Restricción VERIFICAR `{nombre}` fallida para `{bd}`.`{t}`")


def columna_duplicada(n):
    return ErrorAstro(1060, "42S21", f"Nombre de columna duplicado '{n}'")


def clave_duplicada(n):
    return ErrorAstro(1061, "42000", f"Nombre de clave duplicado '{n}'")


def varias_claves_primarias():
    return ErrorAstro(1068, "42000", "Se ha definido más de una clave primaria")


def columna_clave_inexistente(n):
    return ErrorAstro(1072, "42000", f"La columna clave '{n}' no existe en la tabla")


def auto_incremento_incorrecto():
    return ErrorAstro(1075, "42000",
                      "Definición de tabla incorrecta; solo puede haber una columna automática "
                      "y debe estar definida como clave")


def defecto_invalido(n):
    return ErrorAstro(1067, "42000", f"Valor por defecto no válido para '{n}'")


def no_se_puede_borrar(n):
    return ErrorAstro(1091, "42000", f"No se puede BORRAR '{n}'; comprueba que la columna/clave exista")


def borrar_todas_columnas():
    return ErrorAstro(1090, "42000",
                      "No puedes borrar todas las columnas con ALTERAR TABLA; usa BORRAR TABLA en su lugar")


def tabla_derivada_sin_alias():
    return ErrorAstro(1248, "42000", "Toda tabla derivada debe tener su propio alias")


def no_actualizable(t, op):
    return ErrorAstro(1288, "HY000", f"La tabla destino {t} de {op} no es actualizable")


def no_es_tabla_base(bd, n):
    return ErrorAstro(1347, "HY000", f"'{bd}.{n}' no es del tipo 'TABLA BASE'")


def no_es_vista(bd, n):
    return ErrorAstro(1347, "HY000", f"'{bd}.{n}' no es del tipo 'VISTA'")


def vista_desconocida(n):
    return ErrorAstro(4092, "42S02", f"Vista desconocida: '{n}'")


def columna_especificada_dos_veces(n):
    return ErrorAstro(1110, "42000", f"La columna '{n}' se ha especificado dos veces")


def indice_desconocido(n, t):
    return ErrorAstro(1176, "42000", f"La clave '{n}' no existe en la tabla '{t}'")


def division_por_cero():
    return ErrorAstro(1365, "22012", "División por 0")


def transaccion(mensaje):
    return ErrorAstro(1399, "XAE07", mensaje)


def conexion(mensaje):
    return ErrorAstro(2002, "HY000", mensaje)


def general(mensaje):
    return ErrorAstro(1105, "HY000", mensaje)
