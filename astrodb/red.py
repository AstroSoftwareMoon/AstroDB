"""Servidor y cliente de red de AstroDB.

MariaDB funciona como cliente/servidor: el servidor (``mariadbd``) guarda los
datos y los clientes se conectan por la red (puerto 3306). AstroDB hace lo
mismo con ``astrodb-servidor`` (puerto 3307 por defecto) y un protocolo muy
sencillo: una línea JSON por petición y una línea JSON por respuesta.

    cliente -> {"sql": "SELECCIONAR 1;"}
    servidor -> {"ok": true, "bd": null, "resultados": [{"columnas": ["1"], "filas": [[1]], ...}]}
"""

import argparse
import json
import socket
import socketserver
import sys

from . import errores
from .evaluador import VERSION
from .lexico import dividir_sentencias
from .analizador import analizar
from .motor import Motor, Resultado
from .valores import a_json, desde_json

PUERTO = 3307


class _Manejador(socketserver.StreamRequestHandler):
    def handle(self):
        motor = self.server.motor
        sesion = motor.sesion()
        self._enviar({"servidor": "AstroDB", "version": VERSION})
        try:
            for linea in self.rfile:
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    peticion = json.loads(linea.decode("utf-8"))
                except ValueError:
                    self._enviar({"ok": False, "error": errores.general("Petición mal formada").a_dict()})
                    continue
                if peticion.get("accion") == "estado":
                    self._enviar({"ok": True, "bd": sesion.bd, "version": VERSION,
                                  "en_transaccion": sesion.en_transaccion})
                    continue
                if peticion.get("accion") == "salir":
                    break
                self._enviar(self._ejecutar(sesion, peticion))
        finally:
            sesion.cerrar()

    def _ejecutar(self, sesion, peticion):
        resultados = []
        try:
            sql = peticion.get("sql", "")
            parametros = peticion.get("parametros")
            if parametros is not None:
                from .motor import sustituir_parametros
                sql = sustituir_parametros(sql, [desde_json(p) for p in parametros])
            for texto in dividir_sentencias(sql):
                for s in analizar(texto):
                    resultados.append(sesion.ejecutar_sentencia(s).a_dict())
            return {"ok": True, "bd": sesion.bd, "resultados": resultados}
        except errores.ErrorAstro as e:
            return {"ok": False, "bd": sesion.bd, "resultados": resultados, "error": e.a_dict()}
        except Exception as e:  # error inesperado: no tumbamos el servidor
            return {"ok": False, "bd": sesion.bd, "resultados": resultados,
                    "error": errores.general(f"Error interno: {e}").a_dict()}

    def _enviar(self, datos):
        self.wfile.write((json.dumps(datos, ensure_ascii=False) + "\n").encode("utf-8"))
        self.wfile.flush()


class ServidorAstro(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, direccion, motor):
        super().__init__(direccion, _Manejador)
        self.motor = motor


class ConexionRemota:
    """Conexión a un ``astrodb-servidor`` (misma interfaz que una sesión local)."""

    def __init__(self, anfitrion="127.0.0.1", puerto=PUERTO, bd=None, tiempo=10):
        try:
            self._sock = socket.create_connection((anfitrion, puerto), timeout=tiempo)
        except OSError as e:
            raise errores.conexion(f"No se puede conectar al servidor AstroDB en '{anfitrion}:{puerto}' ({e})")
        self._sock.settimeout(None)
        self._archivo = self._sock.makefile("rwb")
        saludo = self._leer()
        self.version_servidor = saludo.get("version")
        self.anfitrion = anfitrion
        self.puerto = puerto
        self.bd = None
        if bd:
            self.ejecutar(f"USAR `{bd}`")

    def _leer(self):
        linea = self._archivo.readline()
        if not linea:
            raise errores.conexion("El servidor AstroDB cerró la conexión")
        return json.loads(linea.decode("utf-8"))

    def _pedir(self, datos):
        self._archivo.write((json.dumps(datos, ensure_ascii=False) + "\n").encode("utf-8"))
        self._archivo.flush()
        return self._leer()

    def ejecutar(self, sql, parametros=None):
        peticion = {"sql": sql}
        if parametros is not None:
            peticion["parametros"] = [a_json(p) for p in parametros]
        r = self._pedir(peticion)
        self.bd = r.get("bd")
        resultados = [Resultado.desde_dict(x) for x in r.get("resultados", [])]
        if not r.get("ok"):
            e = errores.ErrorAstro.desde_dict(r["error"])
            e.resultados_parciales = resultados
            raise e
        return resultados

    @property
    def en_transaccion(self):
        return self._pedir({"accion": "estado"}).get("en_transaccion", False)

    def cerrar(self):
        try:
            self._archivo.write(b'{"accion": "salir"}\n')
            self._archivo.flush()
        except OSError:
            pass
        self._sock.close()


def main(argv=None):
    p = argparse.ArgumentParser(prog="astrodb-servidor",
                                description="Servidor de AstroDB (el equivalente a mariadbd).")
    p.add_argument("--anfitrion", default="127.0.0.1", help="dirección donde escuchar (127.0.0.1)")
    p.add_argument("--puerto", type=int, default=PUERTO, help=f"puerto TCP ({PUERTO})")
    p.add_argument("--datos", help="directorio de datos (por defecto ~/.astrodb/datos)")
    args = p.parse_args(argv)
    motor = Motor(args.datos)
    try:
        servidor = ServidorAstro((args.anfitrion, args.puerto), motor)
    except OSError as e:
        print(f"No se pudo abrir el puerto {args.puerto}: {e}", file=sys.stderr)
        return 1
    print(f"AstroDB {VERSION} escuchando en {args.anfitrion}:{args.puerto}")
    print(f"Directorio de datos: {motor.directorio}")
    print("Pulsa Ctrl+C para detener el servidor.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
