# 16. Copias de seguridad

Haz copias de seguridad **antes** de necesitarlas. En MariaDB la herramienta clásica es
`mariadb-dump` (antes `mysqldump`): genera un archivo `.sql` con todas las sentencias que hacen
falta para volver a crear las tablas y sus datos. AstroDB trae `astrodb-volcado`, que hace lo
mismo.

| AstroDB                                        | MariaDB                                     |
|------------------------------------------------|---------------------------------------------|
| `astrodb-volcado tienda > copia.sql`           | `mariadb-dump tienda > copia.sql`           |
| `astrodb-volcado tienda -o copia.sql`          | `mariadb-dump tienda -r copia.sql`          |
| `astrodb-volcado tienda otra_bd`               | `mariadb-dump --databases tienda otra_bd`   |
| `astrodb-volcado --todas`                      | `mariadb-dump --all-databases`              |
| `astrodb-volcado --sin-datos tienda`           | `mariadb-dump --no-data tienda`             |
| `astrodb-volcado --datos DIR ...`              | (se conecta al servidor)                    |
| `astrodb-volcado --ingles tienda`              | —                                           |
| `astrodb < copia.sql`                          | `mariadb < copia.sql`                       |

## Hacer una copia

```text
$ astrodb-volcado tienda -o copia.sql
```

El archivo es AstroSQL normal y legible:

```sql
-- Volcado de AstroDB 1.0.0-AstroDB
-- Fecha: 2024-07-20 11:03:32
-- Formato: AstroSQL (español)

-- Base de datos: tienda

CREAR BASE DE DATOS SI NO EXISTE tienda;
USAR tienda;

BORRAR VISTA SI EXISTE resumen_clientes;
BORRAR TABLA SI EXISTE lineas_pedido;
BORRAR TABLA SI EXISTE productos;
BORRAR TABLA SI EXISTE pedidos;
BORRAR TABLA SI EXISTE clientes;
BORRAR TABLA SI EXISTE categorias;

-- Estructura de la tabla `categorias`
CREAR TABLA categorias (
  id ENTERO NO NULO AUTO_INCREMENTO,
  nombre CADENA(50) NO NULO,
  CLAVE PRIMARIA (id),
  UNICO nombre (nombre)
);
-- Datos de `categorias`
INSERTAR EN categorias (id, nombre) VALORES (1, 'Informática'), (2, 'Hogar'), (3, 'Libros'), (4, 'Deportes');

-- ... y así con el resto de tablas y la vista
```

Fíjate en el **orden**: las tablas se borran de hijas a padres y se crean de padres a hijas
(primero `categorias` y `clientes`, al final `lineas_pedido`). Así las claves foráneas nunca
apuntan a una tabla que aún no existe. Las vistas se crean al final.

## Restaurar una copia

```text
$ astrodb < copia.sql
```

Como el volcado empieza con `BORRAR TABLA SI EXISTE`, restaurar **reemplaza** las tablas que
haya con lo que había en la copia. Cuidado: lo que hubieras cambiado después de la copia se
pierde.

Desde dentro de la consola también vale:

```sql
fuente copia.sql
```

## Pasar tu base de datos a un MariaDB de verdad

Con `--ingles`, el volcado sale en **SQL de MariaDB**, listo para cargarlo en un servidor
MariaDB o MySQL real:

```text
$ astrodb-volcado --ingles tienda -o tienda_mariadb.sql
$ mariadb < tienda_mariadb.sql
```

```mariadb
-- Database: tienda

CREATE DATABASE IF NOT EXISTS tienda;
USE tienda;

DROP VIEW IF EXISTS resumen_clientes;
DROP TABLE IF EXISTS lineas_pedido;
-- ...

-- Table structure `categorias`
CREATE TABLE categorias (
  id INT NOT NULL AUTO_INCREMENT,
  nombre VARCHAR(50) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE nombre (nombre)
);
-- Data for `categorias`
INSERT INTO categorias (id, nombre) VALUES (1, 'Informática'), (2, 'Hogar'), (3, 'Libros'), (4, 'Deportes');

-- ...
CREATE OR REPLACE VIEW resumen_clientes AS SELECT c.nombre, COUNT(DISTINCT p.id) AS pedidos, SUM(l.cantidad * l.precio_unidad) AS total_gastado FROM clientes AS c INNER JOIN pedidos AS p ON p.cliente_id = c.id INNER JOIN lineas_pedido AS l ON l.pedido_id = p.id GROUP BY c.nombre;
```

Es también una forma estupenda de **aprender**: crea tus tablas en español y mira cómo se
escribirían en inglés.

## Solo la estructura

`--sin-datos` genera solo los `CREAR TABLA`, sin filas. Sirve para documentar el diseño de la
base de datos o para crear una copia vacía para hacer pruebas.

## Copiar los archivos directamente

Los datos de AstroDB son archivos en `~/.astrodb/datos` (una carpeta por base de datos).
Puedes copiar esa carpeta **con el servidor parado** y ya tienes una copia. En MariaDB eso
también es posible (copiar el `datadir` con el servidor parado, o usar `mariadb-backup` con el
servidor en marcha), pero el volcado `.sql` es más seguro y portable.

## Buenas costumbres

- Haz copias **automáticas** y periódicas (por ejemplo, cada noche con `cron`).
- Guarda copias en **otro sitio** (otro disco, la nube...). Si el disco muere, se lleva los
  datos y la copia.
- **Prueba a restaurar** de vez en cuando. Una copia que nunca se ha probado no es una copia.

← [Cliente, servidor y Python](15-Cliente-servidor-y-Python.md) · Siguiente: [Errores frecuentes →](17-Errores-frecuentes.md)
