"""Traductor: convierte el árbol de sintaxis otra vez en texto SQL.

* ``a_mariadb(texto)``  -> la misma sentencia escrita para MariaDB (inglés).
* ``renderizar(nodo, "es")`` -> AstroSQL (español) normalizado.

Como trabaja sobre el árbol de sintaxis (no sobre el texto), sabe distinguir
una palabra clave (FECHA como tipo de dato) de un nombre (una columna que se
llama ``fecha``).
"""

from decimal import Decimal

from . import sintaxis as S
from .analizador import analizar
from .tipos import TIPOS
from .valores import a_texto
from .vocabulario import FUNCIONES, RESERVADAS, RESERVADAS_MARIADB

# palabra clave canónica (español) -> inglés
_EN = {
    "SELECCIONAR": "SELECT", "DISTINTO": "DISTINCT", "DE": "FROM", "DONDE": "WHERE",
    "AGRUPAR POR": "GROUP BY", "TENIENDO": "HAVING", "ORDENAR POR": "ORDER BY", "DESC": "DESC",
    "LIMITE": "LIMIT", "DESPLAZAR": "OFFSET", "COMO": "AS", "SOBRE": "ON", "UNION": "UNION",
    "UNION TODO": "UNION ALL", "Y": "AND", "O": "OR", "NO": "NOT", "ES NULO": "IS NULL",
    "NO ES NULO": "IS NOT NULL", "EN": "IN", "NO EN": "NOT IN", "ENTRE": "BETWEEN",
    "NO ENTRE": "NOT BETWEEN", "PARECE": "LIKE", "NO PARECE": "NOT LIKE", "EXISTE": "EXISTS",
    "NO EXISTE": "NOT EXISTS", "CASO": "CASE", "CUANDO": "WHEN", "ENTONCES": "THEN",
    "SINO": "ELSE", "FIN": "END", "NULO": "NULL", "VERDADERO": "TRUE", "FALSO": "FALSE",
    "CONVERTIR": "CAST", "SEPARADOR": "SEPARATOR",
    "UNIR INTERNA": "INNER JOIN", "UNIR IZQUIERDA": "LEFT JOIN", "UNIR DERECHA": "RIGHT JOIN",
    "UNIR CRUZADA": "CROSS JOIN",
    "CREAR BASE DE DATOS": "CREATE DATABASE", "BORRAR BASE DE DATOS": "DROP DATABASE",
    "SI NO EXISTE": "IF NOT EXISTS", "SI EXISTE": "IF EXISTS", "USAR": "USE",
    "CREAR TABLA": "CREATE TABLE", "BORRAR TABLA": "DROP TABLE", "VACIAR TABLA": "TRUNCATE TABLE",
    "RENOMBRAR TABLA": "RENAME TABLE", "A": "TO", "ALTERAR TABLA": "ALTER TABLE",
    "NO NULO": "NOT NULL", "POR DEFECTO": "DEFAULT", "AUTO_INCREMENTO": "AUTO_INCREMENT",
    "CLAVE PRIMARIA": "PRIMARY KEY", "UNICO": "UNIQUE", "VERIFICAR": "CHECK",
    "REFERENCIA": "REFERENCES", "AL ELIMINAR": "ON DELETE", "AL ACTUALIZAR": "ON UPDATE",
    "CASCADA": "CASCADE", "RESTRINGIR": "RESTRICT", "ESTABLECER NULO": "SET NULL",
    "RESTRICCION": "CONSTRAINT", "CLAVE FORANEA": "FOREIGN KEY", "INDICE": "INDEX",
    "AGREGAR": "ADD", "AGREGAR COLUMNA": "ADD COLUMN", "BORRAR COLUMNA": "DROP COLUMN",
    "BORRAR CLAVE PRIMARIA": "DROP PRIMARY KEY", "BORRAR INDICE": "DROP INDEX",
    "BORRAR CLAVE FORANEA": "DROP FOREIGN KEY", "BORRAR RESTRICCION": "DROP CONSTRAINT",
    "MODIFICAR COLUMNA": "MODIFY COLUMN", "CAMBIAR COLUMNA": "CHANGE COLUMN",
    "RENOMBRAR COLUMNA": "RENAME COLUMN", "RENOMBRAR A": "RENAME TO", "PRIMERO": "FIRST",
    "DESPUES": "AFTER", "CREAR INDICE": "CREATE INDEX", "CREAR INDICE UNICO": "CREATE UNIQUE INDEX",
    "BORRAR INDICE SOBRE": "DROP INDEX", "CREAR VISTA": "CREATE VIEW",
    "CREAR O REEMPLAZAR VISTA": "CREATE OR REPLACE VIEW", "BORRAR VISTA": "DROP VIEW",
    "INSERTAR EN": "INSERT INTO", "INSERTAR IGNORAR EN": "INSERT IGNORE INTO",
    "VALORES": "VALUES", "ACTUALIZAR": "UPDATE", "ESTABLECER": "SET",
    "ELIMINAR DE": "DELETE FROM", "MOSTRAR BASES DE DATOS": "SHOW DATABASES",
    "MOSTRAR TABLAS": "SHOW TABLES", "MOSTRAR COLUMNAS DE": "SHOW COLUMNS FROM",
    "MOSTRAR INDICES DE": "SHOW INDEX FROM", "MOSTRAR CREAR TABLA": "SHOW CREATE TABLE",
    "MOSTRAR CREAR VISTA": "SHOW CREATE VIEW", "MOSTRAR CREAR BASE DE DATOS": "SHOW CREATE DATABASE",
    "DESCRIBIR": "DESCRIBE", "INICIAR TRANSACCION": "START TRANSACTION", "CONFIRMAR": "COMMIT",
    "REVERTIR": "ROLLBACK", "POR DEFECTO VALOR": "DEFAULT",
}

# Precedencia de operadores (mayor = se aplica antes)
_PREC = {"O": 1, "Y": 2, "NO": 3, "CMP": 4, "+": 5, "-": 5, "*": 6, "/": 6, "DIV": 6, "%": 6,
         "UNARIO": 7, "ATOMO": 8}
_OPS_EN = {"Y": "AND", "O": "OR", "DIV": "DIV"}


def a_mariadb(texto):
    """Traduce un texto AstroSQL (una o varias sentencias) al SQL de MariaDB."""
    return ";\n".join(renderizar(s, "en") for s in analizar(texto)) + ";"


def a_astrosql(texto):
    return ";\n".join(renderizar(s, "es") for s in analizar(texto)) + ";"


def renderizar(nodo, idioma="es"):
    return _Render(idioma).sentencia(nodo)


def renderizar_expresion(e, idioma="es"):
    return _Render(idioma).expr(e)


class _Render:
    def __init__(self, idioma):
        self.en = idioma == "en"

    # --- piezas -------------------------------------------------------------
    def k(self, palabra):
        return _EN[palabra] if self.en else palabra

    def ident(self, nombre):
        reservadas = RESERVADAS_MARIADB if self.en else RESERVADAS
        simple = (nombre and (nombre[0].isalpha() or nombre[0] == "_")
                  and all(c.isalnum() or c in "_$" for c in nombre))
        if simple and nombre.upper() not in reservadas and _norm(nombre) not in reservadas:
            return nombre
        return "`" + nombre.replace("`", "``") + "`"

    def nombre_cal(self, bd, n):
        return f"{self.ident(bd)}.{self.ident(n)}" if bd else self.ident(n)

    def lista_ids(self, cols):
        return "(" + ", ".join(self.ident(c) for c in cols) + ")"

    def tipo(self, t):
        return t.texto("en" if self.en else "es")

    # --- expresiones ----------------------------------------------------------
    def literal(self, v, texto=None):
        if v is None:
            return self.k("NULO")
        if texto in ("VERDADERO", "FALSO"):
            return self.k(texto)
        if isinstance(v, str):
            return "'" + v.replace("\\", "\\\\").replace("'", "''").replace("\n", "\\n") + "'"
        if isinstance(v, Decimal):
            return format(v, "f")
        return a_texto(v)

    def expr(self, e, padre=0):
        texto, prec = self._expr(e)
        return f"({texto})" if prec < padre else texto

    def _expr(self, e):
        t = type(e)
        if t is S.Literal:
            return self.literal(e.valor, e.texto), _PREC["ATOMO"]
        if t is S.Columna:
            partes = [p for p in (e.bd, e.tabla) if p] + [e.nombre]
            return ".".join(self.ident(p) for p in partes), _PREC["ATOMO"]
        if t is S.Estrella:
            return (f"{self.ident(e.tabla)}.*" if e.tabla else "*"), _PREC["ATOMO"]
        if t is S.Binaria:
            if e.op in ("Y", "O") or e.op in ("+", "-", "*", "/", "DIV", "%"):
                p = _PREC[e.op]
            else:
                p = _PREC["CMP"]
            op = _OPS_EN.get(e.op, e.op) if self.en else e.op
            return f"{self.expr(e.izq, p)} {op} {self.expr(e.der, p + 1)}", p
        if t is S.Unaria:
            if e.op == "NO":
                return f"{self.k('NO')} {self.expr(e.expr, _PREC['NO'])}", _PREC["NO"]
            return f"{e.op}{self.expr(e.expr, _PREC['UNARIO'])}", _PREC["UNARIO"]
        if t is S.EsNulo:
            p = _PREC["CMP"]
            return f"{self.expr(e.expr, p + 1)} {self.k('NO ES NULO' if e.negado else 'ES NULO')}", p
        if t is S.En:
            p = _PREC["CMP"]
            dentro = (self.consulta(e.consulta) if e.consulta is not None
                      else ", ".join(self.expr(v) for v in e.valores))
            return f"{self.expr(e.expr, p + 1)} {self.k('NO EN' if e.negado else 'EN')} ({dentro})", p
        if t is S.Entre:
            p = _PREC["CMP"]
            return (f"{self.expr(e.expr, p + 1)} {self.k('NO ENTRE' if e.negado else 'ENTRE')} "
                    f"{self.expr(e.bajo, p + 1)} {self.k('Y')} {self.expr(e.alto, p + 1)}"), p
        if t is S.Parece:
            p = _PREC["CMP"]
            return (f"{self.expr(e.expr, p + 1)} {self.k('NO PARECE' if e.negado else 'PARECE')} "
                    f"{self.expr(e.patron, p + 1)}"), p
        if t is S.Existe:
            return f"{self.k('NO EXISTE' if e.negado else 'EXISTE')} ({self.consulta(e.consulta)})", _PREC["ATOMO"]
        if t is S.Subconsulta:
            return f"({self.consulta(e.consulta)})", _PREC["ATOMO"]
        if t is S.Funcion:
            return self.funcion(e), _PREC["ATOMO"]
        if t is S.Convertir:
            return (f"{self.k('CONVERTIR')}({self.expr(e.expr)} {self.k('COMO')} "
                    f"{self.tipo_conversion(e.tipo)})"), _PREC["ATOMO"]
        if t is S.Caso:
            partes = [self.k("CASO")]
            if e.operando is not None:
                partes.append(self.expr(e.operando))
            for c, r in e.cuandos:
                partes += [self.k("CUANDO"), self.expr(c), self.k("ENTONCES"), self.expr(r)]
            if e.sino is not None:
                partes += [self.k("SINO"), self.expr(e.sino)]
            partes.append(self.k("FIN"))
            return " ".join(partes), _PREC["ATOMO"]
        raise ValueError(f"No sé traducir {t.__name__}")

    def tipo_conversion(self, tipo):
        if not self.en:
            return self.tipo(tipo)
        equivalencias = {"ENTERO": "SIGNED", "ENTERO_GRANDE": "SIGNED", "BOOLEANO": "SIGNED",
                         "CADENA": "CHAR", "TEXTO": "CHAR", "ENUMERADO": "CHAR", "FLOTANTE": "DOUBLE"}
        if tipo.nombre in equivalencias:
            base = equivalencias[tipo.nombre]
            if tipo.nombre == "CADENA" and tipo.params:
                return f"CHAR({tipo.params[0]})"
            return base
        return self.tipo(tipo)

    def funcion(self, f):
        if f.nombre == "$DEFECTO":
            return self.k("POR DEFECTO VALOR")
        if self.en:
            nombre = FUNCIONES.get(f.nombre, f.texto or f.nombre)
        else:
            nombre = f.nombre if f.nombre in FUNCIONES else (f.texto or f.nombre)
        args = ", ".join(self.expr(a) for a in f.args)
        if f.distinto:
            args = f"{self.k('DISTINTO')} {args}"
        if f.separador is not None:
            args += f" {self.k('SEPARADOR')} {self.literal(f.separador)}"
        return f"{nombre}({args})"

    # --- consultas ------------------------------------------------------------
    def consulta(self, q):
        if isinstance(q, S.Compuesta):
            partes = [self._parte_union(q.partes[0])]
            for todo, p in zip(q.todos, q.partes[1:]):
                partes.append(self.k("UNION TODO" if todo else "UNION"))
                partes.append(self._parte_union(p))
            texto = " ".join(partes)
            return texto + self.orden_limite(q.ordenar, q.limite, q.desplazar)
        return self.seleccionar(q)

    def _parte_union(self, p):
        if isinstance(p, S.Compuesta) or p.ordenar or p.limite is not None:
            return f"({self.consulta(p)})"
        return self.consulta(p)

    def seleccionar(self, s):
        partes = [self.k("SELECCIONAR")]
        if s.distinto:
            partes.append(self.k("DISTINTO"))
        cols = []
        for it in s.columnas:
            txt = self.expr(it.expr)
            if it.alias:
                txt += f" {self.k('COMO')} {self.ident(it.alias)}"
            cols.append(txt)
        partes.append(", ".join(cols))
        if s.desde is not None:
            partes += [self.k("DE"), self.fuente(s.desde)]
        if s.donde is not None:
            partes += [self.k("DONDE"), self.expr(s.donde)]
        if s.agrupar:
            partes += [self.k("AGRUPAR POR"), ", ".join(self.expr(g) for g in s.agrupar)]
        if s.teniendo is not None:
            partes += [self.k("TENIENDO"), self.expr(s.teniendo)]
        return " ".join(partes) + self.orden_limite(s.ordenar, s.limite, s.desplazar)

    def orden_limite(self, ordenar, limite, desplazar):
        txt = ""
        if ordenar:
            txt += f" {self.k('ORDENAR POR')} " + ", ".join(
                self.expr(o.expr) + (f" {self.k('DESC')}" if o.desc else "") for o in ordenar)
        if limite is not None:
            txt += f" {self.k('LIMITE')} {limite}"
            if desplazar is not None:
                txt += f" {self.k('DESPLAZAR')} {desplazar}"
        return txt

    def fuente(self, f):
        if isinstance(f, S.TablaRef):
            txt = self.nombre_cal(f.bd, f.nombre)
            return txt + (f" {self.k('COMO')} {self.ident(f.alias)}" if f.alias else "")
        if isinstance(f, S.DerivadaRef):
            txt = f"({self.consulta(f.consulta)})"
            return txt + (f" {self.k('COMO')} {self.ident(f.alias)}" if f.alias else "")
        if isinstance(f, S.Juntura):
            izq = self.fuente(f.izq)
            der = self.fuente(f.der)
            if isinstance(f.der, S.Juntura):
                der = f"({der})"
            if not f.explicita:
                return f"{izq}, {der}"
            txt = f"{izq} {self.k('UNIR ' + f.tipo)} {der}"
            if f.condicion is not None:
                txt += f" {self.k('SOBRE')} {self.expr(f.condicion)}"
            return txt
        raise ValueError(type(f).__name__)

    # --- sentencias -----------------------------------------------------------
    def sentencia(self, s):
        if isinstance(s, (S.Seleccionar, S.Compuesta)):
            return self.consulta(s)
        metodo = getattr(self, "s_" + type(s).__name__, None)
        if metodo is None:
            raise ValueError(f"No sé traducir {type(s).__name__}")
        return metodo(s)

    def s_CrearBaseDatos(self, s):
        sne = f" {self.k('SI NO EXISTE')}" if s.si_no_existe else ""
        return f"{self.k('CREAR BASE DE DATOS')}{sne} {self.ident(s.nombre)}"

    def s_BorrarBaseDatos(self, s):
        se = f" {self.k('SI EXISTE')}" if s.si_existe else ""
        return f"{self.k('BORRAR BASE DE DATOS')}{se} {self.ident(s.nombre)}"

    def s_Usar(self, s):
        return f"{self.k('USAR')} {self.ident(s.nombre)}"

    def def_columna(self, c):
        partes = [self.ident(c.nombre), self.tipo(c.tipo)]
        if c.nulo is False:
            partes.append(self.k("NO NULO"))
        elif c.nulo is True:
            partes.append(self.k("NULO"))
        if c.defecto is not None:
            partes += [self.k("POR DEFECTO"), self.expr(c.defecto)]
        if c.auto_incremento:
            partes.append(self.k("AUTO_INCREMENTO"))
        if c.clave_primaria:
            partes.append(self.k("CLAVE PRIMARIA"))
        if c.unico:
            partes.append(self.k("UNICO"))
        if c.verificar is not None:
            partes.append(f"{self.k('VERIFICAR')} ({self.expr(c.verificar)})")
        if c.referencia is not None:
            partes.append(self.referencia(c.referencia))
        return " ".join(partes)

    def referencia(self, r):
        txt = f"{self.k('REFERENCIA')} {self.ident(r.tabla)} {self.lista_ids(r.columnas)}"
        if r.al_eliminar:
            txt += f" {self.k('AL ELIMINAR')} {self.k(r.al_eliminar)}"
        if r.al_actualizar:
            txt += f" {self.k('AL ACTUALIZAR')} {self.k(r.al_actualizar)}"
        return txt

    def restriccion(self, r):
        pref = f"{self.k('RESTRICCION')} {self.ident(r.nombre)} " if getattr(r, "nombre", None) and \
            isinstance(r, (S.RForanea, S.RVerificar)) else ""
        if isinstance(r, S.RClavePrimaria):
            return f"{self.k('CLAVE PRIMARIA')} {self.lista_ids(r.columnas)}"
        if isinstance(r, S.RUnico):
            n = f" {self.ident(r.nombre)}" if r.nombre else ""
            return f"{self.k('UNICO')}{n} {self.lista_ids(r.columnas)}"
        if isinstance(r, S.RIndice):
            n = f" {self.ident(r.nombre)}" if r.nombre else ""
            return f"{self.k('INDICE')}{n} {self.lista_ids(r.columnas)}"
        if isinstance(r, S.RForanea):
            return (f"{pref}{self.k('CLAVE FORANEA')} {self.lista_ids(r.columnas)} "
                    f"{self.referencia(r.referencia)}")
        if isinstance(r, S.RVerificar):
            return f"{pref}{self.k('VERIFICAR')} ({self.expr(r.expr)})"
        raise ValueError(type(r).__name__)

    def s_CrearTabla(self, s):
        sne = f" {self.k('SI NO EXISTE')}" if s.si_no_existe else ""
        lineas = [self.def_columna(c) for c in s.columnas] + [self.restriccion(r) for r in s.restricciones]
        cuerpo = ",\n".join("  " + l for l in lineas)
        return f"{self.k('CREAR TABLA')}{sne} {self.nombre_cal(s.bd, s.nombre)} (\n{cuerpo}\n)"

    def s_BorrarTabla(self, s):
        se = f" {self.k('SI EXISTE')}" if s.si_existe else ""
        return f"{self.k('BORRAR TABLA')}{se} " + ", ".join(self.nombre_cal(b, n) for b, n in s.nombres)

    def s_VaciarTabla(self, s):
        return f"{self.k('VACIAR TABLA')} {self.nombre_cal(s.bd, s.nombre)}"

    def s_RenombrarTabla(self, s):
        pares = ", ".join(f"{self.nombre_cal(*v)} {self.k('A')} {self.nombre_cal(*n)}" for v, n in s.pares)
        return f"{self.k('RENOMBRAR TABLA')} {pares}"

    def posicion(self, p):
        if p is None:
            return ""
        if p == "PRIMERO":
            return f" {self.k('PRIMERO')}"
        return f" {self.k('DESPUES')} {self.ident(p[1])}"

    def accion(self, a):
        if isinstance(a, S.AAgregarColumna):
            return f"{self.k('AGREGAR COLUMNA')} {self.def_columna(a.columna)}{self.posicion(a.posicion)}"
        if isinstance(a, S.AAgregarRestriccion):
            return f"{self.k('AGREGAR')} {self.restriccion(a.restriccion)}"
        if isinstance(a, S.ABorrarColumna):
            return f"{self.k('BORRAR COLUMNA')} {self.ident(a.nombre)}"
        if isinstance(a, S.ABorrarClavePrimaria):
            return self.k("BORRAR CLAVE PRIMARIA")
        if isinstance(a, S.ABorrarIndice):
            return f"{self.k('BORRAR INDICE')} {self.ident(a.nombre)}"
        if isinstance(a, S.ABorrarForanea):
            return f"{self.k('BORRAR CLAVE FORANEA')} {self.ident(a.nombre)}"
        if isinstance(a, S.ABorrarRestriccion):
            return f"{self.k('BORRAR RESTRICCION')} {self.ident(a.nombre)}"
        if isinstance(a, S.AModificarColumna):
            return f"{self.k('MODIFICAR COLUMNA')} {self.def_columna(a.columna)}{self.posicion(a.posicion)}"
        if isinstance(a, S.ACambiarColumna):
            return (f"{self.k('CAMBIAR COLUMNA')} {self.ident(a.viejo)} {self.def_columna(a.columna)}"
                    f"{self.posicion(a.posicion)}")
        if isinstance(a, S.ARenombrarColumna):
            return f"{self.k('RENOMBRAR COLUMNA')} {self.ident(a.viejo)} {self.k('A')} {self.ident(a.nuevo)}"
        if isinstance(a, S.ARenombrarTabla):
            return f"{self.k('RENOMBRAR A')} {self.ident(a.nuevo)}"
        raise ValueError(type(a).__name__)

    def s_AlterarTabla(self, s):
        return (f"{self.k('ALTERAR TABLA')} {self.nombre_cal(s.bd, s.nombre)} "
                + ", ".join(self.accion(a) for a in s.acciones))

    def s_CrearIndice(self, s):
        cab = self.k("CREAR INDICE UNICO" if s.unico else "CREAR INDICE")
        return f"{cab} {self.ident(s.nombre)} {self.k('SOBRE')} {self.nombre_cal(s.bd, s.tabla)} {self.lista_ids(s.columnas)}"

    def s_BorrarIndice(self, s):
        if self.en:
            return f"DROP INDEX {self.ident(s.nombre)} ON {self.nombre_cal(s.bd, s.tabla)}"
        return f"BORRAR INDICE {self.ident(s.nombre)} SOBRE {self.nombre_cal(s.bd, s.tabla)}"

    def s_CrearVista(self, s):
        cab = self.k("CREAR O REEMPLAZAR VISTA" if s.o_reemplazar else "CREAR VISTA")
        return f"{cab} {self.nombre_cal(s.bd, s.nombre)} {self.k('COMO')} {self.consulta(s.consulta)}"

    def s_BorrarVista(self, s):
        se = f" {self.k('SI EXISTE')}" if s.si_existe else ""
        return f"{self.k('BORRAR VISTA')}{se} " + ", ".join(self.nombre_cal(b, n) for b, n in s.nombres)

    def s_Insertar(self, s):
        cab = self.k("INSERTAR IGNORAR EN" if s.ignorar else "INSERTAR EN")
        txt = f"{cab} {self.nombre_cal(s.bd, s.tabla)}"
        if s.columnas:
            txt += " " + self.lista_ids(s.columnas)
        if s.consulta is not None:
            return f"{txt} {self.consulta(s.consulta)}"
        filas = ", ".join("(" + ", ".join(self.expr(v) for v in f) + ")" for f in s.filas)
        return f"{txt} {self.k('VALORES')} {filas}"

    def s_Actualizar(self, s):
        txt = f"{self.k('ACTUALIZAR')} {self.nombre_cal(s.bd, s.tabla)}"
        if s.alias:
            txt += f" {self.ident(s.alias)}"
        asig = ", ".join(f"{self.expr(c)} = {self.expr(v)}" for c, v in s.asignaciones)
        txt += f" {self.k('ESTABLECER')} {asig}"
        if s.donde is not None:
            txt += f" {self.k('DONDE')} {self.expr(s.donde)}"
        return txt + self.orden_limite(s.ordenar, s.limite, None)

    def s_Eliminar(self, s):
        txt = f"{self.k('ELIMINAR DE')} {self.nombre_cal(s.bd, s.tabla)}"
        if s.donde is not None:
            txt += f" {self.k('DONDE')} {self.expr(s.donde)}"
        return txt + self.orden_limite(s.ordenar, s.limite, None)

    def s_Mostrar(self, s):
        q = s.que
        if q == "BASES":
            txt = self.k("MOSTRAR BASES DE DATOS")
        elif q == "TABLAS":
            txt = self.k("MOSTRAR TABLAS")
            if s.bd:
                txt += f" {self.k('DE')} {self.ident(s.bd)}"
        elif q == "COLUMNAS":
            txt = f"{self.k('MOSTRAR COLUMNAS DE')} {self.nombre_cal(s.bd, s.objeto)}"
        elif q == "INDICES":
            txt = f"{self.k('MOSTRAR INDICES DE')} {self.nombre_cal(s.bd, s.objeto)}"
        elif q == "CREAR_TABLA":
            txt = f"{self.k('MOSTRAR CREAR TABLA')} {self.nombre_cal(s.bd, s.objeto)}"
        elif q == "CREAR_VISTA":
            txt = f"{self.k('MOSTRAR CREAR VISTA')} {self.nombre_cal(s.bd, s.objeto)}"
        else:
            txt = f"{self.k('MOSTRAR CREAR BASE DE DATOS')} {self.ident(s.objeto)}"
        if s.patron is not None:
            txt += f" {self.k('PARECE')} {self.literal(s.patron)}"
        return txt

    def s_Describir(self, s):
        return f"{self.k('DESCRIBIR')} {self.nombre_cal(s.bd, s.tabla)}"

    def s_Transaccion(self, s):
        return self.k({"INICIAR": "INICIAR TRANSACCION", "CONFIRMAR": "CONFIRMAR",
                       "REVERTIR": "REVERTIR"}[s.accion])


def _norm(n):
    from .lexico import normalizar
    return normalizar(n)


def tabla_mariadb():
    """Tabla de equivalencias de tipos (para la ayuda del cliente)."""
    return dict(TIPOS)
