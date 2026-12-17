# 15. Cliente, servidor y Python

MariaDB tiene dos piezas:

- el **servidor** (`mariadbd`), que guarda los datos y escucha en el puerto **3306**;
- los **clientes** (`mariadb` en la terminal, o tu programa en Python, PHP, Java...), que se
  conectan al servidor, le mandan SQL y reciben resultados.

AstroDB funciona igual, con dos formas de trabajar:

| Modo           | Cómo                                         | Para qué                                  |
|----------------|----------------------------------------------|-------------------------------------------|
| **Local**      | `astrodb` lee y escribe los archivos de datos directamente | Aprender y practicar solo (lo normal) |
| **Servidor**   | `astrodb-servidor` + `astrodb -h anfitrión`  | Varios clientes o programas a la vez      |

## El cliente `astrodb`

Es el equivalente del cliente `mariadb` (antes `mysql`). Las opciones son las mismas que en
MariaDB siempre que ha sido posible:

| AstroDB                       | MariaDB                         | Qué hace                                         |
|-------------------------------|---------------------------------|--------------------------------------------------|
| `astrodb`                     | `mariadb`                       | Abre la consola interactiva                      |
| `astrodb tienda`              | `mariadb tienda`                | Entra usando la base de datos `tienda`           |
| `astrodb -e "SQL"`            | `mariadb -e "SQL"`              | Ejecuta y sale                                   |
| `astrodb < guion.sql`         | `mariadb < script.sql`          | Ejecuta un archivo de sentencias                 |
| `astrodb -h host -P 3307`     | `mariadb -h host -P 3306`       | Se conecta a un servidor                         |
| `astrodb -B`                  | `mariadb -B`                    | Salida separada por tabuladores, sin bordes      |
| `astrodb -t`                  | `mariadb -t`                    | Fuerza la salida en tabla                        |
| `astrodb -f`                  | `mariadb -f`                    | Sigue aunque haya errores                        |
| `astrodb -d DIR`              | (`--datadir` en el servidor)    | Directorio de datos del modo local               |
| `astrodb --ingles`            | —                               | Muestra el equivalente MariaDB de cada sentencia |
| `astrodb -V`                  | `mariadb -V`                    | Muestra la versión                               |

```text
$ astrodb tienda -e "SELECCIONAR nombre, ciudad DE clientes LIMITE 2"
+------------+---------+
| nombre     | ciudad  |
+------------+---------+
| Ana García | Madrid  |
| Luis Pérez | Sevilla |
+------------+---------+

$ astrodb tienda -B -e "SELECCIONAR nombre, ciudad DE clientes LIMITE 2"
nombre	ciudad
Ana García	Madrid
Luis Pérez	Sevilla
```

El modo `-B` sirve para pasar los datos a otros programas (por ejemplo, a una hoja de cálculo).

Los comandos propios de la consola (`ayuda`, `salir`, `fuente`, `traducir`, `\G`...) están en
[Instalación y primeros pasos](02-Instalacion-y-primeros-pasos.md).

### Dónde se guardan los datos

En modo local, los datos están en `~/.astrodb/datos`, salvo que uses `-d DIR` o la variable
de entorno `ASTRODB_DATOS`. Dentro hay una carpeta por base de datos y un archivo
`.tabla.json` por tabla. Es texto: puedes abrirlo y ver tus datos. Mira
[Cómo funciona por dentro](20-Como-funciona-por-dentro.md).

## El servidor `astrodb-servidor`

```text
$ astrodb-servidor --datos ~/astro-datos
AstroDB 1.0.0-AstroDB escuchando en 127.0.0.1:3307
Directorio de datos: /home/ana/astro-datos
Pulsa Ctrl+C para detener el servidor.
```

| Opción              | MariaDB (`mariadbd`)  | Qué hace                                         |
|---------------------|-----------------------|--------------------------------------------------|
| `--puerto 3307`     | `--port=3306`         | Puerto TCP                                       |
| `--anfitrion IP`    | `--bind-address=IP`   | Dirección donde escucha (por defecto 127.0.0.1)  |
| `--datos DIR`       | `--datadir=DIR`       | Directorio de datos                              |

Desde otra terminal, conéctate con el cliente:

```text
$ astrodb -h 127.0.0.1 tienda
```

Cada conexión tiene su propia **sesión**: su base de datos actual (`USAR`), su
`ULTIMO_ID_INSERTADO()` y su transacción.

> ⚠️ AstroDB **no tiene usuarios ni contraseñas**. Cualquiera que llegue al puerto puede
> leer y cambiarlo todo. Por eso, por defecto, el servidor solo escucha en `127.0.0.1` (tu
> propio ordenador). MariaDB sí tiene usuarios y permisos (`CREATE USER`, `GRANT`,
> `REVOKE`).

### El protocolo (para curiosos)

MariaDB usa un protocolo binario. AstroDB usa uno muy sencillo que puedes ver a simple vista:
una línea JSON por petición y una por respuesta.

```text
servidor → {"servidor": "AstroDB", "version": "1.0.0-AstroDB"}
cliente  → {"sql": "SELECCIONAR 1 + 1 COMO dos"}
servidor → {"ok": true, "bd": null, "resultados": [{"columnas": ["dos"], "filas": [[2]], "afectadas": 0, "info": null, "mensaje": null}]}
cliente  → {"accion": "salir"}
```

Si hay un error, la respuesta lleva `"ok": false` y
`"error": {"codigo": 1062, "estado": "23000", "mensaje": "..."}`.

## Usar AstroDB desde Python

AstroDB está escrito en Python y se puede usar directamente desde tus programas. Es la misma
idea que el conector `mariadb` o `pymysql`.

```python
import astrodb

# Modo local: abre los datos directamente (sin servidor)
con = astrodb.conectar(datos="./misdatos")

# Modo servidor:
# con = astrodb.conectar(anfitrion="127.0.0.1", puerto=3307, base_datos="tienda")

con.ejecutar("CREAR BASE DE DATOS SI NO EXISTE tienda")
con.ejecutar("USAR tienda")
```

| Método                         | Devuelve                                                  |
|--------------------------------|-----------------------------------------------------------|
| `con.ejecutar(sql, params)`    | El `Resultado` de la última sentencia                     |
| `con.ejecutar_todo(sql, params)` | Una lista con el `Resultado` de cada sentencia          |
| `con.consultar(sql, params)`   | Las filas como lista de diccionarios `{columna: valor}`   |
| `con.cerrar()`                 | Cierra la conexión (también vale `with ... as con:`)      |

Un `Resultado` tiene `columnas`, `filas` (lista de listas), `afectadas` (filas cambiadas) e
`info`.

### Consultas con parámetros: `?`

**Nunca** construyas el SQL pegando textos que vienen del usuario:

```python
# ¡MAL!
nombre = input("Nombre: ")      # el usuario escribe:  x' O '1'='1
con.consultar("SELECCIONAR * DE clientes DONDE nombre = '" + nombre + "'")
# Se ejecuta:  ... DONDE nombre = 'x' O '1'='1'   → ¡devuelve TODOS los clientes!
```

Eso se llama **inyección SQL** y es uno de los fallos de seguridad más comunes del mundo.
Usa `?` y pasa los valores aparte; AstroDB los escapa de forma segura:

```python
filas = con.consultar(
    "SELECCIONAR nombre, precio DE productos DONDE precio > ? ORDENAR POR precio DESC",
    [50],
)
for fila in filas:
    print(fila)
```

```text
{'nombre': 'Portátil 14"', 'precio': Decimal('799.00')}
{'nombre': 'Teclado mecánico', 'precio': Decimal('89.50')}
{'nombre': 'Cafetera', 'precio': Decimal('59.00')}
```

Los valores llegan como tipos de Python: `ENTERO` → `int`, `DECIMAL` → `decimal.Decimal`,
`DOBLE`/`FLOTANTE` → `float`, `NULO` → `None`, y `CADENA`/`TEXTO` → `str`. Las fechas y horas
llegan como texto (`'2024-06-01'`, `'2024-06-01 10:30:00'`, `'12:00:00'`); si las necesitas
como objetos, usa `datetime.date.fromisoformat(...)`.

> En el conector de MariaDB para Python se usa también `?`. En `pymysql` y
> `mysql-connector` se usa `%s`. La idea es la misma.

### Errores

Todos los errores son de la clase `astrodb.ErrorAstro`, con el mismo código que daría MariaDB:

```python
try:
    con.ejecutar("INSERTAR EN categorias (nombre) VALORES ('Libros')")
except astrodb.ErrorAstro as e:
    print(e.codigo, e.estado, e.mensaje)
```

```text
1062 23000 Entrada duplicada 'Libros' para la clave 'nombre'
```

### Transacciones desde Python

```python
def crear_pedido(con, cliente_id, producto_id, cantidad):
    con.ejecutar("INICIAR TRANSACCION")
    try:
        con.ejecutar("INSERTAR EN pedidos (cliente_id, fecha) VALORES (?, FECHA_ACTUAL())",
                     [cliente_id])
        precio = con.consultar("SELECCIONAR precio DE productos DONDE id = ?",
                               [producto_id])[0]["precio"]
        con.ejecutar("INSERTAR EN lineas_pedido VALORES (ULTIMO_ID_INSERTADO(), ?, ?, ?)",
                     [producto_id, cantidad, precio])
        con.ejecutar("ACTUALIZAR productos ESTABLECER stock = stock - ? DONDE id = ?",
                     [cantidad, producto_id])
        con.ejecutar("CONFIRMAR")
    except Exception:
        con.ejecutar("REVERTIR")
        raise
```

Si cualquier paso falla (el cliente no existe, el producto no existe...), se revierte todo y
la base de datos queda como estaba.

### Traducir a MariaDB desde Python

```python
>>> astrodb.a_mariadb("SELECCIONAR nombre DE clientes DONDE ciudad = 'Madrid'")
"SELECT nombre FROM clientes WHERE ciudad = 'Madrid';"
```

Muy útil si escribes un programa en AstroDB y luego quieres pasarlo a un MariaDB real.

← [Transacciones](14-Transacciones.md) · Siguiente: [Copias de seguridad →](16-Copias-de-seguridad.md)
