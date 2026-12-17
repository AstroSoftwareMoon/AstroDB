"""Motor de AstroDB: ejecuta las sentencias sobre los datos.

* ``Motor``   -> representa el "servidor": el directorio de datos compartido.
* ``Sesion``  -> una conexión: tiene su base de datos actual y su transacción.
"""

import os
import threading
from collections import OrderedDict

from . import errores
from . import sintaxis as S
from .almacenamiento import Almacen, ColumnaTabla, Tabla, validar_nombre
from .analizador import analizar, analizar_expresion
from .evaluador import (Contexto, Esquema, ESQUEMA_VACIO, evaluar, contiene_agregada,
                        contexto_vacio, VERSION)
from .lexico import Token, dividir_sentencias, tokenizar
from .traductor import renderizar, renderizar_expresion
from .valores import (a_texto, clave_agrupacion, clave_orden, verdadero, parece, formatear)

DIRECTORIO_POR_DEFECTO = "~/.astrodb/datos"


class Resultado:
    """Lo que devuelve cada sentencia.

    * Consultas (SELECCIONAR, MOSTRAR, DESCRIBIR): ``columnas`` y ``filas``.
    * Resto: ``afectadas`` (filas afectadas), ``info`` y ``mensaje`` opcionales.
    """

    def __init__(self, columnas=None, filas=None, afectadas=0, info=None, mensaje=None):
        self.columnas = columnas
        self.filas = filas
        self.afectadas = afectadas
        self.info = info
        self.mensaje = mensaje

    @property
    def es_consulta(self):
        return self.columnas is not None

    def como_diccionarios(self):
        return [dict(zip(self.columnas, f)) for f in (self.filas or [])]

    def a_dict(self):
        from .valores import a_json
        return {"columnas": self.columnas,
                "filas": None if self.filas is None else [[a_json(v) for v in f] for f in self.filas],
                "afectadas": self.afectadas, "info": self.info, "mensaje": self.mensaje}

    @classmethod
    def desde_dict(cls, d):
        from .valores import desde_json
        filas = d.get("filas")
        if filas is not None:
            filas = [[desde_json(v) for v in f] for f in filas]
        return cls(d.get("columnas"), filas, d.get("afectadas", 0), d.get("info"), d.get("mensaje"))

    def __repr__(self):
        if self.es_consulta:
            return f"<Resultado {len(self.filas)} filas: {self.columnas}>"
        return f"<Resultado {self.afectadas} filas afectadas>"


class Motor:
    def __init__(self, directorio=None):
        directorio = directorio or os.environ.get("ASTRODB_DATOS") or DIRECTORIO_POR_DEFECTO
        self.almacen = Almacen(directorio)
        self.cerrojo = threading.RLock()
        self._vistas_ast = {}

    @property
    def directorio(self):
        return str(self.almacen.dir)

    def sesion(self, bd=None):
        return Sesion(self, bd)


_FALTA = object()


def _es_defecto(e):
    return isinstance(e, S.Funcion) and e.nombre == "$DEFECTO"


def _clave(fila, idxs):
    k = []
    for i in idxs:
        v = fila[i]
        if v is None:
            return None
        k.append(clave_agrupacion(v))
    return tuple(k)


def _mismo(a, b):
    return type(a) is type(b) and a == b


def _id(n):
    return "`" + n + "`"


class Sesion:
    def __init__(self, motor, bd=None):
        self.motor = motor
        self.almacen = motor.almacen
        self.bd = None
        self.en_transaccion = False
        self._tx = {}
        self._instantanea = {}
        self.ultimo_id = 0
        if bd:
            self.ejecutar_sentencia(S.Usar(bd))

    # ------------------------------------------------------------------
    # entrada principal
    # ------------------------------------------------------------------
    def ejecutar(self, sql, parametros=None):
        """Ejecuta una o varias sentencias y devuelve la lista de ``Resultado``."""
        if parametros is not None:
            sql = sustituir_parametros(sql, parametros)
        resultados = []
        for texto in dividir_sentencias(sql):
            for s in analizar(texto):
                resultados.append(self.ejecutar_sentencia(s))
        return resultados

    def ejecutar_sentencia(self, s):
        with self.motor.cerrojo:
            if isinstance(s, S.DDL) and self.en_transaccion:
                self._confirmar()  # en MariaDB el DDL confirma la transacción en curso
            self._instantanea = {}
            try:
                metodo = getattr(self, "_ej_" + type(s).__name__, None)
                if metodo is None:
                    if isinstance(s, (S.Seleccionar, S.Compuesta)):
                        nombres, filas = self.ejecutar_consulta(s)
                        return Resultado(nombres, filas)
                    raise errores.general(f"Sentencia no soportada: {type(s).__name__}")
                r = metodo(s)
            except BaseException:
                for tabla, filas in self._instantanea.values():
                    tabla.filas = filas
                self._instantanea = {}
                raise
            tocadas = self._instantanea
            self._instantanea = {}
            if not self.en_transaccion:
                for tabla, _ in tocadas.values():
                    self.almacen.guardar(tabla)
            return r

    def cerrar(self):
        if self.en_transaccion:
            self._revertir()

    # ------------------------------------------------------------------
    # utilidades
    # ------------------------------------------------------------------
    def _bd(self, nombre=None):
        if nombre is not None:
            real = self.almacen.nombre_bd(nombre)
            if real is None:
                raise errores.bd_desconocida(nombre)
            return real
        if self.bd is None:
            raise errores.sin_bd()
        if self.almacen.nombre_bd(self.bd) is None:
            raise errores.bd_desconocida(self.bd)
        return self.bd

    def _tabla(self, bd_nombre, nombre, operacion=None):
        bd = self._bd(bd_nombre)
        t = self.almacen.tabla(bd, nombre)
        if t is None:
            if operacion and nombre.lower() in self.almacen.vistas(bd):
                raise errores.no_actualizable(nombre, operacion)
            raise errores.tabla_no_existe(bd, nombre)
        return t

    def _tocar(self, tabla):
        """Guarda una copia de las filas antes de modificarlas (para poder deshacer)."""
        k = (tabla.bd.lower(), tabla.nombre.lower())
        if k not in self._instantanea:
            self._instantanea[k] = (tabla, list(tabla.filas))
        if self.en_transaccion and k not in self._tx:
            self._tx[k] = (tabla, list(tabla.filas))

    def _esquema_tabla(self, t, alias=None):
        return Esquema([(alias or t.nombre, c.nombre) for c in t.columnas])

    def _referencias_a(self, t):
        """Claves foráneas (de cualquier tabla de la misma BD) que apuntan a ``t``."""
        res = []
        for otra in self.almacen.tablas(t.bd):
            for fk in otra.foraneas:
                if fk["tabla_ref"].lower() == t.nombre.lower():
                    res.append((otra if otra.nombre.lower() != t.nombre.lower() else t, fk))
        return res

    def _detalle_fk(self, hijo, fk):
        return (f"`{hijo.bd}`.`{hijo.nombre}`, RESTRICCION `{fk['nombre']}` CLAVE FORANEA "
                f"({', '.join(_id(c) for c in fk['columnas'])}) REFERENCIA `{fk['tabla_ref']}` "
                f"({', '.join(_id(c) for c in fk['columnas_ref'])})")

    # ------------------------------------------------------------------
    # bases de datos
    # ------------------------------------------------------------------
    def _ej_CrearBaseDatos(self, s):
        if self.almacen.nombre_bd(s.nombre) is not None:
            if s.si_no_existe:
                return Resultado(afectadas=0)
            raise errores.bd_ya_existe(s.nombre)
        self.almacen.crear_bd(s.nombre)
        return Resultado(afectadas=1)

    def _ej_BorrarBaseDatos(self, s):
        real = self.almacen.nombre_bd(s.nombre)
        if real is None:
            if s.si_existe:
                return Resultado(afectadas=0)
            raise errores.bd_no_existe_al_borrar(s.nombre)
        n = self.almacen.borrar_bd(real)
        if self.bd and self.bd.lower() == real.lower():
            self.bd = None
        return Resultado(afectadas=n)

    def _ej_Usar(self, s):
        self.bd = self._bd(s.nombre)
        return Resultado(mensaje="Base de datos cambiada")

    # ------------------------------------------------------------------
    # transacciones
    # ------------------------------------------------------------------
    def _ej_Transaccion(self, s):
        if s.accion == "INICIAR":
            if self.en_transaccion:
                self._confirmar()
            self.en_transaccion = True
            self._tx = {}
        elif s.accion == "CONFIRMAR":
            self._confirmar()
        else:
            self._revertir()
        return Resultado(afectadas=0)

    def _confirmar(self):
        for tabla, _ in self._tx.values():
            if self.almacen.tabla(tabla.bd, tabla.nombre) is tabla:
                self.almacen.guardar(tabla)
        self._tx = {}
        self.en_transaccion = False

    def _revertir(self):
        for tabla, filas in self._tx.values():
            tabla.filas = filas
        self._tx = {}
        self.en_transaccion = False

    # ------------------------------------------------------------------
    # CREAR TABLA y restricciones
    # ------------------------------------------------------------------
    def _ej_CrearTabla(self, s):
        bd = self._bd(s.bd)
        if self.almacen.tabla(bd, s.nombre) is not None or s.nombre.lower() in self.almacen.vistas(bd):
            if s.si_no_existe:
                return Resultado(afectadas=0)
            raise errores.tabla_ya_existe(s.nombre)
        validar_nombre(s.nombre, False)
        t = Tabla(bd, s.nombre)
        for d in s.columnas:
            if t.indice_columna(d.nombre) is not None:
                raise errores.columna_duplicada(d.nombre)
            t.columnas.append(self._columna_desde_def(d))
        for d in s.columnas:
            self._restricciones_de_columna(t, d)
        for r in s.restricciones:
            self._agregar_restriccion(t, r)
        self._comprobar_auto_incremento(t)
        self.almacen.guardar(t)
        return Resultado(afectadas=0)

    def _columna_desde_def(self, d):
        if d.auto_incremento and not d.tipo.es_entero:
            raise errores.ErrorAstro(1063, "42000", f"Especificador de columna incorrecto para la columna '{d.nombre}'")
        col = ColumnaTabla(d.nombre, d.tipo, nulo=(d.nulo is not False and not d.clave_primaria),
                           auto_incremento=d.auto_incremento)
        if d.defecto is not None:
            if isinstance(d.defecto, S.Literal):
                if d.defecto.valor is None:
                    if not col.nulo:
                        raise errores.defecto_invalido(d.nombre)
                else:
                    try:
                        d.tipo.convertir(d.defecto.valor, d.nombre)
                    except errores.ErrorAstro:
                        raise errores.defecto_invalido(d.nombre)
                    col.defecto = renderizar_expresion(d.defecto)
            else:
                try:
                    evaluar(d.defecto, contexto_vacio(self))
                except errores.ErrorAstro:
                    raise errores.defecto_invalido(d.nombre)
                col.defecto = renderizar_expresion(d.defecto)
        return col

    def _restricciones_de_columna(self, t, d):
        if d.clave_primaria:
            self._agregar_restriccion(t, S.RClavePrimaria([d.nombre]))
        if d.unico:
            self._agregar_restriccion(t, S.RUnico([d.nombre]))
        if d.verificar is not None:
            self._agregar_restriccion(t, S.RVerificar(d.verificar, d.nombre))
        if d.referencia is not None:
            self._agregar_restriccion(t, S.RForanea([d.nombre], d.referencia))

    def _nombre_libre(self, base, usados):
        usados = {u.lower() for u in usados}
        if base.lower() not in usados:
            return base
        n = 2
        while f"{base}_{n}".lower() in usados:
            n += 1
        return f"{base}_{n}"

    def _agregar_restriccion(self, t, r):
        if not isinstance(r, S.RVerificar):
            for c in r.columnas:
                if t.indice_columna(c) is None:
                    raise errores.columna_clave_inexistente(c)
        if isinstance(r, S.RClavePrimaria):
            if t.clave_primaria:
                raise errores.varias_claves_primarias()
            t.clave_primaria = [t.nombre_real(c) for c in r.columnas]
            for c in r.columnas:
                t.columna(c).nulo = False
            return
        if isinstance(r, (S.RUnico, S.RIndice)):
            usados = [i["nombre"] for i in t.indices]
            if r.nombre:
                if r.nombre.lower() in {u.lower() for u in usados} or r.nombre.upper() == "PRIMARIA":
                    raise errores.clave_duplicada(r.nombre)
                nombre = r.nombre
            else:
                nombre = self._nombre_libre(t.nombre_real(r.columnas[0]), usados)
            t.indices.append({"nombre": nombre, "columnas": [t.nombre_real(c) for c in r.columnas],
                              "unico": isinstance(r, S.RUnico)})
            return
        if isinstance(r, S.RForanea):
            ref = r.referencia
            if ref.tabla.lower() == t.nombre.lower():
                padre = t
            else:
                padre = self.almacen.tabla(t.bd, ref.tabla)
            if padre is None:
                raise errores.fk_mal_formada(t.bd, t.nombre, f"La tabla referenciada '{ref.tabla}' no existe")
            if len(ref.columnas) != len(r.columnas):
                raise errores.fk_mal_formada(t.bd, t.nombre)
            for c in ref.columnas:
                if padre.indice_columna(c) is None:
                    raise errores.fk_mal_formada(t.bd, t.nombre, f"La columna referenciada '{c}' no existe")
            claves = [[c.lower() for c in padre.clave_primaria]] + [
                [c.lower() for c in i["columnas"]] for i in padre.indices if i["unico"]]
            if [c.lower() for c in ref.columnas] not in claves:
                raise errores.fk_mal_formada(
                    t.bd, t.nombre, "Las columnas referenciadas deben ser CLAVE PRIMARIA o UNICO")
            for hc, pc in zip(r.columnas, ref.columnas):
                th, tp = t.columna(hc).tipo, padre.columna(pc).tipo
                if th.es_numerico != tp.es_numerico:
                    raise errores.fk_mal_formada(t.bd, t.nombre, f"Los tipos de '{hc}' y '{pc}' no son compatibles")
            if "ESTABLECER NULO" in (ref.al_eliminar, ref.al_actualizar):
                for hc in r.columnas:
                    if not t.columna(hc).nulo:
                        raise errores.fk_mal_formada(
                            t.bd, t.nombre, f"ESTABLECER NULO no es posible: la columna '{hc}' es NO NULO")
            usados = [f["nombre"] for f in t.foraneas] + [v["nombre"] for v in t.verificaciones]
            if r.nombre and r.nombre.lower() in {u.lower() for u in usados}:
                raise errores.clave_duplicada(r.nombre)
            nombre = r.nombre or self._nombre_libre(f"{t.nombre}_ibfk_{len(t.foraneas) + 1}", usados)
            t.foraneas.append({"nombre": nombre, "columnas": [t.nombre_real(c) for c in r.columnas],
                               "tabla_ref": padre.nombre if padre is not t else t.nombre,
                               "columnas_ref": [padre.nombre_real(c) for c in ref.columnas],
                               "al_eliminar": ref.al_eliminar or "RESTRINGIR",
                               "al_actualizar": ref.al_actualizar or "RESTRINGIR"})
            return
        if isinstance(r, S.RVerificar):
            # comprobamos que la expresión solo usa columnas de la tabla
            ctx = Contexto(self._esquema_tabla(t), [None] * len(t.columnas), self, clausula="VERIFICAR")
            evaluar(r.expr, ctx)
            usados = [v["nombre"] for v in t.verificaciones] + [f["nombre"] for f in t.foraneas]
            if r.nombre and r.nombre.lower() in {u.lower() for u in usados}:
                raise errores.clave_duplicada(r.nombre)
            nombre = r.nombre or self._nombre_libre(f"RESTRICCION_{len(t.verificaciones) + 1}", usados)
            t.verificaciones.append({"nombre": nombre, "expr": renderizar_expresion(r.expr)})
            return
        raise errores.general(f"Restricción no soportada: {type(r).__name__}")

    def _comprobar_auto_incremento(self, t):
        autos = [c for c in t.columnas if c.auto_incremento]
        if not autos:
            return
        if len(autos) > 1:
            raise errores.auto_incremento_incorrecto()
        n = autos[0].nombre.lower()
        claves = [t.clave_primaria] + [i["columnas"] for i in t.indices]
        if not any(k and k[0].lower() == n for k in claves):
            raise errores.auto_incremento_incorrecto()

    # ------------------------------------------------------------------
    # BORRAR / VACIAR / RENOMBRAR TABLA
    # ------------------------------------------------------------------
    def _ej_BorrarTabla(self, s):
        objetivos = []
        desconocidas = []
        for bd_n, n in s.nombres:
            bd = self._bd(bd_n)
            t = self.almacen.tabla(bd, n)
            if t is None:
                if n.lower() in self.almacen.vistas(bd):
                    raise errores.no_es_tabla_base(bd, n)
                desconocidas.append(f"{bd}.{n}")
            else:
                objetivos.append(t)
        if desconocidas and not s.si_existe:
            raise errores.tabla_desconocida(",".join(desconocidas))
        nombres = {(t.bd.lower(), t.nombre.lower()) for t in objetivos}
        for t in objetivos:
            for hijo, fk in self._referencias_a(t):
                if (hijo.bd.lower(), hijo.nombre.lower()) not in nombres:
                    raise errores.fk_padre(self._detalle_fk(hijo, fk))
        for t in objetivos:
            self.almacen.borrar_tabla(t.bd, t.nombre)
        return Resultado(afectadas=0)

    def _ej_VaciarTabla(self, s):
        t = self._tabla(s.bd, s.nombre, "VACIAR")
        for hijo, fk in self._referencias_a(t):
            if hijo is not t:
                raise errores.vaciar_referenciada(self._detalle_fk(hijo, fk))
        t.filas = []
        t.auto_incremento = 1
        self.almacen.guardar(t)
        return Resultado(afectadas=0)

    def _ej_RenombrarTabla(self, s):
        for (bdv, viejo), (bdn, nuevo) in s.pares:
            t = self._tabla(bdv, viejo)
            bd_nuevo = self._bd(bdn)
            if bd_nuevo.lower() != t.bd.lower():
                raise errores.general("AstroDB no permite mover tablas entre bases de datos")
            self._renombrar(t, nuevo)
        return Resultado(afectadas=0)

    def _renombrar(self, t, nuevo):
        if self.almacen.tabla(t.bd, nuevo) is not None or nuevo.lower() in self.almacen.vistas(t.bd):
            raise errores.tabla_ya_existe(nuevo)
        hijos = self._referencias_a(t)
        viejo = t.nombre
        self.almacen.renombrar_tabla(t, nuevo)
        for hijo, fk in hijos:
            if fk["tabla_ref"].lower() == viejo.lower():
                fk["tabla_ref"] = nuevo
            self.almacen.guardar(hijo)

    # ------------------------------------------------------------------
    # ALTERAR TABLA
    # ------------------------------------------------------------------
    def _ej_AlterarTabla(self, s):
        original = self._tabla(s.bd, s.nombre, "ALTERAR")
        t = original.copia()
        renombrar = None
        renombres_col = []
        for a in s.acciones:
            if isinstance(a, S.ARenombrarTabla):
                renombrar = a.nuevo
            elif isinstance(a, S.AAgregarColumna):
                self._alt_agregar_columna(t, a)
            elif isinstance(a, S.AAgregarRestriccion):
                self._agregar_restriccion(t, a.restriccion)
            elif isinstance(a, S.ABorrarColumna):
                self._alt_borrar_columna(t, a.nombre)
            elif isinstance(a, S.ABorrarClavePrimaria):
                if not t.clave_primaria:
                    raise errores.no_se_puede_borrar("PRIMARIA")
                t.clave_primaria = []
            elif isinstance(a, S.ABorrarIndice):
                i = self._buscar_nombre(t.indices, a.nombre)
                if i is None:
                    raise errores.no_se_puede_borrar(a.nombre)
                del t.indices[i]
            elif isinstance(a, S.ABorrarForanea):
                i = self._buscar_nombre(t.foraneas, a.nombre)
                if i is None:
                    raise errores.no_se_puede_borrar(a.nombre)
                del t.foraneas[i]
            elif isinstance(a, S.ABorrarRestriccion):
                for lista in (t.verificaciones, t.foraneas, t.indices):
                    i = self._buscar_nombre(lista, a.nombre)
                    if i is not None:
                        del lista[i]
                        break
                else:
                    raise errores.no_se_puede_borrar(a.nombre)
            elif isinstance(a, (S.AModificarColumna, S.ACambiarColumna)):
                viejo = a.viejo if isinstance(a, S.ACambiarColumna) else a.columna.nombre
                if t.indice_columna(viejo) is None:
                    raise errores.columna_desconocida(viejo, t.nombre)
                if viejo.lower() != a.columna.nombre.lower():
                    self._alt_renombrar_columna(t, viejo, a.columna.nombre)
                    renombres_col.append((viejo, a.columna.nombre))
                self._alt_modificar_columna(t, a.columna, a.posicion)
            elif isinstance(a, S.ARenombrarColumna):
                if t.indice_columna(a.viejo) is None:
                    raise errores.columna_desconocida(a.viejo, t.nombre)
                self._alt_renombrar_columna(t, a.viejo, a.nuevo)
                renombres_col.append((a.viejo, a.nuevo))
            else:
                raise errores.general(f"Acción no soportada: {type(a).__name__}")
        self._comprobar_auto_incremento(t)
        _Validador(self, t).validar_todo(t.filas)
        self.almacen.guardar(t)
        if renombres_col:
            for hijo, fk in self._referencias_a(t):
                cambiado = False
                for viejo, nuevo in renombres_col:
                    nuevas = [nuevo if c.lower() == viejo.lower() else c for c in fk["columnas_ref"]]
                    if nuevas != fk["columnas_ref"]:
                        fk["columnas_ref"] = nuevas
                        cambiado = True
                if cambiado and hijo is not t:
                    self.almacen.guardar(hijo)
            self.almacen.guardar(t)
        if renombrar:
            self._renombrar(t, renombrar)
        return Resultado(afectadas=0, info=f"Registros: {len(t.filas)}  Duplicados: 0  Advertencias: 0")

    @staticmethod
    def _buscar_nombre(lista, nombre):
        for i, x in enumerate(lista):
            if x["nombre"].lower() == nombre.lower():
                return i
        return None

    def _posicion(self, t, posicion, por_defecto):
        if posicion is None:
            return por_defecto
        if posicion == "PRIMERO":
            return 0
        i = t.indice_columna(posicion[1])
        if i is None:
            raise errores.columna_desconocida(posicion[1], t.nombre)
        return i + 1

    def _alt_agregar_columna(self, t, a):
        d = a.columna
        if t.indice_columna(d.nombre) is not None:
            raise errores.columna_duplicada(d.nombre)
        col = self._columna_desde_def(d)
        pos = self._posicion(t, a.posicion, len(t.columnas))
        nuevas = []
        for n, f in enumerate(t.filas, 1):
            if col.auto_incremento:
                v = n
            elif col.defecto is not None:
                v = col.tipo.convertir(evaluar(col.expr_defecto(), contexto_vacio(self)), col.nombre, n)
            elif col.nulo:
                v = None
            else:
                v = col.tipo.valor_implicito()
            nf = list(f)
            nf.insert(pos, v)
            nuevas.append(nf)
        if col.auto_incremento:
            t.auto_incremento = len(t.filas) + 1
        t.filas = nuevas
        t.columnas.insert(pos, col)
        self._restricciones_de_columna(t, d)

    def _alt_borrar_columna(self, t, nombre):
        i = t.indice_columna(nombre)
        if i is None:
            raise errores.no_se_puede_borrar(nombre)
        if len(t.columnas) == 1:
            raise errores.borrar_todas_columnas()
        n = nombre.lower()
        for fk in t.foraneas:
            if n in [c.lower() for c in fk["columnas"]]:
                raise errores.ErrorAstro(1828, "HY000", f"No se puede borrar la columna '{nombre}': "
                                         f"se necesita en la restricción de clave foránea '{fk['nombre']}'")
        for hijo, fk in self._referencias_a(t):
            if n in [c.lower() for c in fk["columnas_ref"]]:
                raise errores.ErrorAstro(1829, "HY000", f"No se puede borrar la columna '{nombre}': se "
                                         f"necesita en la restricción de clave foránea '{fk['nombre']}' "
                                         f"de la tabla '{hijo.nombre}'")
        del t.columnas[i]
        t.filas = [f[:i] + f[i + 1:] for f in t.filas]
        t.clave_primaria = [c for c in t.clave_primaria if c.lower() != n]
        for ind in t.indices:
            ind["columnas"] = [c for c in ind["columnas"] if c.lower() != n]
        t.indices = [ind for ind in t.indices if ind["columnas"]]
        esquema = self._esquema_tabla(t)
        quedan = []
        for v in t.verificaciones:
            try:
                evaluar(t.expr_verificacion(v), Contexto(esquema, [None] * len(t.columnas), self))
                quedan.append(v)
            except errores.ErrorAstro:
                pass
        t.verificaciones = quedan

    def _alt_modificar_columna(self, t, d, posicion):
        i = t.indice_columna(d.nombre)
        vieja = t.columnas[i]
        col = self._columna_desde_def(d)
        en_pk = d.nombre.lower() in [c.lower() for c in t.clave_primaria]
        if en_pk:
            col.nulo = False
        filas = []
        for n, f in enumerate(t.filas, 1):
            v = col.tipo.convertir(f[i], col.nombre, n)
            if v is None and not col.nulo:
                raise errores.ErrorAstro(1138, "22004", "Uso no válido del valor NULO")
            nf = list(f)
            nf[i] = v
            filas.append(nf)
        t.filas = filas
        t.columnas[i] = col
        if posicion is not None:
            destino = self._posicion(t, posicion, i)
            c = t.columnas.pop(i)
            if destino > i:
                destino -= 1
            t.columnas.insert(destino, c)
            nuevas = []
            for f in t.filas:
                nf = list(f)
                v = nf.pop(i)
                nf.insert(destino, v)
                nuevas.append(nf)
            t.filas = nuevas
        if vieja.auto_incremento and not col.auto_incremento:
            pass
        self._restricciones_de_columna(t, d)

    def _alt_renombrar_columna(self, t, viejo, nuevo):
        if t.indice_columna(nuevo) is not None and viejo.lower() != nuevo.lower():
            raise errores.columna_duplicada(nuevo)
        col = t.columna(viejo)
        col.nombre = nuevo
        v = viejo.lower()

        def cambiar(lista):
            return [nuevo if c.lower() == v else c for c in lista]

        t.clave_primaria = cambiar(t.clave_primaria)
        for ind in t.indices:
            ind["columnas"] = cambiar(ind["columnas"])
        for fk in t.foraneas:
            fk["columnas"] = cambiar(fk["columnas"])
            if fk["tabla_ref"].lower() == t.nombre.lower():
                fk["columnas_ref"] = cambiar(fk["columnas_ref"])
        for ver in t.verificaciones:
            ver["expr"] = _renombrar_en_texto(ver["expr"], viejo, nuevo)
        t._cache_verif = {}

    # ------------------------------------------------------------------
    # índices y vistas
    # ------------------------------------------------------------------
    def _ej_CrearIndice(self, s):
        r = S.RUnico(s.columnas, s.nombre) if s.unico else S.RIndice(s.columnas, s.nombre)
        return self._ej_AlterarTabla(S.AlterarTabla(s.tabla, s.bd, [S.AAgregarRestriccion(r)]))

    def _ej_BorrarIndice(self, s):
        return self._ej_AlterarTabla(S.AlterarTabla(s.tabla, s.bd, [S.ABorrarIndice(s.nombre)]))

    def _ej_CrearVista(self, s):
        bd = self._bd(s.bd)
        vistas = self.almacen.vistas(bd)
        if self.almacen.tabla(bd, s.nombre) is not None:
            raise errores.tabla_ya_existe(s.nombre)
        if s.nombre.lower() in vistas and not s.o_reemplazar:
            raise errores.tabla_ya_existe(s.nombre)
        validar_nombre(s.nombre, False)
        anterior = self.bd
        self.bd = bd
        try:
            self.ejecutar_consulta(s.consulta)  # comprueba que la consulta es válida
        finally:
            self.bd = anterior
        vistas[s.nombre.lower()] = {"nombre": s.nombre, "sql": s.texto_consulta or renderizar(s.consulta)}
        self.almacen.guardar_vistas(bd)
        return Resultado(afectadas=0)

    def _ej_BorrarVista(self, s):
        objetivos = []
        for bd_n, n in s.nombres:
            bd = self._bd(bd_n)
            if n.lower() in self.almacen.vistas(bd):
                objetivos.append((bd, n))
            elif not s.si_existe:
                raise errores.vista_desconocida(f"{bd}.{n}")
        for bd, n in objetivos:
            del self.almacen.vistas(bd)[n.lower()]
            self.almacen.guardar_vistas(bd)
        return Resultado(afectadas=0)

    def _consulta_vista(self, sql):
        q = self.motor._vistas_ast.get(sql)
        if q is None:
            sentencias = analizar(sql)
            q = sentencias[0]
            self.motor._vistas_ast[sql] = q
        return q

    def _ejecutar_vista(self, bd, vista):
        anterior = self.bd
        self.bd = bd
        try:
            return self.ejecutar_consulta(self._consulta_vista(vista["sql"]))
        finally:
            self.bd = anterior

    # ------------------------------------------------------------------
    # INSERTAR
    # ------------------------------------------------------------------
    def _ej_Insertar(self, s):
        t = self._tabla(s.bd, s.tabla, "INSERTAR")
        if s.columnas is None:
            idx_cols = list(range(len(t.columnas)))
        else:
            idx_cols = []
            for c in s.columnas:
                i = t.indice_columna(c)
                if i is None:
                    raise errores.columna_desconocida(c, "lista de campos")
                if i in idx_cols:
                    raise errores.columna_especificada_dos_veces(c)
                idx_cols.append(i)
        ctx = contexto_vacio(self)
        if s.consulta is not None:
            _, filas_valores = self.ejecutar_consulta(s.consulta)
        else:
            filas_valores = []
            for fila in s.filas:
                filas_valores.append([_FALTA if _es_defecto(e) else evaluar(e, ctx) for e in fila])
        self._tocar(t)
        validador = _Validador(self, t)
        insertadas = duplicadas = 0
        primer_id = None
        for n, valores in enumerate(filas_valores, 1):
            if len(valores) != len(idx_cols) and not (valores == [] and s.columnas is None):
                raise errores.conteo_columnas(n)
            fila, generado = self._nueva_fila(t, idx_cols if valores else [], valores, n)
            try:
                validador.comprobar(fila)
            except errores.ErrorAstro as e:
                if s.ignorar and e.codigo in (1062, 1452, 4025):
                    duplicadas += 1
                    continue
                raise
            t.filas.append(fila)
            validador.registrar(fila)
            insertadas += 1
            if generado is not None and primer_id is None:
                primer_id = generado
        if primer_id is not None:
            self.ultimo_id = primer_id
        info = None
        if len(filas_valores) > 1 or s.consulta is not None:
            info = f"Registros: {len(filas_valores)}  Duplicados: {duplicadas}  Advertencias: 0"
        return Resultado(afectadas=insertadas, info=info)

    def _valor_defecto(self, col):
        if col.defecto is not None:
            return evaluar(col.expr_defecto(), contexto_vacio(self))
        return None

    def _nueva_fila(self, t, idx_cols, valores, n):
        fila = [_FALTA] * len(t.columnas)
        for i, v in zip(idx_cols, valores):
            fila[i] = v
        generado = None
        for i, col in enumerate(t.columnas):
            v = fila[i]
            if v is _FALTA:
                if col.auto_incremento:
                    v = None
                elif col.defecto is not None:
                    v = self._valor_defecto(col)
                elif col.nulo:
                    v = None
                else:
                    raise errores.sin_valor_defecto(col.nombre)
            if col.auto_incremento and (v is None or v == 0):
                v = t.auto_incremento
                t.auto_incremento += 1
                generado = v
            else:
                v = col.tipo.convertir(v, col.nombre, n)
                if col.auto_incremento and v >= t.auto_incremento:
                    t.auto_incremento = v + 1
            if v is None and not col.nulo:
                raise errores.columna_no_nula(col.nombre)
            fila[i] = v
        return fila, generado

    # ------------------------------------------------------------------
    # ACTUALIZAR
    # ------------------------------------------------------------------
    def _ej_Actualizar(self, s):
        t = self._tabla(s.bd, s.tabla, "ACTUALIZAR")
        nombre_visible = s.alias or t.nombre
        esquema = self._esquema_tabla(t, nombre_visible)
        asignaciones = []
        for col, expr in s.asignaciones:
            if col.tabla is not None and col.tabla.lower() not in (nombre_visible.lower(), t.nombre.lower()):
                raise errores.columna_desconocida(f"{col.tabla}.{col.nombre}", "lista de campos")
            i = t.indice_columna(col.nombre)
            if i is None:
                raise errores.columna_desconocida(col.nombre, "lista de campos")
            asignaciones.append((i, expr))
        candidatos = self._filtrar(t, esquema, s.donde)
        candidatos = self._ordenar_y_limitar(candidatos, esquema, s.ordenar, s.limite)
        pares = []
        for n, vieja in enumerate(candidatos, 1):
            nueva = list(vieja)
            for i, expr in asignaciones:
                col = t.columnas[i]
                if _es_defecto(expr):
                    v = self._valor_defecto(col)
                else:
                    v = evaluar(expr, Contexto(esquema, nueva, self))
                v = col.tipo.convertir(v, col.nombre, n)
                if v is None and not col.nulo:
                    raise errores.columna_no_nula(col.nombre)
                nueva[i] = v
            if not all(_mismo(a, b) for a, b in zip(vieja, nueva)):
                pares.append((vieja, nueva))
        if pares:
            self._aplicar_actualizacion(t, pares)
        info = f"Filas coincidentes: {len(candidatos)}  Cambiadas: {len(pares)}  Advertencias: 0"
        return Resultado(afectadas=len(pares), info=info)

    def _filtrar(self, t, esquema, donde):
        if donde is None:
            return list(t.filas)
        ctx = Contexto(esquema, None, self, clausula="cláusula DONDE")
        res = []
        for f in t.filas:
            ctx.fila = f
            if verdadero(evaluar(donde, ctx)):
                res.append(f)
        return res

    def _ordenar_y_limitar(self, filas, esquema, ordenar, limite):
        if ordenar:
            ctx = Contexto(esquema, None, self, clausula="cláusula ORDENAR")
            claves = []
            for f in filas:
                ctx.fila = f
                claves.append([clave_orden(evaluar(o.expr, ctx)) for o in ordenar])
            orden = list(range(len(filas)))
            for k in range(len(ordenar) - 1, -1, -1):
                orden.sort(key=lambda j: claves[j][k], reverse=ordenar[k].desc)
            filas = [filas[j] for j in orden]
        if limite is not None:
            filas = filas[:limite]
        return filas

    def _aplicar_actualizacion(self, t, pares):
        self._tocar(t)
        reemplazo = {id(v): nv for v, nv in pares}
        t.filas = [reemplazo.get(id(f), f) for f in t.filas]
        for hijo, fk in self._referencias_a(t):
            idx_ref = [t.indice_columna(c) for c in fk["columnas_ref"]]
            idx_h = [hijo.indice_columna(c) for c in fk["columnas"]]
            mapa = {}
            for v, nv in pares:
                kv, kn = _clave(v, idx_ref), _clave(nv, idx_ref)
                if kv is not None and kv != kn:
                    mapa[kv] = [nv[i] for i in idx_ref]
            if not mapa:
                continue
            afectadas = [f for f in hijo.filas if _clave(f, idx_h) in mapa]
            if not afectadas:
                continue
            accion = fk.get("al_actualizar") or "RESTRINGIR"
            if accion == "RESTRINGIR":
                raise errores.fk_padre(self._detalle_fk(hijo, fk))
            sub = []
            for f in afectadas:
                nf = list(f)
                nuevos = mapa[_clave(f, idx_h)]
                for j, ih in enumerate(idx_h):
                    col = hijo.columnas[ih]
                    nf[ih] = None if accion == "ESTABLECER NULO" else col.tipo.convertir(nuevos[j], col.nombre)
                    if nf[ih] is None and not col.nulo:
                        raise errores.columna_no_nula(col.nombre)
                sub.append((f, nf))
            if hijo is t:
                rep = {id(v): nv for v, nv in sub}
                t.filas = [rep.get(id(f), f) for f in t.filas]
            else:
                self._aplicar_actualizacion(hijo, sub)
        _Validador(self, t).validar_todo(t.filas, [nv for _, nv in pares])

    # ------------------------------------------------------------------
    # ELIMINAR
    # ------------------------------------------------------------------
    def _ej_Eliminar(self, s):
        t = self._tabla(s.bd, s.tabla, "ELIMINAR")
        esquema = self._esquema_tabla(t)
        candidatos = self._filtrar(t, esquema, s.donde)
        candidatos = self._ordenar_y_limitar(candidatos, esquema, s.ordenar, s.limite)
        if candidatos:
            self._eliminar_filas(t, candidatos, set())
        return Resultado(afectadas=len(candidatos))

    def _eliminar_filas(self, t, filas, en_curso):
        ids = {id(f) for f in filas}
        en_curso |= ids
        for hijo, fk in self._referencias_a(t):
            idx_ref = [t.indice_columna(c) for c in fk["columnas_ref"]]
            claves = {k for k in (_clave(f, idx_ref) for f in filas) if k is not None}
            if not claves:
                continue
            idx_h = [hijo.indice_columna(c) for c in fk["columnas"]]
            afectadas = [f for f in hijo.filas if id(f) not in en_curso and _clave(f, idx_h) in claves]
            if not afectadas:
                continue
            accion = fk.get("al_eliminar") or "RESTRINGIR"
            if accion == "RESTRINGIR":
                raise errores.fk_padre(self._detalle_fk(hijo, fk))
            if accion == "CASCADA":
                self._eliminar_filas(hijo, afectadas, en_curso)
            else:
                self._tocar(hijo)
                for ih in idx_h:
                    if not hijo.columnas[ih].nulo:
                        raise errores.columna_no_nula(hijo.columnas[ih].nombre)
                af = {id(f) for f in afectadas}
                nuevas = []
                for f in hijo.filas:
                    if id(f) in af:
                        f = list(f)
                        for ih in idx_h:
                            f[ih] = None
                    nuevas.append(f)
                hijo.filas = nuevas
        self._tocar(t)
        t.filas = [f for f in t.filas if id(f) not in ids]

    # ------------------------------------------------------------------
    # MOSTRAR / DESCRIBIR
    # ------------------------------------------------------------------
    def _ej_Mostrar(self, s):
        q = s.que
        if q == "BASES":
            filas = [[b] for b in self.almacen.bases_datos() if s.patron is None or parece(b, s.patron)]
            return Resultado(["Base de datos"], filas)
        if q == "TABLAS":
            bd = self._bd(s.bd)
            nombres = self.almacen.nombres_tablas(bd) + [v["nombre"] for v in self.almacen.vistas(bd).values()]
            nombres.sort(key=str.lower)
            filas = [[n] for n in nombres if s.patron is None or parece(n, s.patron)]
            titulo = f"Tablas_en_{bd}" + (f" ({s.patron})" if s.patron else "")
            return Resultado([titulo], filas)
        if q == "COLUMNAS":
            return self._ej_Describir(S.Describir(s.objeto, s.bd))
        if q == "INDICES":
            t = self._tabla(s.bd, s.objeto)
            filas = []
            for nombre, cols, unico in self._indices_de(t):
                for sec, c in enumerate(cols, 1):
                    filas.append([t.nombre, 0 if unico else 1, nombre, sec, c,
                                  "SI" if t.columna(c).nulo else ""])
            return Resultado(["Tabla", "No_unico", "Nombre_clave", "Secuencia", "Nombre_columna", "Nulo"], filas)
        if q == "CREAR_TABLA":
            bd = self._bd(s.bd)
            t = self.almacen.tabla(bd, s.objeto)
            if t is None:
                v = self.almacen.vistas(bd).get(s.objeto.lower())
                if v is not None:
                    return self._mostrar_crear_vista(v)
                raise errores.tabla_no_existe(bd, s.objeto)
            return Resultado(["Tabla", "Crear Tabla"], [[t.nombre, ddl_tabla(t)]])
        if q == "CREAR_VISTA":
            bd = self._bd(s.bd)
            v = self.almacen.vistas(bd).get(s.objeto.lower())
            if v is None:
                if self.almacen.tabla(bd, s.objeto) is not None:
                    raise errores.no_es_vista(bd, s.objeto)
                raise errores.tabla_no_existe(bd, s.objeto)
            return self._mostrar_crear_vista(v)
        if q == "CREAR_BD":
            real = self._bd(s.objeto)
            return Resultado(["Base de datos", "Crear Base de datos"],
                             [[real, f"CREAR BASE DE DATOS `{real}`"]])
        raise errores.general(f"MOSTRAR {q} no está soportado")

    def _mostrar_crear_vista(self, v):
        return Resultado(["Vista", "Crear Vista"], [[v["nombre"], f"CREAR VISTA `{v['nombre']}` COMO {v['sql']}"]])

    def _indices_de(self, t):
        res = []
        if t.clave_primaria:
            res.append(("PRIMARIA", t.clave_primaria, True))
        for i in t.indices:
            res.append((i["nombre"], i["columnas"], i["unico"]))
        for fk in t.foraneas:
            cols = [c.lower() for c in fk["columnas"]]
            if not any([c.lower() for c in cs[:len(cols)]] == cols for _, cs, _ in res):
                res.append((fk["nombre"], fk["columnas"], False))
        return res

    def _ej_Describir(self, s):
        bd = self._bd(s.bd)
        t = self.almacen.tabla(bd, s.tabla)
        if t is None:
            v = self.almacen.vistas(bd).get(s.tabla.lower())
            if v is None:
                raise errores.tabla_no_existe(bd, s.tabla)
            nombres, filas = self._ejecutar_vista(bd, v)
            res = []
            for j, n in enumerate(nombres):
                muestra = next((f[j] for f in filas if f[j] is not None), None)
                res.append([n, _tipo_de_valor(muestra), "SI", "", None, ""])
            return Resultado(["Campo", "Tipo", "Nulo", "Clave", "Defecto", "Extra"], res)
        filas = []
        indices = self._indices_de(t)
        for c in t.columnas:
            n = c.nombre.lower()
            clave = ""
            if n in [x.lower() for x in t.clave_primaria]:
                clave = "PRI"
            elif any(u and len(cs) == 1 and cs[0].lower() == n for _, cs, u in indices):
                clave = "UNI"
            elif any(cs[0].lower() == n for _, cs, _ in indices):
                clave = "MUL"
            defecto = None
            if c.defecto is not None:
                e = c.expr_defecto()
                defecto = formatear(e.valor) if isinstance(e, S.Literal) else c.defecto
            extra = "auto_incremento" if c.auto_incremento else ""
            filas.append([c.nombre, c.tipo.texto().lower(), "SI" if c.nulo else "NO", clave, defecto, extra])
        return Resultado(["Campo", "Tipo", "Nulo", "Clave", "Defecto", "Extra"], filas)

    # ------------------------------------------------------------------
    # SELECCIONAR
    # ------------------------------------------------------------------
    def ejecutar_consulta(self, q, exterior=None):
        """Ejecuta una consulta y devuelve (nombres_de_columnas, filas)."""
        if isinstance(q, S.Compuesta):
            return self._compuesta(q, exterior)
        return self._seleccionar(q, exterior)

    def _compuesta(self, q, exterior):
        nombres, filas = self.ejecutar_consulta(q.partes[0], exterior)
        filas = list(filas)
        for todo, parte in zip(q.todos, q.partes[1:]):
            n2, f2 = self.ejecutar_consulta(parte, exterior)
            if len(n2) != len(nombres):
                raise errores.union_columnas()
            filas += f2
            if not todo:
                filas = _sin_duplicados(filas)
        esquema = Esquema([(None, n) for n in nombres])
        resultados = [(f, Contexto(esquema, f, self, exterior)) for f in filas]
        if q.ordenar:
            resultados = self._ordenar_resultados(resultados, q.ordenar, nombres)
        filas = [v for v, _ in resultados]
        return nombres, _limitar(filas, q.limite, q.desplazar)

    def _seleccionar(self, s, exterior):
        if s.desde is not None:
            esquema, filas = self._fuente(s.desde, exterior)
        else:
            esquema, filas = ESQUEMA_VACIO, [[]]
        if s.donde is not None:
            ctx = Contexto(esquema, None, self, exterior, clausula="cláusula DONDE")
            filtradas = []
            for f in filas:
                ctx.fila = f
                if verdadero(evaluar(s.donde, ctx)):
                    filtradas.append(f)
            filas = filtradas

        # 1) columnas del resultado (expandiendo *)
        nombres, items = [], []
        for it in s.columnas:
            if isinstance(it.expr, S.Estrella):
                if it.expr.tabla is None:
                    if not esquema.columnas:
                        raise errores.ErrorAstro(1096, "HY000", "No se ha usado ninguna tabla")
                    indices = range(len(esquema.columnas))
                else:
                    indices = [i for i, (t, _) in enumerate(esquema.columnas)
                               if t is not None and t.lower() == it.expr.tabla.lower()]
                    if not indices:
                        raise errores.tabla_desconocida(it.expr.tabla)
                for i in indices:
                    nombres.append(esquema.columnas[i][1])
                    items.append(i)
            else:
                if it.alias:
                    nombre = it.alias
                elif isinstance(it.expr, S.Columna):
                    nombre = it.expr.nombre
                elif isinstance(it.expr, S.Literal) and isinstance(it.expr.valor, str):
                    nombre = it.expr.valor  # MariaDB titula 'hola' como hola
                else:
                    nombre = it.texto
                nombres.append(nombre)
                items.append(it.expr)

        exprs = [x for x in items if not isinstance(x, int)]
        agregada = (bool(s.agrupar) or any(contiene_agregada(e) for e in exprs)
                    or contiene_agregada(s.teniendo) or any(contiene_agregada(o.expr) for o in s.ordenar))

        # 2) agrupación
        if agregada:
            if s.agrupar:
                ctx = Contexto(esquema, None, self, exterior, clausula="cláusula AGRUPAR")
                grupos = OrderedDict()
                exprs_grupo = [self._expr_grupo(g, esquema, s.columnas) for g in s.agrupar]
                for f in filas:
                    ctx.fila = f
                    valores = [evaluar(g, ctx) for g in exprs_grupo]
                    k = tuple(clave_agrupacion(v) for v in valores)
                    if k not in grupos:
                        grupos[k] = (valores, [])
                    grupos[k][1].append(f)
                conjuntos = list(grupos.values())
                if not s.ordenar:  # MariaDB devuelve los grupos ordenados
                    conjuntos.sort(key=lambda g: [clave_orden(v) for v in g[0]])
                conjuntos = [g for _, g in conjuntos]
            else:
                conjuntos = [filas]
            contextos = [Contexto(esquema, g[0] if g else None, self, exterior, grupo=g) for g in conjuntos]
        else:
            contextos = [Contexto(esquema, f, self, exterior) for f in filas]

        # 3) calcular cada fila del resultado
        resultados = []
        for ctx in contextos:
            valores = []
            for x in items:
                if isinstance(x, int):
                    valores.append(None if ctx.fila is None else ctx.fila[x])
                else:
                    valores.append(evaluar(x, ctx))
            resultados.append((valores, ctx))

        # 4) TENIENDO
        if s.teniendo is not None:
            filtrados = []
            for valores, ctx in resultados:
                ctx.clausula = "cláusula TENIENDO"
                ctx.salida = _salida(nombres, valores)
                if verdadero(evaluar(s.teniendo, ctx)):
                    filtrados.append((valores, ctx))
            resultados = filtrados

        # 5) DISTINTO
        if s.distinto:
            vistos = set()
            unicos = []
            for valores, ctx in resultados:
                k = tuple(clave_agrupacion(v) for v in valores)
                if k not in vistos:
                    vistos.add(k)
                    unicos.append((valores, ctx))
            resultados = unicos

        # 6) ORDENAR POR y LIMITE
        if s.ordenar:
            resultados = self._ordenar_resultados(resultados, s.ordenar, nombres)
        filas = [v for v, _ in resultados]
        return nombres, _limitar(filas, s.limite, s.desplazar)

    def _expr_grupo(self, g, esquema, columnas):
        if isinstance(g, S.Literal) and isinstance(g.valor, int) and g.texto is None:
            if not 1 <= g.valor <= len(columnas) or isinstance(columnas[g.valor - 1].expr, S.Estrella):
                raise errores.columna_desconocida(str(g.valor), "cláusula AGRUPAR")
            return columnas[g.valor - 1].expr
        if isinstance(g, S.Columna) and g.tabla is None and esquema.buscar(g.nombre, None, "cláusula AGRUPAR") is None:
            for it in columnas:
                if it.alias and it.alias.lower() == g.nombre.lower():
                    return it.expr
        return g

    def _ordenar_resultados(self, resultados, ordenar, nombres):
        alias = {}
        for i, n in enumerate(nombres):
            alias.setdefault(n.lower(), i)
        funciones = []
        for o in ordenar:
            e = o.expr
            if isinstance(e, S.Literal) and isinstance(e.valor, int) and e.texto is None:
                if not 1 <= e.valor <= len(nombres):
                    raise errores.columna_desconocida(str(e.valor), "cláusula ORDENAR")
                funciones.append(lambda v, c, p=e.valor - 1: v[p])
            elif isinstance(e, S.Columna) and e.tabla is None and e.nombre.lower() in alias:
                funciones.append(lambda v, c, p=alias[e.nombre.lower()]: v[p])
            else:
                def f(v, c, e=e):
                    c.clausula = "cláusula ORDENAR"
                    c.salida = _salida(nombres, v)
                    return evaluar(e, c)
                funciones.append(f)
        claves = [[clave_orden(fn(v, c)) for fn in funciones] for v, c in resultados]
        orden = list(range(len(resultados)))
        for k in range(len(ordenar) - 1, -1, -1):
            orden.sort(key=lambda j: claves[j][k], reverse=ordenar[k].desc)
        return [resultados[j] for j in orden]

    def _fuente(self, f, exterior):
        if isinstance(f, S.TablaRef):
            bd = self._bd(f.bd)
            alias = f.alias or f.nombre
            t = self.almacen.tabla(bd, f.nombre)
            if t is not None:
                return Esquema([(alias, c.nombre) for c in t.columnas]), t.filas
            v = self.almacen.vistas(bd).get(f.nombre.lower())
            if v is not None:
                nombres, filas = self._ejecutar_vista(bd, v)
                return Esquema([(alias, n) for n in nombres]), filas
            raise errores.tabla_no_existe(bd, f.nombre)
        if isinstance(f, S.DerivadaRef):
            if not f.alias:
                raise errores.tabla_derivada_sin_alias()
            nombres, filas = self.ejecutar_consulta(f.consulta, exterior)
            return Esquema([(f.alias, n) for n in nombres]), filas
        if isinstance(f, S.Juntura):
            ei, fi = self._fuente(f.izq, exterior)
            ed, fd = self._fuente(f.der, exterior)
            vistas_i = [t.lower() for t in ei.tablas()]
            for t in ed.tablas():
                if t.lower() in vistas_i:
                    raise errores.ErrorAstro(1066, "42000", f"Tabla/alias no único: '{t}'")
            esquema = ei + ed
            if f.condicion is None:
                if f.tipo in ("IZQUIERDA", "DERECHA"):
                    raise errores.sintaxis("", 1)
                return esquema, [a + b for a in fi for b in fd]
            ctx = Contexto(esquema, None, self, exterior, clausula="cláusula SOBRE")

            def cumple(fila):
                ctx.fila = fila
                return verdadero(evaluar(f.condicion, ctx))

            res = []
            if f.tipo in ("INTERNA", "CRUZADA"):
                for a in fi:
                    for b in fd:
                        fila = a + b
                        if cumple(fila):
                            res.append(fila)
            elif f.tipo == "IZQUIERDA":
                nulos = [None] * len(ed)
                for a in fi:
                    hubo = False
                    for b in fd:
                        fila = a + b
                        if cumple(fila):
                            res.append(fila)
                            hubo = True
                    if not hubo:
                        res.append(a + nulos)
            else:
                nulos = [None] * len(ei)
                for b in fd:
                    hubo = False
                    for a in fi:
                        fila = a + b
                        if cumple(fila):
                            res.append(fila)
                            hubo = True
                    if not hubo:
                        res.append(nulos + b)
            return esquema, res
        raise errores.general(f"Fuente no soportada: {type(f).__name__}")


# ---------------------------------------------------------------------------
# Validación de restricciones
# ---------------------------------------------------------------------------

class _Validador:
    def __init__(self, sesion, tabla):
        self.s = sesion
        self.t = tabla
        self.unicas = tabla.claves_unicas()
        self._conjuntos = None
        self._padres = {}
        self._esquema = sesion._esquema_tabla(tabla)

    def _conjuntos_unicos(self):
        if self._conjuntos is None:
            self._conjuntos = []
            for _, idxs in self.unicas:
                self._conjuntos.append({k for k in (_clave(f, idxs) for f in self.t.filas) if k is not None})
        return self._conjuntos

    def _texto_clave(self, fila, idxs):
        return "-".join(a_texto(fila[i]) for i in idxs)

    def comprobar(self, fila):
        for (nombre, idxs), conj in zip(self.unicas, self._conjuntos_unicos()):
            k = _clave(fila, idxs)
            if k is not None and k in conj:
                raise errores.entrada_duplicada(self._texto_clave(fila, idxs), nombre)
        self.verificaciones(fila)
        self.foraneas(fila)

    def registrar(self, fila):
        for (_, idxs), conj in zip(self.unicas, self._conjuntos_unicos()):
            k = _clave(fila, idxs)
            if k is not None:
                conj.add(k)
        for fk in self.t.foraneas:
            if fk["tabla_ref"].lower() == self.t.nombre.lower() and fk["nombre"] in self._padres:
                idx_ref = [self.t.indice_columna(c) for c in fk["columnas_ref"]]
                k = _clave(fila, idx_ref)
                if k is not None:
                    self._padres[fk["nombre"]].add(k)

    def verificaciones(self, fila):
        if not self.t.verificaciones:
            return
        ctx = Contexto(self._esquema, fila, self.s, clausula="VERIFICAR")
        for v in self.t.verificaciones:
            r = evaluar(self.t.expr_verificacion(v), ctx)
            if r is not None and not verdadero(r):
                raise errores.verificar_fallida(v["nombre"], self.t.bd, self.t.nombre)

    def foraneas(self, fila):
        for fk in self.t.foraneas:
            idxs = [self.t.indice_columna(c) for c in fk["columnas"]]
            k = _clave(fila, idxs)
            if k is None:
                continue
            conj = self._padres.get(fk["nombre"])
            if conj is None:
                if fk["tabla_ref"].lower() == self.t.nombre.lower():
                    padre = self.t
                else:
                    padre = self.s.almacen.tabla(self.t.bd, fk["tabla_ref"])
                if padre is None:
                    raise errores.fk_hija(self.s._detalle_fk(self.t, fk))
                idx_ref = [padre.indice_columna(c) for c in fk["columnas_ref"]]
                conj = {x for x in (_clave(f, idx_ref) for f in padre.filas) if x is not None}
                self._padres[fk["nombre"]] = conj
            if k not in conj:
                if fk["tabla_ref"].lower() == self.t.nombre.lower():
                    idx_ref = [self.t.indice_columna(c) for c in fk["columnas_ref"]]
                    if _clave(fila, idx_ref) == k:
                        continue  # una fila que se referencia a sí misma
                raise errores.fk_hija(self.s._detalle_fk(self.t, fk))

    def validar_todo(self, filas, cambiadas=None):
        """Comprueba toda la tabla (tras ACTUALIZAR o ALTERAR)."""
        for nombre, idxs in self.unicas:
            vistos = set()
            for f in filas:
                k = _clave(f, idxs)
                if k is None:
                    continue
                if k in vistos:
                    raise errores.entrada_duplicada(self._texto_clave(f, idxs), nombre)
                vistos.add(k)
        for i, c in enumerate(self.t.columnas):
            if not c.nulo:
                for f in filas:
                    if f[i] is None:
                        raise errores.ErrorAstro(1138, "22004", "Uso no válido del valor NULO")
        revisar = filas if cambiadas is None else cambiadas
        self._padres = {}
        for f in revisar:
            self.verificaciones(f)
            self.foraneas(f)


# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------

def _salida(nombres, valores):
    d = {}
    for n, v in zip(nombres, valores):
        d.setdefault(n.lower(), v)
    return d


def _sin_duplicados(filas):
    vistos = set()
    res = []
    for f in filas:
        k = tuple(clave_agrupacion(v) for v in f)
        if k not in vistos:
            vistos.add(k)
            res.append(f)
    return res


def _limitar(filas, limite, desplazar):
    inicio = desplazar or 0
    if limite is None:
        return filas[inicio:] if inicio else filas
    return filas[inicio:inicio + limite]


def _tipo_de_valor(v):
    from decimal import Decimal
    if isinstance(v, bool) or isinstance(v, int):
        return "entero_grande"
    if isinstance(v, Decimal):
        return "decimal"
    if isinstance(v, float):
        return "doble"
    return "texto"


def _renombrar_en_texto(texto, viejo, nuevo):
    """Cambia un nombre de columna dentro de una expresión guardada como texto."""
    partes = []
    ultimo = 0
    for t in tokenizar(texto):
        if t.tipo in (Token.PALABRA, Token.IDENT) and t.valor.lower() == viejo.lower():
            partes.append(texto[ultimo:t.pos])
            partes.append(nuevo if t.tipo == Token.PALABRA else "`" + nuevo + "`")
            ultimo = t.fin
    partes.append(texto[ultimo:])
    return "".join(partes)


def ddl_tabla(t, idioma="es"):
    """Sentencia CREAR TABLA que reconstruye la tabla ``t`` (como MOSTRAR CREAR TABLA)."""
    columnas = []
    for c in t.columnas:
        d = S.DefColumna(c.nombre, c.tipo)
        if not c.nulo:
            d.nulo = False
        if c.defecto is not None:
            d.defecto = analizar_expresion(c.defecto)
        elif c.nulo and not c.auto_incremento:
            d.defecto = S.Literal(None)
        d.auto_incremento = c.auto_incremento
        columnas.append(d)
    restricciones = []
    if t.clave_primaria:
        restricciones.append(S.RClavePrimaria(t.clave_primaria))
    for i in t.indices:
        restricciones.append((S.RUnico if i["unico"] else S.RIndice)(i["columnas"], i["nombre"]))
    for fk in t.foraneas:
        ref = S.RefForanea(fk["tabla_ref"], fk["columnas_ref"],
                           None if fk.get("al_eliminar") in (None, "RESTRINGIR") else fk["al_eliminar"],
                           None if fk.get("al_actualizar") in (None, "RESTRINGIR") else fk["al_actualizar"])
        restricciones.append(S.RForanea(fk["columnas"], ref, fk["nombre"]))
    for v in t.verificaciones:
        restricciones.append(S.RVerificar(analizar_expresion(v["expr"]), v["nombre"]))
    return renderizar(S.CrearTabla(t.nombre, None, columnas, restricciones), idioma)


def sustituir_parametros(sql, parametros):
    """Reemplaza cada ``?`` por un valor escrito de forma segura (evita la inyección SQL)."""
    from .traductor import _Render
    r = _Render("es")
    partes = []
    ultimo = 0
    valores = list(parametros)
    usados = 0
    for t in tokenizar(sql):
        if t.tipo == Token.SIMBOLO and t.valor == "?":
            if usados >= len(valores):
                raise errores.general("Faltan valores para los marcadores '?'")
            v = valores[usados]
            usados += 1
            if isinstance(v, bool):
                v = int(v)
            partes.append(sql[ultimo:t.pos])
            partes.append(r.literal(v))
            ultimo = t.fin
    if usados != len(valores):
        raise errores.general("Sobran valores: hay menos marcadores '?' que parámetros")
    partes.append(sql[ultimo:])
    return "".join(partes)
