# 2. Instalación y primeros pasos

## Instalación

AstroDB está escrito en **Python 3.8 o superior** y no necesita ninguna otra dependencia.

```text
git clone https://github.com/AstroSoftwareMoon/AstroDB.git
cd AstroDB
pip install .
```

Esto instala tres programas:

| AstroDB            | Equivalente en MariaDB | Para qué sirve                              |
|--------------------|------------------------|---------------------------------------------|
| `astrodb`          | `mariadb` (o `mysql`)  | El cliente: escribes sentencias y ves resultados. |
| `astrodb-servidor` | `mariadbd`             | El servidor de red (opcional).              |
| `astrodb-volcado`  | `mariadb-dump`         | Copias de seguridad en un archivo `.sql`.   |

Si no quieres instalar nada, puedes ejecutarlo directamente desde la carpeta del proyecto:

```text
python -m astrodb
```

### ¿Dónde se guardan los datos?

Por defecto, en la carpeta `~/.astrodb/datos` (MariaDB usa `/var/lib/mysql`). Puedes elegir
otra con `--datos` o con la variable de entorno `ASTRODB_DATOS`:

```text
astrodb --datos ./misdatos
```

## Abrir el cliente

```text
$ astrodb
Bienvenido al monitor de AstroDB.  Las sentencias terminan con ; o \g.
Versión del servidor: 1.0.0-AstroDB (local, datos en /home/ana/.astrodb/datos)

AstroDB es un clon educativo de MariaDB con el lenguaje SQL en español.

Escribe 'ayuda;' o '\h' para ver la ayuda. Escribe '\c' para descartar la sentencia actual.
Escribe '\ingles' para ver cómo se escribe cada sentencia en MariaDB.

AstroDB [(ninguna)]>
```

Compáralo con MariaDB:

```text
$ mariadb -u root -p
Welcome to the MariaDB monitor.  Commands end with ; or \g.
...
MariaDB [(none)]>
```

Entre corchetes aparece la base de datos que estás usando; `(ninguna)` significa que todavía
no has elegido ninguna (en MariaDB, `(none)`).

### Reglas básicas al escribir

* Cada sentencia **termina en punto y coma** `;`. Si pulsas Intro antes, el cliente muestra
  `->` y espera a que sigas escribiendo.
* Las palabras clave **no distinguen mayúsculas ni tildes**: `SELECCIONAR` y `seleccionar`
  son lo mismo, igual que `TRANSACCIÓN` y `TRANSACCION` o `ÍNDICE` e `INDICE`. Por costumbre
  se escriben en MAYÚSCULAS.
* Los textos van entre comillas simples: `'Madrid'`.
* Los comentarios empiezan por `-- ` (hasta el final de la línea) o van entre `/* */`.

### Comandos del propio cliente

Estos comandos no son SQL; los entiende el cliente y no necesitan `;`:

| AstroDB            | Atajo | MariaDB       | Qué hace                                         |
|--------------------|-------|---------------|--------------------------------------------------|
| `ayuda [tema]`     | `\h`  | `help`        | Muestra la ayuda (prueba `ayuda UNIR`).          |
| `salir`            | `\q`  | `exit`        | Sale del cliente.                                |
| `estado`           | `\s`  | `status`      | Información de la conexión.                      |
| `fuente archivo`   | `\.`  | `source`      | Ejecuta un archivo `.sql`.                       |
| `traducir <sql>`   | `\t`  | —             | Muestra cómo se escribe `<sql>` en MariaDB.      |
| `\ingles`          |       | —             | Muestra el equivalente MariaDB de cada sentencia.|
| `\c`               |       | `\c`          | Descarta la sentencia que estás escribiendo.     |
| `\G` (al final)    |       | `\G`          | Muestra el resultado en vertical.                |

## Tu primera sesión

Vamos a crear una base de datos, una tabla, meter datos y consultarlos.

```text
AstroDB [(ninguna)]> CREAR BASE DE DATOS escuela;
Consulta OK, 1 fila afectada (0,00 seg)

AstroDB [(ninguna)]> MOSTRAR BASES DE DATOS;
+---------------+
| Base de datos |
+---------------+
| escuela       |
+---------------+
1 fila en el conjunto (0,00 seg)

AstroDB [(ninguna)]> USAR escuela;
Base de datos cambiada

AstroDB [escuela]> CREAR TABLA alumnos (
    ->   id     ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
    ->   nombre CADENA(50) NO NULO,
    ->   edad   ENTERO
    -> );
Consulta OK, 0 filas afectadas (0,00 seg)

AstroDB [escuela]> INSERTAR EN alumnos (nombre, edad) VALORES ('Ana', 20), ('Luis', 22), ('Marta', 19);
Consulta OK, 3 filas afectadas (0,00 seg)
Registros: 3  Duplicados: 0  Advertencias: 0

AstroDB [escuela]> SELECCIONAR * DE alumnos;
+----+--------+------+
| id | nombre | edad |
+----+--------+------+
|  1 | Ana    |   20 |
|  2 | Luis   |   22 |
|  3 | Marta  |   19 |
+----+--------+------+
3 filas en el conjunto (0,00 seg)

AstroDB [escuela]> SELECCIONAR nombre DE alumnos DONDE edad > 19;
+--------+
| nombre |
+--------+
| Ana    |
| Luis   |
+--------+
2 filas en el conjunto (0,00 seg)
```

Lo mismo en MariaDB:

```mariadb
CREATE DATABASE escuela;
SHOW DATABASES;
USE escuela;
CREATE TABLE alumnos (
  id     INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(50) NOT NULL,
  edad   INT
);
INSERT INTO alumnos (nombre, edad) VALUES ('Ana', 20), ('Luis', 22), ('Marta', 19);
SELECT * FROM alumnos;
SELECT nombre FROM alumnos WHERE edad > 19;
```

Fíjate en que **no indicamos el `id`** al insertar: como es `AUTO_INCREMENTO`, la base de datos
le da el siguiente número automáticamente (1, 2, 3...).

## Cargar la base de datos de ejemplo

El resto de la wiki usa la base de datos `tienda`. Cárgala desde la terminal:

```text
astrodb < ejemplos/tienda.sql
astrodb tienda
```

o desde dentro del cliente:

```text
AstroDB [(ninguna)]> fuente ejemplos/tienda.sql
AstroDB [tienda]>
```

## Ejecutar sentencias sin entrar al cliente

```text
$ astrodb tienda -e "SELECCIONAR CONTAR(*) DE clientes;"
+-----------+
| CONTAR(*) |
+-----------+
|         6 |
+-----------+
1 fila en el conjunto (0,00 seg)
```

Con `-B` (modo por lotes) el resultado sale separado por tabuladores, ideal para otros programas:

```text
$ astrodb tienda -B -e "SELECCIONAR id, nombre DE categorias;"
id	nombre
1	Informática
2	Hogar
3	Libros
4	Deportes
```

## Ver la traducción a MariaDB mientras aprendes

![La consola de AstroDB con el modo \ingles activado](../docs/img/consola.png)

```text
AstroDB [tienda]> \ingles
Equivalente MariaDB: ACTIVADO
AstroDB [tienda]> SELECCIONAR nombre, precio
    -> DE productos
    -> DONDE precio > 50;
-- MariaDB: SELECT nombre, precio FROM productos WHERE precio > 50;
+------------------+--------+
| nombre           | precio |
+------------------+--------+
| Portátil 14"     | 799.00 |
| Teclado mecánico |  89.50 |
| Cafetera         |  59.00 |
+------------------+--------+
3 filas en el conjunto (0,00 seg)
```

Y si te equivocas y escribes en inglés, AstroDB te da una pista:

```text
AstroDB [tienda]> SELECT * FROM clientes;
ERROR 1064 (42000): Tienes un error en tu sintaxis AstroSQL; consulta la wiki de AstroDB para ver
la sintaxis correcta cerca de 'SELECT * FROM clientes' en la línea 1 (Pista: en AstroDB se escribe
SELECCIONAR en lugar de SELECT)
```

← [¿Qué es una base de datos?](01-Que-es-una-base-de-datos.md) · Siguiente: [Tipos de datos →](03-Tipos-de-datos.md)
