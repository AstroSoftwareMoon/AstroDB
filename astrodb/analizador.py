"""Analizador sintáctico (parser) de AstroSQL.

Recibe los tokens del analizador léxico y construye el árbol de sintaxis
(``sintaxis.py``) usando la técnica de *descenso recursivo*: hay una función
por cada regla de la gramática (sentencia, consulta, expresión, ...).
"""

from . import errores
from . import sintaxis as S
from .lexico import Token, tokenizar
from .tipos import TIPOS, SINONIMOS, TipoDato
from .valores import es_numero
from .vocabulario import RESERVADAS, pista_para

_COMPARACIONES = {"=": "=", "<>": "<>", "!=": "<>", "<": "<", ">": ">", "<=": "<=", ">=": ">="}
_ACCIONES_FK = ("CASCADA", "RESTRINGIR")


def analizar(texto):
    """Devuelve la lista de sentencias de ``texto``."""
    return Analizador(texto).sentencias()


def analizar_expresion(texto):
    a = Analizador(texto)
    e = a.expresion()
    if a.actual.tipo != Token.FIN:
        a.error()
    return e


class Analizador:
    def __init__(self, texto):
        self.texto = texto
        self.toks = tokenizar(texto)
        self.i = 0

    # ------------------------------------------------------------------
    # utilidades
    # ------------------------------------------------------------------
    @property
    def actual(self):
        return self.toks[self.i]

    def ver(self, n=0):
        return self.toks[min(self.i + n, len(self.toks) - 1)]

    def avanzar(self):
        t = self.toks[self.i]
        if self.i < len(self.toks) - 1:
            self.i += 1
        return t

    def es(self, *palabras, desde=0):
        for k, p in enumerate(palabras):
            t = self.ver(desde + k)
            if t.tipo != Token.PALABRA or t.clave != p:
                return False
        return True

    def acepta(self, *palabras):
        if self.es(*palabras):
            for _ in palabras:
                self.avanzar()
            return True
        return False

    def espera(self, *palabras):
        if not self.acepta(*palabras):
            self.error()

    def es_simbolo(self, s, desde=0):
        t = self.ver(desde)
        return t.tipo == Token.SIMBOLO and t.valor == s

    def acepta_simbolo(self, s):
        if self.es_simbolo(s):
            self.avanzar()
            return True
        return False

    def espera_simbolo(self, s):
        if not self.acepta_simbolo(s):
            self.error()

    def error(self, tok=None):
        tok = tok or self.actual
        cerca = self.texto[tok.pos:tok.pos + 80] if tok.tipo != Token.FIN else ""
        pista = pista_para(tok.clave) if tok.tipo == Token.PALABRA else None
        if not pista and tok.tipo == Token.PALABRA and tok.clave in RESERVADAS:
            pista = (f"'{tok.valor}' es una palabra reservada; si es un nombre escríbelo "
                     f"entre acentos graves: `{tok.valor}`")
        raise errores.sintaxis(cerca, tok.linea, pista)

    def texto_desde(self, inicio_tok):
        fin = self.toks[self.i - 1].fin if self.i > 0 else inicio_tok.pos
        return self.texto[inicio_tok.pos:fin]

    def es_identificador(self, desde=0):
        t = self.ver(desde)
        return t.tipo == Token.IDENT or (t.tipo == Token.PALABRA and t.clave not in RESERVADAS)

    def identificador(self):
        t = self.actual
        if self.es_identificador():
            self.avanzar()
            return t.valor
        self.error()

    def nombre_calificado(self):
        """``tabla`` o ``bd.tabla`` -> (bd, nombre)"""
        n = self.identificador()
        if self.acepta_simbolo("."):
            return n, self.identificador()
        return None, n

    def lista_identificadores(self):
        self.espera_simbolo("(")
        cols = [self.identificador()]
        while self.acepta_simbolo(","):
            cols.append(self.identificador())
        self.espera_simbolo(")")
        return cols

    def entero(self):
        t = self.actual
        if t.tipo == Token.NUMERO and isinstance(t.valor, int):
            self.avanzar()
            return t.valor
        self.error()

    def cadena(self):
        t = self.actual
        if t.tipo == Token.CADENA:
            self.avanzar()
            return t.valor
        self.error()

    # ------------------------------------------------------------------
    # sentencias
    # ------------------------------------------------------------------
    def sentencias(self):
        res = []
        while True:
            while self.acepta_simbolo(";"):
                pass
            if self.actual.tipo == Token.FIN:
                break
            res.append(self.sentencia())
            if not self.acepta_simbolo(";") and self.actual.tipo != Token.FIN:
                self.error()
        return res

    def sentencia(self):
        t = self.actual
        if t.tipo == Token.SIMBOLO and t.valor == "(":
            return self.consulta()
        if t.tipo != Token.PALABRA:
            self.error()
        k = t.clave
        if k == "SELECCIONAR":
            return self.consulta()
        if k == "CREAR":
            return self.crear()
        if k == "BORRAR":
            return self.borrar()
        if k == "INSERTAR":
            return self.insertar()
        if k == "ACTUALIZAR":
            return self.actualizar()
        if k == "ELIMINAR":
            return self.eliminar()
        if k == "ALTERAR":
            return self.alterar()
        if k == "USAR":
            self.avanzar()
            return S.Usar(self.identificador())
        if k == "MOSTRAR":
            return self.mostrar()
        if k in ("DESCRIBIR", "DESC"):
            self.avanzar()
            bd, n = self.nombre_calificado()
            return S.Describir(n, bd)
        if k == "VACIAR":
            self.avanzar()
            self.acepta("TABLA")
            bd, n = self.nombre_calificado()
            return S.VaciarTabla(n, bd)
        if k == "RENOMBRAR":
            self.avanzar()
            self.espera("TABLA")
            pares = []
            while True:
                viejo = self.nombre_calificado()
                self.espera("A")
                nuevo = self.nombre_calificado()
                pares.append((viejo, nuevo))
                if not self.acepta_simbolo(","):
                    break
            return S.RenombrarTabla(pares)
        if k == "INICIAR":
            self.avanzar()
            self.espera("TRANSACCION")
            return S.Transaccion("INICIAR")
        if k == "CONFIRMAR":
            self.avanzar()
            return S.Transaccion("CONFIRMAR")
        if k in ("REVERTIR", "DESHACER"):
            self.avanzar()
            return S.Transaccion("REVERTIR")
        self.error()

    # --- CREAR -------------------------------------------------------
    def si_no_existe(self):
        return self.acepta("SI", "NO", "EXISTE")

    def si_existe(self):
        return self.acepta("SI", "EXISTE")

    def crear(self):
        self.espera("CREAR")
        if self.acepta("BASE", "DE", "DATOS") or self.acepta("ESQUEMA"):
            sne = self.si_no_existe()
            return S.CrearBaseDatos(self.identificador(), sne)
        if self.acepta("TABLA"):
            return self.crear_tabla()
        unico = self.acepta("UNICO")
        if self.acepta("INDICE"):
            unico = self.acepta("UNICO") or unico  # CREAR INDICE UNICO ... (orden natural en español)
            nombre = self.identificador()
            self.espera("SOBRE")
            bd, tabla = self.nombre_calificado()
            return S.CrearIndice(nombre, tabla, bd, self.lista_identificadores(), unico)
        if unico:
            self.error()
        o_reemplazar = self.acepta("O", "REEMPLAZAR")
        if self.acepta("VISTA"):
            bd, nombre = self.nombre_calificado()
            self.espera("COMO")
            inicio = self.actual
            consulta = self.consulta()
            return S.CrearVista(nombre, bd, consulta, o_reemplazar, self.texto_desde(inicio))
        self.error()

    def crear_tabla(self):
        sne = self.si_no_existe()
        bd, nombre = self.nombre_calificado()
        self.espera_simbolo("(")
        columnas, restricciones = [], []
        while True:
            r = self.restriccion_tabla()
            if r is not None:
                restricciones.append(r)
            else:
                columnas.append(self.def_columna())
            if not self.acepta_simbolo(","):
                break
        self.espera_simbolo(")")
        return S.CrearTabla(nombre, bd, columnas, restricciones, sne)

    def restriccion_tabla(self):
        """Intenta leer una restricción de tabla; devuelve None si lo que sigue es una columna."""
        nombre = None
        siguiente = self.ver(1)
        if siguiente.tipo == Token.PALABRA and (siguiente.clave in TIPOS or siguiente.clave in SINONIMOS):
            return None  # p. ej. "clave CADENA(50)" es una columna llamada clave
        if self.es("RESTRICCION"):
            self.avanzar()
            if not (self.es("CLAVE") or self.es("UNICO") or self.es("VERIFICAR")):
                nombre = self.identificador()
            r = self.restriccion_tabla()
            if r is None:
                self.error()
            if nombre and getattr(r, "nombre", None) is None:
                r.nombre = nombre
            return r
        if self.es("CLAVE", "PRIMARIA"):
            self.avanzar()
            self.avanzar()
            return S.RClavePrimaria(self.lista_identificadores())
        if self.es("CLAVE", "FORANEA"):
            self.avanzar()
            self.avanzar()
            if not self.es_simbolo("("):
                nombre = self.identificador()
            cols = self.lista_identificadores()
            return S.RForanea(cols, self.referencia(), nombre)
        if self.es("UNICO") and (self.es_simbolo("(", 1) or self.es_simbolo("(", 2)
                                 or self.es("CLAVE", desde=1) or self.es("INDICE", desde=1)):
            self.avanzar()
            if not self.acepta("CLAVE"):
                self.acepta("INDICE")
            if not self.es_simbolo("("):
                nombre = self.identificador()
            return S.RUnico(self.lista_identificadores(), nombre)
        if (self.es("INDICE") or self.es("CLAVE")) and (self.es_simbolo("(", 1) or self.es_simbolo("(", 2)):
            self.avanzar()
            if not self.es_simbolo("("):
                nombre = self.identificador()
            return S.RIndice(self.lista_identificadores(), nombre)
        if self.es("VERIFICAR") and self.es_simbolo("(", 1):
            self.avanzar()
            self.espera_simbolo("(")
            e = self.expresion()
            self.espera_simbolo(")")
            return S.RVerificar(e)
        return None

    def referencia(self):
        self.espera("REFERENCIA")
        tabla = self.identificador()
        cols = self.lista_identificadores()
        ref = S.RefForanea(tabla, cols)
        while self.es("AL"):
            self.avanzar()
            if self.acepta("ELIMINAR"):
                ref.al_eliminar = self.accion_fk()
            elif self.acepta("ACTUALIZAR"):
                ref.al_actualizar = self.accion_fk()
            else:
                self.error()
        return ref

    def accion_fk(self):
        for a in _ACCIONES_FK:
            if self.acepta(a):
                return a
        if self.acepta("ESTABLECER", "NULO"):
            return "ESTABLECER NULO"
        if self.acepta("SIN", "ACCION") or self.acepta("NO", "ACCION"):
            return "RESTRINGIR"
        self.error()

    def tipo_dato(self):
        t = self.actual
        if t.tipo != Token.PALABRA:
            self.error()
        nombre = SINONIMOS.get(t.clave, t.clave)
        if nombre not in TIPOS:
            pista = pista_para(t.clave)
            raise errores.sintaxis(self.texto[t.pos:t.pos + 80], t.linea,
                                   pista or f"'{t.valor}' no es un tipo de dato de AstroDB "
                                          f"(usa {', '.join(TIPOS)})")
        self.avanzar()
        params = []
        if self.acepta_simbolo("("):
            if nombre == "ENUMERADO":
                params.append(self.cadena())
                while self.acepta_simbolo(","):
                    params.append(self.cadena())
            else:
                params.append(self.entero())
                while self.acepta_simbolo(","):
                    params.append(self.entero())
            self.espera_simbolo(")")
        if nombre == "ENUMERADO" and not params:
            self.error()
        # MariaDB ignora el "ancho de visualización" de los enteros: INT(11) es INT
        if nombre in ("ENTERO", "ENTERO_GRANDE", "BOOLEANO", "FLOTANTE", "DOBLE"):
            params = []
        if nombre == "CADENA" and not params:
            params = [255]
        return TipoDato(nombre, params)

    def def_columna(self):
        col = S.DefColumna(self.identificador(), self.tipo_dato())
        while True:
            if self.acepta("NO", "NULO"):
                col.nulo = False
            elif self.acepta("NULO"):
                col.nulo = True
            elif self.acepta("POR", "DEFECTO"):
                col.defecto = self.expresion_primaria_defecto()
            elif self.acepta("AUTO_INCREMENTO"):
                col.auto_incremento = True
            elif self.acepta("CLAVE", "PRIMARIA") or self.acepta("PRIMARIA", "CLAVE"):
                col.clave_primaria = True
            elif self.acepta("UNICO"):
                self.acepta("CLAVE")
                col.unico = True
            elif self.es("VERIFICAR"):
                self.avanzar()
                self.espera_simbolo("(")
                col.verificar = self.expresion()
                self.espera_simbolo(")")
            elif self.es("REFERENCIA"):
                col.referencia = self.referencia()
            else:
                break
        return col

    def expresion_primaria_defecto(self):
        # POR DEFECTO acepta un literal, un número negativo o una expresión entre paréntesis/función
        return self.unaria()

    # --- BORRAR ------------------------------------------------------
    def borrar(self):
        self.espera("BORRAR")
        if self.acepta("BASE", "DE", "DATOS") or self.acepta("ESQUEMA"):
            se = self.si_existe()
            return S.BorrarBaseDatos(self.identificador(), se)
        if self.acepta("TABLA"):
            se = self.si_existe()
            nombres = [self.nombre_calificado()]
            while self.acepta_simbolo(","):
                nombres.append(self.nombre_calificado())
            return S.BorrarTabla(nombres, se)
        if self.acepta("INDICE"):
            nombre = self.identificador()
            self.espera("SOBRE")
            bd, tabla = self.nombre_calificado()
            return S.BorrarIndice(nombre, tabla, bd)
        if self.acepta("VISTA"):
            se = self.si_existe()
            nombres = [self.nombre_calificado()]
            while self.acepta_simbolo(","):
                nombres.append(self.nombre_calificado())
            return S.BorrarVista(nombres, se)
        self.error()

    # --- ALTERAR -----------------------------------------------------
    def alterar(self):
        self.espera("ALTERAR")
        self.espera("TABLA")
        bd, nombre = self.nombre_calificado()
        acciones = [self.accion_alterar()]
        while self.acepta_simbolo(","):
            acciones.append(self.accion_alterar())
        return S.AlterarTabla(nombre, bd, acciones)

    def posicion(self):
        if self.acepta("PRIMERO"):
            return "PRIMERO"
        if self.acepta("DESPUES"):
            return ("DESPUES", self.identificador())
        return None

    def accion_alterar(self):
        if self.acepta("AGREGAR"):
            r = self.restriccion_tabla()
            if r is not None:
                return S.AAgregarRestriccion(r)
            self.acepta("COLUMNA")
            col = self.def_columna()
            return S.AAgregarColumna(col, self.posicion())
        if self.acepta("BORRAR"):
            if self.acepta("CLAVE", "PRIMARIA"):
                return S.ABorrarClavePrimaria()
            if self.acepta("CLAVE", "FORANEA"):
                return S.ABorrarForanea(self.identificador())
            if self.acepta("INDICE") or self.acepta("CLAVE"):
                return S.ABorrarIndice(self.identificador())
            if self.acepta("RESTRICCION") or self.acepta("VERIFICAR"):
                return S.ABorrarRestriccion(self.identificador())
            self.acepta("COLUMNA")
            return S.ABorrarColumna(self.identificador())
        if self.acepta("MODIFICAR"):
            self.acepta("COLUMNA")
            col = self.def_columna()
            return S.AModificarColumna(col, self.posicion())
        if self.acepta("CAMBIAR"):
            self.acepta("COLUMNA")
            viejo = self.identificador()
            col = self.def_columna()
            return S.ACambiarColumna(viejo, col, self.posicion())
        if self.acepta("RENOMBRAR"):
            if self.acepta("COLUMNA"):
                viejo = self.identificador()
                self.espera("A")
                return S.ARenombrarColumna(viejo, self.identificador())
            if not self.acepta("A"):
                self.acepta("COMO")
            return S.ARenombrarTabla(self.identificador())
        self.error()

    # --- INSERTAR / ACTUALIZAR / ELIMINAR -----------------------------
    def insertar(self):
        self.espera("INSERTAR")
        ignorar = self.acepta("IGNORAR")
        self.espera("EN")
        bd, tabla = self.nombre_calificado()
        columnas = None
        if self.es_simbolo("(") and not self.es("SELECCIONAR", desde=1):
            columnas = self.lista_identificadores()
        if self.acepta("VALORES") or self.acepta("VALOR"):
            filas = [self.fila_valores()]
            while self.acepta_simbolo(","):
                filas.append(self.fila_valores())
            return S.Insertar(tabla, bd, columnas, filas=filas, ignorar=ignorar)
        if self.es("SELECCIONAR") or self.es_simbolo("("):
            return S.Insertar(tabla, bd, columnas, consulta=self.consulta(), ignorar=ignorar)
        self.error()

    def fila_valores(self):
        self.espera_simbolo("(")
        if self.acepta_simbolo(")"):
            return []
        vals = [self.valor_insercion()]
        while self.acepta_simbolo(","):
            vals.append(self.valor_insercion())
        self.espera_simbolo(")")
        return vals

    def valor_insercion(self):
        if self.acepta("POR", "DEFECTO") or self.acepta("DEFECTO"):
            return S.Funcion("$DEFECTO")
        return self.expresion()

    def actualizar(self):
        self.espera("ACTUALIZAR")
        bd, tabla = self.nombre_calificado()
        alias = None
        if self.acepta("COMO"):
            alias = self.identificador()
        elif self.es_identificador():
            alias = self.identificador()
        self.espera("ESTABLECER")
        asignaciones = [self.asignacion()]
        while self.acepta_simbolo(","):
            asignaciones.append(self.asignacion())
        s = S.Actualizar(tabla, bd, asignaciones, alias=alias)
        if self.acepta("DONDE"):
            s.donde = self.expresion()
        if self.acepta("ORDENAR"):
            self.espera("POR")
            s.ordenar = self.lista_orden()
        if self.acepta("LIMITE"):
            s.limite = self.entero()
        return s

    def asignacion(self):
        col = self.referencia_columna()
        self.espera_simbolo("=")
        if self.acepta("POR", "DEFECTO") or self.acepta("DEFECTO"):
            return col, S.Funcion("$DEFECTO")
        return col, self.expresion()

    def referencia_columna(self):
        partes = [self.identificador()]
        while self.acepta_simbolo("."):
            partes.append(self.identificador())
        if len(partes) == 1:
            return S.Columna(partes[0])
        if len(partes) == 2:
            return S.Columna(partes[1], partes[0])
        return S.Columna(partes[2], partes[1], partes[0])

    def eliminar(self):
        self.espera("ELIMINAR")
        self.espera("DE")
        bd, tabla = self.nombre_calificado()
        s = S.Eliminar(tabla, bd)
        if self.acepta("DONDE"):
            s.donde = self.expresion()
        if self.acepta("ORDENAR"):
            self.espera("POR")
            s.ordenar = self.lista_orden()
        if self.acepta("LIMITE"):
            s.limite = self.entero()
        return s

    # --- MOSTRAR -----------------------------------------------------
    def mostrar(self):
        self.espera("MOSTRAR")
        if self.acepta("BASES", "DE", "DATOS") or self.acepta("ESQUEMAS"):
            return S.Mostrar("BASES", patron=self.patron_opcional())
        self.acepta("COMPLETAS")
        if self.acepta("TABLAS"):
            bd = None
            if self.acepta("DE") or self.acepta("EN"):
                bd = self.identificador()
            return S.Mostrar("TABLAS", bd=bd, patron=self.patron_opcional())
        if self.acepta("COLUMNAS") or self.acepta("CAMPOS"):
            if not self.acepta("DE"):
                self.espera("EN")
            bd, t = self.nombre_calificado()
            if self.acepta("DE") or self.acepta("EN"):
                bd = self.identificador()
            return S.Mostrar("COLUMNAS", t, bd)
        if self.acepta("INDICES") or self.acepta("INDICE") or self.acepta("CLAVES"):
            if not self.acepta("DE"):
                self.espera("EN")
            bd, t = self.nombre_calificado()
            return S.Mostrar("INDICES", t, bd)
        if self.acepta("CREAR"):
            if self.acepta("TABLA"):
                bd, t = self.nombre_calificado()
                return S.Mostrar("CREAR_TABLA", t, bd)
            if self.acepta("VISTA"):
                bd, t = self.nombre_calificado()
                return S.Mostrar("CREAR_VISTA", t, bd)
            if self.acepta("BASE", "DE", "DATOS") or self.acepta("ESQUEMA"):
                return S.Mostrar("CREAR_BD", self.identificador())
        self.error()

    def patron_opcional(self):
        if self.acepta("PARECE"):
            return self.cadena()
        return None

    # ------------------------------------------------------------------
    # consultas
    # ------------------------------------------------------------------
    def consulta(self):
        """SELECCIONAR ... [UNION [TODO] SELECCIONAR ...] [ORDENAR POR ...] [LIMITE ...]"""
        partes = [self.consulta_simple()]
        todos = []
        while self.acepta("UNION"):
            if self.acepta("TODO"):
                todos.append(True)
            else:
                self.acepta("DISTINTO")
                todos.append(False)
            partes.append(self.consulta_simple())
        ordenar, limite, desplazar = self.orden_y_limite()
        if len(partes) == 1:
            q = partes[0]
            if ordenar or limite is not None:
                if q.ordenar or q.limite is not None:
                    q = S.Compuesta([q], [], ordenar, limite, desplazar)
                else:
                    q.ordenar, q.limite, q.desplazar = ordenar, limite, desplazar
            return q
        return S.Compuesta(partes, todos, ordenar, limite, desplazar)

    def orden_y_limite(self):
        ordenar, limite, desplazar = [], None, None
        if self.acepta("ORDENAR"):
            self.espera("POR")
            ordenar = self.lista_orden()
        if self.acepta("LIMITE"):
            limite = self.entero()
            if self.acepta_simbolo(","):
                desplazar, limite = limite, self.entero()
            elif self.acepta("DESPLAZAR"):
                desplazar = self.entero()
        return ordenar, limite, desplazar

    def lista_orden(self):
        items = [self.item_orden()]
        while self.acepta_simbolo(","):
            items.append(self.item_orden())
        return items

    def item_orden(self):
        e = self.expresion()
        desc = False
        if self.acepta("DESC") or self.acepta("DESCENDENTE"):
            desc = True
        elif self.acepta("ASC") or self.acepta("ASCENDENTE"):
            pass
        return S.OrdenItem(e, desc)

    def consulta_simple(self):
        if self.acepta_simbolo("("):
            q = self.consulta()
            self.espera_simbolo(")")
            return q
        self.espera("SELECCIONAR")
        distinto = False
        if self.acepta("DISTINTO"):
            distinto = True
        else:
            self.acepta("TODO")
        cols = [self.item_seleccion()]
        while self.acepta_simbolo(","):
            cols.append(self.item_seleccion())
        s = S.Seleccionar(cols, distinto)
        if self.acepta("DE"):
            s.desde = self.fuentes()
        if self.acepta("DONDE"):
            s.donde = self.expresion()
        if self.acepta("AGRUPAR"):
            self.espera("POR")
            s.agrupar = [self.expresion()]
            while self.acepta_simbolo(","):
                s.agrupar.append(self.expresion())
        if self.acepta("TENIENDO"):
            s.teniendo = self.expresion()
        return s

    def item_seleccion(self):
        if self.acepta_simbolo("*"):
            return S.ItemSeleccion(S.Estrella(), texto="*")
        if self.es_identificador() and self.es_simbolo(".", 1) and self.es_simbolo("*", 2):
            t = self.identificador()
            self.avanzar()
            self.avanzar()
            return S.ItemSeleccion(S.Estrella(t), texto=f"{t}.*")
        inicio = self.actual
        e = self.expresion()
        texto = self.texto_desde(inicio)
        alias = self.alias_opcional()
        return S.ItemSeleccion(e, alias, texto)

    def alias_opcional(self):
        if self.acepta("COMO"):
            if self.actual.tipo == Token.CADENA:
                return self.cadena()
            return self.identificador()
        if self.actual.tipo == Token.CADENA:
            return self.cadena()
        if self.es_identificador():
            return self.identificador()
        return None

    def fuentes(self):
        f = self.fuente_unida()
        while self.acepta_simbolo(","):
            f = S.Juntura(f, self.fuente_unida(), "CRUZADA", explicita=False)
        return f

    def fuente_unida(self):
        f = self.fuente_primaria()
        while True:
            if self.es("UNIR"):
                self.avanzar()
                tipo = "INTERNA"
                for t in ("INTERNA", "IZQUIERDA", "DERECHA", "CRUZADA"):
                    if self.acepta(t):
                        tipo = t
                        break
                self.acepta("EXTERNA")
                der = self.fuente_primaria()
                cond = None
                if self.acepta("SOBRE"):
                    cond = self.expresion()
                elif tipo in ("IZQUIERDA", "DERECHA"):
                    self.error()
                f = S.Juntura(f, der, tipo, cond)
            else:
                return f

    def fuente_primaria(self):
        if self.acepta_simbolo("("):
            if self.es("SELECCIONAR") or self.es_simbolo("("):
                q = self.consulta()
                self.espera_simbolo(")")
                return S.DerivadaRef(q, self.alias_opcional())
            f = self.fuentes()
            self.espera_simbolo(")")
            return f
        bd, nombre = self.nombre_calificado()
        return S.TablaRef(nombre, bd, self.alias_opcional())

    # ------------------------------------------------------------------
    # expresiones (de menor a mayor precedencia)
    # ------------------------------------------------------------------
    def expresion(self):
        return self.expr_o()

    def expr_o(self):
        e = self.expr_y()
        while self.acepta("O") or self.acepta_simbolo("||"):
            e = S.Binaria("O", e, self.expr_y())
        return e

    def expr_y(self):
        e = self.expr_no()
        while self.acepta("Y") or self.acepta_simbolo("&&"):
            e = S.Binaria("Y", e, self.expr_no())
        return e

    def expr_no(self):
        if self.es("NO") and not self.es("NO", "EXISTE"):
            self.avanzar()
            return S.Unaria("NO", self.expr_no())
        return self.predicado()

    def predicado(self):
        e = self.suma()
        while True:
            t = self.actual
            if t.tipo == Token.SIMBOLO and t.valor in _COMPARACIONES:
                self.avanzar()
                e = S.Binaria(_COMPARACIONES[t.valor], e, self.suma())
                continue
            negado = False
            if self.es("NO") and (self.es("EN", desde=1) or self.es("ENTRE", desde=1)
                                  or self.es("PARECE", desde=1) or self.es("ES", desde=1)):
                self.avanzar()
                negado = True
            if self.acepta("ES"):
                neg = negado
                if self.acepta("NO"):
                    neg = not neg
                if self.acepta("NULO"):
                    e = S.EsNulo(e, neg)
                elif self.acepta("VERDADERO"):
                    e = S.Binaria("<>", S.Funcion("SI_NULO", [e, S.Literal(0)]), S.Literal(0))
                    e = S.Unaria("NO", e) if neg else e
                elif self.acepta("FALSO"):
                    e = S.Binaria("=", S.Funcion("SI_NULO", [e, S.Literal(1)]), S.Literal(0))
                    e = S.Unaria("NO", e) if neg else e
                else:
                    self.error()
                continue
            if self.acepta("EN"):
                self.espera_simbolo("(")
                if self.es("SELECCIONAR") or (self.es_simbolo("(") and self.es("SELECCIONAR", desde=1)):
                    q = self.consulta()
                    self.espera_simbolo(")")
                    e = S.En(e, consulta=q, negado=negado)
                else:
                    vals = [self.expresion()]
                    while self.acepta_simbolo(","):
                        vals.append(self.expresion())
                    self.espera_simbolo(")")
                    e = S.En(e, valores=vals, negado=negado)
                continue
            if self.acepta("ENTRE"):
                bajo = self.suma()
                self.espera("Y")
                alto = self.suma()
                e = S.Entre(e, bajo, alto, negado)
                continue
            if self.acepta("PARECE"):
                e = S.Parece(e, self.suma(), negado)
                continue
            if negado:
                self.error()
            return e

    def suma(self):
        e = self.producto()
        while True:
            if self.acepta_simbolo("+"):
                e = S.Binaria("+", e, self.producto())
            elif self.acepta_simbolo("-"):
                e = S.Binaria("-", e, self.producto())
            else:
                return e

    def producto(self):
        e = self.unaria()
        while True:
            if self.acepta_simbolo("*"):
                e = S.Binaria("*", e, self.unaria())
            elif self.acepta_simbolo("/"):
                e = S.Binaria("/", e, self.unaria())
            elif self.acepta_simbolo("%"):
                e = S.Binaria("%", e, self.unaria())
            elif self.acepta("DIV"):
                e = S.Binaria("DIV", e, self.unaria())
            else:
                return e

    def unaria(self):
        if self.acepta_simbolo("-"):
            e = self.unaria()
            if isinstance(e, S.Literal) and es_numero(e.valor) and e.texto is None:
                return S.Literal(-e.valor)
            return S.Unaria("-", e)
        if self.acepta_simbolo("+"):
            return self.unaria()
        return self.primaria()

    def primaria(self):
        t = self.actual
        if t.tipo == Token.NUMERO:
            self.avanzar()
            return S.Literal(t.valor)
        if t.tipo == Token.CADENA:
            self.avanzar()
            return S.Literal(t.valor)
        if t.tipo == Token.SIMBOLO:
            if t.valor == "(":
                self.avanzar()
                if self.es("SELECCIONAR") or (self.es_simbolo("(") and self.es("SELECCIONAR", desde=1)):
                    q = self.consulta()
                    self.espera_simbolo(")")
                    return S.Subconsulta(q)
                e = self.expresion()
                self.espera_simbolo(")")
                return e
            if t.valor == "?":
                raise errores.general("Hay un marcador '?' sin valor: pasa los parámetros al ejecutar")
            self.error()
        if t.tipo == Token.IDENT:
            return self.referencia_columna()
        if t.tipo != Token.PALABRA:
            self.error()
        k = t.clave
        if k == "NULO":
            self.avanzar()
            return S.Literal(None)
        if k == "VERDADERO":
            self.avanzar()
            return S.Literal(1, "VERDADERO")
        if k == "FALSO":
            self.avanzar()
            return S.Literal(0, "FALSO")
        if k == "EXISTE":
            self.avanzar()
            self.espera_simbolo("(")
            q = self.consulta()
            self.espera_simbolo(")")
            return S.Existe(q)
        if k == "NO" and self.es("NO", "EXISTE"):
            self.avanzar()
            e = self.primaria()
            e.negado = True
            return e
        if k == "CASO":
            return self.caso()
        if self.es_simbolo("(", 1):
            return self.funcion()
        if k in RESERVADAS:
            self.error()
        return self.referencia_columna()

    def caso(self):
        self.espera("CASO")
        operando = None
        if not self.es("CUANDO"):
            operando = self.expresion()
        cuandos = []
        while self.acepta("CUANDO"):
            c = self.expresion()
            self.espera("ENTONCES")
            cuandos.append((c, self.expresion()))
        if not cuandos:
            self.error()
        sino = None
        if self.acepta("SINO"):
            sino = self.expresion()
        self.espera("FIN")
        return S.Caso(operando, cuandos, sino)

    def funcion(self):
        t = self.avanzar()
        nombre = t.clave
        self.espera_simbolo("(")
        if nombre == "CONVERTIR":
            e = self.expresion()
            self.espera("COMO")
            tipo = self.tipo_dato()
            self.espera_simbolo(")")
            return S.Convertir(e, tipo)
        f = S.Funcion(nombre, [], texto=t.valor)
        if self.acepta_simbolo(")"):
            return f
        if self.acepta("DISTINTO"):
            f.distinto = True
        if self.acepta_simbolo("*"):
            f.args.append(S.Estrella())
        else:
            f.args.append(self.expresion())
            while self.acepta_simbolo(","):
                f.args.append(self.expresion())
        if self.acepta("SEPARADOR"):
            f.separador = self.cadena()
        self.espera_simbolo(")")
        return f
