# 4. Bases de datos y tablas

## Bases de datos

| Acción                         | AstroDB                                     | MariaDB                                |
|--------------------------------|---------------------------------------------|----------------------------------------|
| Crear                          | `CREAR BASE DE DATOS tienda;`               | `CREATE DATABASE tienda;`              |
| Crear solo si no existe        | `CREAR BASE DE DATOS SI NO EXISTE tienda;`  | `CREATE DATABASE IF NOT EXISTS tienda;`|
| Ver todas                      | `MOSTRAR BASES DE DATOS;`                   | `SHOW DATABASES;`                      |
| Elegir la que vas a usar       | `USAR tienda;`                              | `USE tienda;`                          |
| ¿Cuál estoy usando?            | `SELECCIONAR BASE_DATOS();`                 | `SELECT DATABASE();`                   |
| Borrarla con todas sus tablas  | `BORRAR BASE DE DATOS tienda;`              | `DROP DATABASE tienda;`                |
| Borrar solo si existe          | `BORRAR BASE DE DATOS SI EXISTE tienda;`    | `DROP DATABASE IF EXISTS tienda;`      |

`ESQUEMA` es un sinónimo de `BASE DE DATOS`, igual que en MariaDB `SCHEMA` lo es de `DATABASE`:
`CREAR ESQUEMA tienda;`.

```text
AstroDB [(ninguna)]> CREAR BASE DE DATOS escuela;
Consulta OK, 1 fila afectada (0,00 seg)

AstroDB [(ninguna)]> CREAR BASE DE DATOS escuela;
ERROR 1007 (HY000): No se puede crear la base de datos 'escuela'; la base de datos ya existe
AstroDB [(ninguna)]> USAR escuela;
Base de datos cambiada
```

Si intentas crear una tabla sin haber elegido una base de datos:

```text
ERROR 1046 (3D000): No se ha seleccionado ninguna base de datos
```

> ⚠️ `BORRAR BASE DE DATOS` elimina **todas** sus tablas y datos sin preguntar. No hay papelera.

### ¿Cómo se guarda en disco?

Igual que MariaDB crea una carpeta por base de datos dentro de su directorio de datos,
AstroDB hace lo mismo. Cada tabla es un archivo JSON que puedes abrir para curiosear:

```text
~/.astrodb/datos/
└── tienda/
    ├── categorias.tabla.json
    ├── clientes.tabla.json
    ├── lineas_pedido.tabla.json
    ├── pedidos.tabla.json
    ├── productos.tabla.json
    └── _vistas.json
```

## Crear tablas: CREAR TABLA

```text
CREAR TABLA [SI NO EXISTE] nombre_tabla (
  columna1 TIPO [opciones],
  columna2 TIPO [opciones],
  ...
  [restricciones de tabla]
);
```

Opciones de columna:

| AstroDB                    | MariaDB                 | Significado                                    |
|----------------------------|-------------------------|------------------------------------------------|
| `NO NULO`                  | `NOT NULL`              | La columna siempre tiene que tener valor.      |
| `NULO`                     | `NULL`                  | Puede quedar vacía (es lo normal).             |
| `POR DEFECTO valor`        | `DEFAULT valor`         | Valor si no se indica otro al insertar.        |
| `AUTO_INCREMENTO`          | `AUTO_INCREMENT`        | Numeración automática 1, 2, 3...               |
| `CLAVE PRIMARIA`           | `PRIMARY KEY`           | Identifica cada fila; no se repite ni es nula. |
| `UNICO`                    | `UNIQUE`                | No puede repetirse.                            |
| `VERIFICAR (condición)`    | `CHECK (condición)`     | El valor debe cumplir la condición.            |
| `REFERENCIA tabla (col)`   | `REFERENCES tabla (col)`| Clave foránea hacia otra tabla.                |

Ejemplo:

```sql
CREAR TABLA empleados (
  id          ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  nombre      CADENA(100) NO NULO,
  email       CADENA(150) UNICO,
  salario     DECIMAL(10,2) NO NULO VERIFICAR (salario > 0),
  departamento CADENA(50) POR DEFECTO 'General',
  alta        FECHA_HORA POR DEFECTO AHORA()
);
```

```mariadb
CREATE TABLE empleados (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  nombre      VARCHAR(100) NOT NULL,
  email       VARCHAR(150) UNIQUE,
  salario     DECIMAL(10,2) NOT NULL CHECK (salario > 0),
  departamento VARCHAR(50) DEFAULT 'General',
  alta        DATETIME DEFAULT NOW()
);
```

Las restricciones se explican a fondo en [Restricciones y claves](12-Restricciones-y-claves.md).

### Nombres de tablas y columnas

* Pueden tener letras (con tildes y ñ), números, `_` y `$`: `año`, `precio_unidad`, `línea2`.
* No distinguen mayúsculas: `Clientes` y `clientes` son la misma tabla.
* Si quieres usar una palabra reservada o espacios, escríbelo entre **acentos graves** (`` ` ``):

```sql
CREAR TABLA `mi tabla` (`desc` TEXTO, `y` ENTERO);
```

Palabras reservadas de AstroDB: `SELECCIONAR DE DONDE INSERTAR VALORES ACTUALIZAR ESTABLECER
ELIMINAR CREAR BORRAR ALTERAR USAR MOSTRAR Y O NO NULO ES EN ENTRE PARECE EXISTE CASO CUANDO
ENTONCES SINO FIN COMO ORDENAR AGRUPAR TENIENDO LIMITE DESPLAZAR UNIR SOBRE UNION DISTINTO
VERDADERO FALSO INTERNA IZQUIERDA DERECHA CRUZADA ASC DESC ASCENDENTE DESCENDENTE DIV`.

## Ver la estructura

| Acción                          | AstroDB                         | MariaDB                         |
|---------------------------------|---------------------------------|---------------------------------|
| Listar tablas                   | `MOSTRAR TABLAS;`               | `SHOW TABLES;`                  |
| Listar tablas que empiecen por p| `MOSTRAR TABLAS PARECE 'p%';`   | `SHOW TABLES LIKE 'p%';`        |
| Columnas de una tabla           | `DESCRIBIR clientes;`           | `DESCRIBE clientes;`            |
| Lo mismo, otra forma            | `MOSTRAR COLUMNAS DE clientes;` | `SHOW COLUMNS FROM clientes;`   |
| La sentencia que crea la tabla  | `MOSTRAR CREAR TABLA clientes;` | `SHOW CREATE TABLE clientes;`   |
| Índices de la tabla             | `MOSTRAR INDICES DE clientes;`  | `SHOW INDEX FROM clientes;`     |

```text
AstroDB [escuela]> DESCRIBIR alumnos;
+--------+------------+------+-------+---------+-----------------+
| Campo  | Tipo       | Nulo | Clave | Defecto | Extra           |
+--------+------------+------+-------+---------+-----------------+
| id     | entero     | NO   | PRI   | NULL    | auto_incremento |
| nombre | cadena(50) | NO   |       | NULL    |                 |
| edad   | entero     | SI   |       | NULL    |                 |
+--------+------------+------+-------+---------+-----------------+
3 filas en el conjunto (0,00 seg)
```

En MariaDB las columnas se llaman `Field | Type | Null | Key | Default | Extra`.
En **Clave**, `PRI` es clave primaria, `UNI` es única y `MUL` es un índice que admite repetidos
(por ejemplo, una clave foránea).

```text
AstroDB [escuela]> MOSTRAR CREAR TABLA alumnos\G
*************************** 1. fila ***************************
      Tabla: alumnos
Crear Tabla: CREAR TABLA alumnos (
  id ENTERO NO NULO AUTO_INCREMENTO,
  nombre CADENA(50) NO NULO,
  edad ENTERO POR DEFECTO NULO,
  CLAVE PRIMARIA (id)
)
1 fila en el conjunto (0,00 seg)
```

## Cambiar una tabla: ALTERAR TABLA

`ALTERAR TABLA` (`ALTER TABLE`) cambia la estructura sin perder los datos. Puedes encadenar
varias acciones separadas por comas.

| Acción                               | AstroDB                                                     | MariaDB                                                |
|--------------------------------------|-------------------------------------------------------------|--------------------------------------------------------|
| Añadir columna (al final)            | `ALTERAR TABLA t AGREGAR COLUMNA c ENTERO;`                 | `ALTER TABLE t ADD COLUMN c INT;`                      |
| Añadir columna la primera            | `ALTERAR TABLA t AGREGAR COLUMNA c ENTERO PRIMERO;`         | `ALTER TABLE t ADD COLUMN c INT FIRST;`                |
| Añadir columna detrás de otra        | `ALTERAR TABLA t AGREGAR COLUMNA c ENTERO DESPUES b;`       | `ALTER TABLE t ADD COLUMN c INT AFTER b;`              |
| Borrar columna                       | `ALTERAR TABLA t BORRAR COLUMNA c;`                         | `ALTER TABLE t DROP COLUMN c;`                         |
| Cambiar tipo u opciones              | `ALTERAR TABLA t MODIFICAR COLUMNA c CADENA(200) NO NULO;`  | `ALTER TABLE t MODIFY COLUMN c VARCHAR(200) NOT NULL;` |
| Renombrar y cambiar a la vez         | `ALTERAR TABLA t CAMBIAR COLUMNA viejo nuevo ENTERO;`       | `ALTER TABLE t CHANGE COLUMN viejo nuevo INT;`         |
| Renombrar columna                    | `ALTERAR TABLA t RENOMBRAR COLUMNA a A b;`                  | `ALTER TABLE t RENAME COLUMN a TO b;`                  |
| Renombrar la tabla                   | `ALTERAR TABLA t RENOMBRAR A t2;`                           | `ALTER TABLE t RENAME TO t2;`                          |
| Añadir restricción                   | `ALTERAR TABLA t AGREGAR UNICO (email);`                    | `ALTER TABLE t ADD UNIQUE (email);`                    |
| Quitar restricción                   | `ALTERAR TABLA t BORRAR RESTRICCION nombre;`                | `ALTER TABLE t DROP CONSTRAINT nombre;`                |
| Quitar la clave primaria             | `ALTERAR TABLA t BORRAR CLAVE PRIMARIA;`                    | `ALTER TABLE t DROP PRIMARY KEY;`                      |

```text
AstroDB [escuela]> ALTERAR TABLA alumnos AGREGAR COLUMNA email CADENA(100) DESPUES nombre;
Consulta OK, 0 filas afectadas (0,00 seg)
Registros: 2  Duplicados: 0  Advertencias: 0

AstroDB [escuela]> SELECCIONAR * DE alumnos;
+----+--------+-------+------+
| id | nombre | email | edad |
+----+--------+-------+------+
|  1 | Ana    | NULL  |   21 |
|  2 | Luis   | NULL  |   22 |
+----+--------+-------+------+
2 filas en el conjunto (0,00 seg)
```

Las filas que ya existían reciben el valor `POR DEFECTO` de la nueva columna, o `NULO` si no
tiene. Si la columna es `NO NULO` sin valor por defecto, reciben el valor "vacío" del tipo
(0, `''`...), igual que en MariaDB.

Al `MODIFICAR` una columna, los datos existentes se convierten al nuevo tipo. Si alguno no cabe,
la sentencia falla y la tabla queda como estaba:

```sql
ALTERAR TABLA alumnos MODIFICAR COLUMNA nombre CADENA(2);
-- ERROR 1406 (22001): Datos demasiado largos para la columna 'nombre' en la fila 1
```

## Renombrar, vaciar y borrar tablas

| Acción                                 | AstroDB                               | MariaDB                           |
|----------------------------------------|---------------------------------------|-----------------------------------|
| Renombrar                              | `RENOMBRAR TABLA alumnos A estudiantes;` | `RENAME TABLE alumnos TO estudiantes;` |
| Vaciar (borrar todas las filas)        | `VACIAR TABLA alumnos;`               | `TRUNCATE TABLE alumnos;`         |
| Borrar la tabla                        | `BORRAR TABLA alumnos;`               | `DROP TABLE alumnos;`             |
| Borrar si existe                       | `BORRAR TABLA SI EXISTE alumnos;`     | `DROP TABLE IF EXISTS alumnos;`   |

### ELIMINAR vs VACIAR vs BORRAR

| Sentencia                        | Qué hace                                                   | MariaDB          |
|----------------------------------|------------------------------------------------------------|------------------|
| `ELIMINAR DE t DONDE ...`        | Quita **algunas filas** (las que cumplen la condición).    | `DELETE`         |
| `ELIMINAR DE t`                  | Quita **todas las filas**, una a una. El contador `AUTO_INCREMENTO` sigue donde estaba. | `DELETE` |
| `VACIAR TABLA t`                 | Quita todas las filas de golpe y **reinicia** el `AUTO_INCREMENTO` a 1. | `TRUNCATE` |
| `BORRAR TABLA t`                 | Destruye la tabla: estructura y datos.                     | `DROP`           |

← [Tipos de datos](03-Tipos-de-datos.md) · Siguiente: [Insertar, actualizar y eliminar →](05-Insertar-actualizar-eliminar.md)
