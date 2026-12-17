"""Árbol de sintaxis (AST): la representación interna de cada sentencia AstroSQL.

El analizador sintáctico (``analizador.py``) produce estos objetos y el motor
(``motor.py``) los ejecuta. El traductor (``traductor.py``) los vuelve a
convertir en texto, en español (AstroSQL) o en inglés (MariaDB).
"""

from dataclasses import dataclass, field
from typing import Any, List, Optional


class Nodo:
    pass


# ---------------------------------------------------------------------------
# Expresiones
# ---------------------------------------------------------------------------

@dataclass(eq=False)
class Literal(Nodo):
    valor: Any
    texto: Optional[str] = None      # 'VERDADERO' / 'FALSO' para recordar cómo se escribió


@dataclass(eq=False)
class Columna(Nodo):
    nombre: str
    tabla: Optional[str] = None
    bd: Optional[str] = None


@dataclass(eq=False)
class Estrella(Nodo):
    tabla: Optional[str] = None


@dataclass(eq=False)
class Binaria(Nodo):
    op: str          # + - * / DIV % = <> < > <= >= Y O
    izq: Any
    der: Any


@dataclass(eq=False)
class Unaria(Nodo):
    op: str          # - + NO
    expr: Any


@dataclass(eq=False)
class EsNulo(Nodo):
    expr: Any
    negado: bool = False


@dataclass(eq=False)
class En(Nodo):
    expr: Any
    valores: Optional[list] = None
    consulta: Any = None
    negado: bool = False


@dataclass(eq=False)
class Entre(Nodo):
    expr: Any
    bajo: Any
    alto: Any
    negado: bool = False


@dataclass(eq=False)
class Parece(Nodo):
    expr: Any
    patron: Any
    negado: bool = False


@dataclass(eq=False)
class Existe(Nodo):
    consulta: Any
    negado: bool = False


@dataclass(eq=False)
class Funcion(Nodo):
    nombre: str                       # normalizado (MAYUSCULAS, sin tildes)
    args: list = field(default_factory=list)
    distinto: bool = False
    separador: Optional[str] = None   # GRUPO_CONCATENAR(... SEPARADOR ', ')
    texto: Optional[str] = None       # cómo se escribió el nombre


@dataclass(eq=False)
class Caso(Nodo):
    operando: Any
    cuandos: list                     # [(condición, resultado), ...]
    sino: Any = None


@dataclass(eq=False)
class Convertir(Nodo):
    expr: Any
    tipo: Any                         # TipoDato


@dataclass(eq=False)
class Subconsulta(Nodo):
    consulta: Any


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------

@dataclass(eq=False)
class ItemSeleccion(Nodo):
    expr: Any
    alias: Optional[str] = None
    texto: Optional[str] = None       # texto original (nombre de la columna en el resultado)


@dataclass(eq=False)
class OrdenItem(Nodo):
    expr: Any
    desc: bool = False


@dataclass(eq=False)
class TablaRef(Nodo):
    nombre: str
    bd: Optional[str] = None
    alias: Optional[str] = None


@dataclass(eq=False)
class DerivadaRef(Nodo):
    consulta: Any
    alias: Optional[str] = None


@dataclass(eq=False)
class Juntura(Nodo):
    izq: Any
    der: Any
    tipo: str                         # INTERNA, IZQUIERDA, DERECHA, CRUZADA
    condicion: Any = None
    explicita: bool = True            # False si viene de "DE a, b"


@dataclass(eq=False)
class Seleccionar(Nodo):
    columnas: list
    distinto: bool = False
    desde: Any = None
    donde: Any = None
    agrupar: list = field(default_factory=list)
    teniendo: Any = None
    ordenar: list = field(default_factory=list)
    limite: Optional[int] = None
    desplazar: Optional[int] = None


@dataclass(eq=False)
class Compuesta(Nodo):
    partes: list
    todos: list                       # todos[i]: UNION TODO entre partes[i] y partes[i+1]
    ordenar: list = field(default_factory=list)
    limite: Optional[int] = None
    desplazar: Optional[int] = None


# ---------------------------------------------------------------------------
# Definición de datos (DDL)
# ---------------------------------------------------------------------------

@dataclass(eq=False)
class RefForanea(Nodo):
    tabla: str
    columnas: list
    al_eliminar: Optional[str] = None     # RESTRINGIR, CASCADA, ESTABLECER NULO
    al_actualizar: Optional[str] = None


@dataclass(eq=False)
class DefColumna(Nodo):
    nombre: str
    tipo: Any
    nulo: Optional[bool] = None           # True = NULO, False = NO NULO, None = sin indicar
    defecto: Any = None                   # expresión
    auto_incremento: bool = False
    clave_primaria: bool = False
    unico: bool = False
    verificar: Any = None
    referencia: Optional[RefForanea] = None


@dataclass(eq=False)
class RClavePrimaria(Nodo):
    columnas: list
    nombre: Optional[str] = None


@dataclass(eq=False)
class RUnico(Nodo):
    columnas: list
    nombre: Optional[str] = None


@dataclass(eq=False)
class RIndice(Nodo):
    columnas: list
    nombre: Optional[str] = None


@dataclass(eq=False)
class RForanea(Nodo):
    columnas: list
    referencia: RefForanea
    nombre: Optional[str] = None


@dataclass(eq=False)
class RVerificar(Nodo):
    expr: Any
    nombre: Optional[str] = None


@dataclass(eq=False)
class CrearBaseDatos(Nodo):
    nombre: str
    si_no_existe: bool = False


@dataclass(eq=False)
class BorrarBaseDatos(Nodo):
    nombre: str
    si_existe: bool = False


@dataclass(eq=False)
class Usar(Nodo):
    nombre: str


@dataclass(eq=False)
class CrearTabla(Nodo):
    nombre: str
    bd: Optional[str]
    columnas: list
    restricciones: list
    si_no_existe: bool = False


@dataclass(eq=False)
class BorrarTabla(Nodo):
    nombres: list                         # [(bd, nombre)]
    si_existe: bool = False


@dataclass(eq=False)
class VaciarTabla(Nodo):
    nombre: str
    bd: Optional[str] = None


@dataclass(eq=False)
class RenombrarTabla(Nodo):
    pares: list                           # [((bd, viejo), (bd, nuevo))]


@dataclass(eq=False)
class AlterarTabla(Nodo):
    nombre: str
    bd: Optional[str]
    acciones: list


@dataclass(eq=False)
class AAgregarColumna(Nodo):
    columna: DefColumna
    posicion: Any = None                  # None, 'PRIMERO' o ('DESPUES', col)


@dataclass(eq=False)
class AAgregarRestriccion(Nodo):
    restriccion: Any


@dataclass(eq=False)
class ABorrarColumna(Nodo):
    nombre: str


@dataclass(eq=False)
class ABorrarClavePrimaria(Nodo):
    pass


@dataclass(eq=False)
class ABorrarIndice(Nodo):
    nombre: str


@dataclass(eq=False)
class ABorrarForanea(Nodo):
    nombre: str


@dataclass(eq=False)
class ABorrarRestriccion(Nodo):
    nombre: str


@dataclass(eq=False)
class AModificarColumna(Nodo):
    columna: DefColumna
    posicion: Any = None


@dataclass(eq=False)
class ACambiarColumna(Nodo):
    viejo: str
    columna: DefColumna
    posicion: Any = None


@dataclass(eq=False)
class ARenombrarColumna(Nodo):
    viejo: str
    nuevo: str


@dataclass(eq=False)
class ARenombrarTabla(Nodo):
    nuevo: str


@dataclass(eq=False)
class CrearIndice(Nodo):
    nombre: str
    tabla: str
    bd: Optional[str]
    columnas: list
    unico: bool = False


@dataclass(eq=False)
class BorrarIndice(Nodo):
    nombre: str
    tabla: str
    bd: Optional[str] = None


@dataclass(eq=False)
class CrearVista(Nodo):
    nombre: str
    bd: Optional[str]
    consulta: Any
    o_reemplazar: bool = False
    texto_consulta: Optional[str] = None


@dataclass(eq=False)
class BorrarVista(Nodo):
    nombres: list
    si_existe: bool = False


# ---------------------------------------------------------------------------
# Manipulación de datos (DML) y otras
# ---------------------------------------------------------------------------

@dataclass(eq=False)
class Insertar(Nodo):
    tabla: str
    bd: Optional[str]
    columnas: Optional[list]
    filas: Optional[list] = None          # lista de listas de expresiones
    consulta: Any = None
    ignorar: bool = False


@dataclass(eq=False)
class Actualizar(Nodo):
    tabla: str
    bd: Optional[str]
    asignaciones: list                    # [(Columna, expr)]
    donde: Any = None
    ordenar: list = field(default_factory=list)
    limite: Optional[int] = None
    alias: Optional[str] = None


@dataclass(eq=False)
class Eliminar(Nodo):
    tabla: str
    bd: Optional[str]
    donde: Any = None
    ordenar: list = field(default_factory=list)
    limite: Optional[int] = None


@dataclass(eq=False)
class Mostrar(Nodo):
    que: str            # BASES, TABLAS, COLUMNAS, INDICES, CREAR_TABLA, CREAR_VISTA, CREAR_BD
    objeto: Optional[str] = None
    bd: Optional[str] = None
    patron: Optional[str] = None


@dataclass(eq=False)
class Describir(Nodo):
    tabla: str
    bd: Optional[str] = None


@dataclass(eq=False)
class Transaccion(Nodo):
    accion: str         # INICIAR, CONFIRMAR, REVERTIR


DDL = (CrearBaseDatos, BorrarBaseDatos, CrearTabla, BorrarTabla, VaciarTabla, RenombrarTabla,
       AlterarTabla, CrearIndice, BorrarIndice, CrearVista, BorrarVista)
DML = (Insertar, Actualizar, Eliminar)
