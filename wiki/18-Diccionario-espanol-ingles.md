# 18. Diccionario español ↔ inglés

Todo AstroSQL con su equivalente en MariaDB, en un solo sitio. Al final hay una
[tabla inversa inglés → español](#de-inglés-a-español) para cuando sabes el comando en inglés
y quieres saber cómo se dice en AstroDB.

> Las palabras clave **no distinguen mayúsculas ni tildes**: `SELECCIONAR`, `seleccionar` y
> `Seleccionar` son lo mismo; `ÚNICO` = `UNICO`, `ÍNDICE` = `INDICE`, `TRANSACCIÓN` =
> `TRANSACCION`. En la wiki se escriben en mayúsculas y sin tilde por costumbre.
>
> En la consola: `traducir <sentencia>` traduce sin ejecutar y `\ingles` muestra el
> equivalente MariaDB de todo lo que ejecutes.

## Consultas

| AstroDB                    | MariaDB              |
|----------------------------|----------------------|
| `SELECCIONAR`              | `SELECT`             |
| `DISTINTO`                 | `DISTINCT`           |
| `DE`                       | `FROM`               |
| `DONDE`                    | `WHERE`              |
| `COMO`                     | `AS`                 |
| `AGRUPAR POR`              | `GROUP BY`           |
| `TENIENDO`                 | `HAVING`             |
| `ORDENAR POR`              | `ORDER BY`           |
| `ASC` / `ASCENDENTE`       | `ASC`                |
| `DESC` / `DESCENDENTE`     | `DESC`               |
| `LIMITE n`                 | `LIMIT n`            |
| `DESPLAZAR n`              | `OFFSET n`           |
| `UNION` / `UNION TODO`     | `UNION` / `UNION ALL`|

## Uniones (JOIN)

| AstroDB                        | MariaDB                   |
|--------------------------------|---------------------------|
| `UNIR` / `UNIR INTERNA`        | `JOIN` / `INNER JOIN`     |
| `UNIR IZQUIERDA`               | `LEFT JOIN`               |
| `UNIR DERECHA`                 | `RIGHT JOIN`              |
| `UNIR CRUZADA`                 | `CROSS JOIN`              |
| `SOBRE`                        | `ON`                      |

## Operadores y valores

| AstroDB                     | MariaDB                    |
|-----------------------------|----------------------------|
| `Y`                         | `AND` (`&&`)               |
| `O`                         | `OR` (`\|\|`)              |
| `NO`                        | `NOT`                      |
| `NULO`                      | `NULL`                     |
| `VERDADERO` / `FALSO`       | `TRUE` / `FALSE`           |
| `ES NULO` / `NO ES NULO`    | `IS NULL` / `IS NOT NULL`  |
| `EN (...)` / `NO EN (...)`  | `IN (...)` / `NOT IN (...)`|
| `ENTRE a Y b`               | `BETWEEN a AND b`          |
| `PARECE` / `NO PARECE`      | `LIKE` / `NOT LIKE`        |
| `EXISTE` / `NO EXISTE`      | `EXISTS` / `NOT EXISTS`    |
| `CASO CUANDO ... ENTONCES ... SINO ... FIN` | `CASE WHEN ... THEN ... ELSE ... END` |
| `CONVERTIR(x COMO tipo)`    | `CAST(x AS type)`          |
| `DIV`                       | `DIV`                      |
| `=`, `<>`, `!=`, `<`, `<=`, `>`, `>=`, `+`, `-`, `*`, `/`, `%` | igual |

## Modificar datos

| AstroDB                                | MariaDB                          |
|----------------------------------------|----------------------------------|
| `INSERTAR EN t (...) VALORES (...)`    | `INSERT INTO t (...) VALUES (...)` |
| `INSERTAR IGNORAR EN ...`              | `INSERT IGNORE INTO ...`         |
| `INSERTAR EN t SELECCIONAR ...`        | `INSERT INTO t SELECT ...`       |
| `ACTUALIZAR t ESTABLECER c = v`        | `UPDATE t SET c = v`             |
| `ELIMINAR DE t`                        | `DELETE FROM t`                  |
| `VACIAR TABLA t`                       | `TRUNCATE TABLE t`               |
| `POR DEFECTO` (como valor)             | `DEFAULT`                        |

## Bases de datos y tablas

| AstroDB                                    | MariaDB                            |
|--------------------------------------------|------------------------------------|
| `CREAR BASE DE DATOS` / `CREAR ESQUEMA`    | `CREATE DATABASE` / `CREATE SCHEMA`|
| `BORRAR BASE DE DATOS`                     | `DROP DATABASE`                    |
| `SI NO EXISTE` / `SI EXISTE`               | `IF NOT EXISTS` / `IF EXISTS`      |
| `USAR`                                     | `USE`                              |
| `CREAR TABLA`                              | `CREATE TABLE`                     |
| `BORRAR TABLA`                             | `DROP TABLE`                       |
| `RENOMBRAR TABLA a A b`                    | `RENAME TABLE a TO b`              |
| `ALTERAR TABLA`                            | `ALTER TABLE`                      |
| `AGREGAR [COLUMNA]`                        | `ADD [COLUMN]`                     |
| `BORRAR [COLUMNA]`                         | `DROP [COLUMN]`                    |
| `MODIFICAR [COLUMNA]`                      | `MODIFY [COLUMN]`                  |
| `CAMBIAR [COLUMNA]`                        | `CHANGE [COLUMN]`                  |
| `RENOMBRAR COLUMNA a A b`                  | `RENAME COLUMN a TO b`             |
| `RENOMBRAR A`                              | `RENAME TO`                        |
| `PRIMERO` / `DESPUES col`                  | `FIRST` / `AFTER col`              |

## Restricciones

| AstroDB                         | MariaDB                    |
|---------------------------------|----------------------------|
| `NO NULO`                       | `NOT NULL`                 |
| `POR DEFECTO`                   | `DEFAULT`                  |
| `AUTO_INCREMENTO`               | `AUTO_INCREMENT`           |
| `CLAVE PRIMARIA`                | `PRIMARY KEY`              |
| `UNICO`                         | `UNIQUE`                   |
| `CLAVE FORANEA`                 | `FOREIGN KEY`              |
| `REFERENCIA`                    | `REFERENCES`               |
| `AL ELIMINAR` / `AL ACTUALIZAR` | `ON DELETE` / `ON UPDATE`  |
| `CASCADA`                       | `CASCADE`                  |
| `RESTRINGIR`                    | `RESTRICT`                 |
| `ESTABLECER NULO`               | `SET NULL`                 |
| `NO ACCION` / `SIN ACCION`      | `NO ACTION`                |
| `VERIFICAR`                     | `CHECK`                    |
| `RESTRICCION`                   | `CONSTRAINT`               |

## Índices y vistas

| AstroDB                              | MariaDB                         |
|--------------------------------------|---------------------------------|
| `INDICE` / `CLAVE` (en `CREAR TABLA`)| `INDEX` / `KEY`                 |
| `CREAR INDICE i SOBRE t (c)`         | `CREATE INDEX i ON t (c)`       |
| `CREAR INDICE UNICO i SOBRE t (c)`   | `CREATE UNIQUE INDEX i ON t (c)`|
| `BORRAR INDICE i SOBRE t`            | `DROP INDEX i ON t`             |
| `CREAR VISTA v COMO ...`             | `CREATE VIEW v AS ...`          |
| `CREAR O REEMPLAZAR VISTA`           | `CREATE OR REPLACE VIEW`        |
| `BORRAR VISTA`                       | `DROP VIEW`                     |

## Información

| AstroDB                          | MariaDB                     |
|----------------------------------|-----------------------------|
| `MOSTRAR BASES DE DATOS`         | `SHOW DATABASES`            |
| `MOSTRAR TABLAS`                 | `SHOW TABLES`               |
| `MOSTRAR COLUMNAS DE t`          | `SHOW COLUMNS FROM t`       |
| `DESCRIBIR t`                    | `DESCRIBE t` / `DESC t`     |
| `MOSTRAR INDICES DE t`           | `SHOW INDEX FROM t`         |
| `MOSTRAR CREAR TABLA t`          | `SHOW CREATE TABLE t`       |
| `MOSTRAR CREAR VISTA v`          | `SHOW CREATE VIEW v`        |
| `MOSTRAR CREAR BASE DE DATOS b`  | `SHOW CREATE DATABASE b`    |

## Transacciones

| AstroDB                     | MariaDB                          |
|-----------------------------|----------------------------------|
| `INICIAR TRANSACCION`       | `START TRANSACTION` / `BEGIN`    |
| `CONFIRMAR`                 | `COMMIT`                         |
| `REVERTIR` / `DESHACER`     | `ROLLBACK`                       |

## Tipos de datos

| AstroDB                              | MariaDB               |
|--------------------------------------|-----------------------|
| `ENTERO`                             | `INT`                 |
| `ENTERO_GRANDE` (`ENTERO_LARGO`)     | `BIGINT`              |
| `DECIMAL(p,e)` (`NUMERICO`)          | `DECIMAL(p,s)`        |
| `FLOTANTE`                           | `FLOAT`               |
| `DOBLE` (`REAL`)                     | `DOUBLE`              |
| `CADENA(n)`                          | `VARCHAR(n)`          |
| `TEXTO`                              | `TEXT`                |
| `BOOLEANO` (`LOGICO`, `BOOL`)        | `BOOLEAN`             |
| `FECHA`                              | `DATE`                |
| `FECHA_HORA`                         | `DATETIME`            |
| `HORA`                               | `TIME`                |
| `ENUMERADO('a','b')`                 | `ENUM('a','b')`       |

## Funciones

| AstroDB                | MariaDB          | | AstroDB               | MariaDB           |
|------------------------|------------------|-|-----------------------|-------------------|
| `CONTAR`               | `COUNT`          | | `ABSOLUTO`            | `ABS`             |
| `SUMAR`                | `SUM`            | | `REDONDEAR`           | `ROUND`           |
| `PROMEDIO`             | `AVG`            | | `TRUNCAR`             | `TRUNCATE`        |
| `MINIMO`               | `MIN`            | | `TECHO`               | `CEIL`            |
| `MAXIMO`               | `MAX`            | | `PISO`                | `FLOOR`           |
| `GRUPO_CONCATENAR`     | `GROUP_CONCAT`   | | `POTENCIA`            | `POW`             |
| `MAYUSCULAS`           | `UPPER`          | | `RAIZ`                | `SQRT`            |
| `MINUSCULAS`           | `LOWER`          | | `MODULO`              | `MOD`             |
| `LONGITUD`             | `CHAR_LENGTH`    | | `ALEATORIO`           | `RAND`            |
| `CONCATENAR`           | `CONCAT`         | | `PI`                  | `PI`              |
| `CONCATENAR_SEP`       | `CONCAT_WS`      | | `SIGNO`               | `SIGN`            |
| `SUBCADENA`            | `SUBSTRING`      | | `AHORA`               | `NOW`             |
| `IZQUIERDA`            | `LEFT`           | | `FECHA_ACTUAL`        | `CURDATE`         |
| `DERECHA`              | `RIGHT`          | | `HORA_ACTUAL`         | `CURTIME`         |
| `RECORTAR`             | `TRIM`           | | `FECHA`               | `DATE`            |
| `RECORTAR_IZQ`         | `LTRIM`          | | `AÑO` / `ANIO`        | `YEAR`            |
| `RECORTAR_DER`         | `RTRIM`          | | `MES`                 | `MONTH`           |
| `REEMPLAZAR`           | `REPLACE`        | | `DIA`                 | `DAY`             |
| `INVERTIR`             | `REVERSE`        | | `HORA`                | `HOUR`            |
| `REPETIR`              | `REPEAT`         | | `MINUTO`              | `MINUTE`          |
| `POSICION`             | `LOCATE`         | | `SEGUNDO`             | `SECOND`          |
| `RELLENAR_IZQ`         | `LPAD`           | | `DIA_SEMANA`          | `DAYOFWEEK`       |
| `RELLENAR_DER`         | `RPAD`           | | `NOMBRE_DIA`          | `DAYNAME`         |
| `SI`                   | `IF`             | | `NOMBRE_MES`          | `MONTHNAME`       |
| `SI_NULO`              | `IFNULL`         | | `DIFERENCIA_DIAS`     | `DATEDIFF`        |
| `COALESCER`            | `COALESCE`       | | `SUMAR_DIAS`          | `ADDDATE`         |
| `NULO_SI`              | `NULLIF`         | | `FORMATO_FECHA`       | `DATE_FORMAT`     |
| `BASE_DATOS`           | `DATABASE`       | | `ULTIMO_ID_INSERTADO` | `LAST_INSERT_ID`  |
| `VERSION`              | `VERSION`        | |                       |                   |

Los detalles de cada función están en [Funciones](08-Funciones.md).

## Herramientas

| AstroDB              | MariaDB                    |
|----------------------|----------------------------|
| `astrodb`            | `mariadb` (`mysql`)        |
| `astrodb-servidor`   | `mariadbd` (`mysqld`)      |
| `astrodb-volcado`    | `mariadb-dump` (`mysqldump`) |
| puerto 3307          | puerto 3306                |

## De inglés a español

| MariaDB             | AstroDB                 | | MariaDB              | AstroDB                    |
|---------------------|-------------------------|-|----------------------|----------------------------|
| `ADD`               | `AGREGAR`               | | `INSERT INTO`        | `INSERTAR EN`              |
| `AFTER`             | `DESPUES`               | | `INT`                | `ENTERO`                   |
| `ALTER TABLE`       | `ALTERAR TABLA`         | | `IS NULL`            | `ES NULO`                  |
| `AND`               | `Y`                     | | `JOIN`               | `UNIR`                     |
| `AS`                | `COMO`                  | | `LEFT JOIN`          | `UNIR IZQUIERDA`           |
| `AUTO_INCREMENT`    | `AUTO_INCREMENTO`       | | `LIKE`               | `PARECE`                   |
| `BETWEEN`           | `ENTRE`                 | | `LIMIT`              | `LIMITE`                   |
| `BIGINT`            | `ENTERO_GRANDE`         | | `MODIFY`             | `MODIFICAR`                |
| `BOOLEAN`           | `BOOLEANO`              | | `NOT`                | `NO`                       |
| `CASCADE`           | `CASCADA`               | | `NOT NULL`           | `NO NULO`                  |
| `CASE`              | `CASO`                  | | `NULL`               | `NULO`                     |
| `CAST`              | `CONVERTIR`             | | `OFFSET`             | `DESPLAZAR`                |
| `CHANGE`            | `CAMBIAR`               | | `ON`                 | `SOBRE`                    |
| `CHECK`             | `VERIFICAR`             | | `ON DELETE`          | `AL ELIMINAR`              |
| `COMMIT`            | `CONFIRMAR`             | | `ON UPDATE`          | `AL ACTUALIZAR`            |
| `CONSTRAINT`        | `RESTRICCION`           | | `OR`                 | `O`                        |
| `CREATE`            | `CREAR`                 | | `ORDER BY`           | `ORDENAR POR`              |
| `CROSS JOIN`        | `UNIR CRUZADA`          | | `PRIMARY KEY`        | `CLAVE PRIMARIA`           |
| `DATABASE`          | `BASE DE DATOS`         | | `REFERENCES`         | `REFERENCIA`               |
| `DATE`              | `FECHA`                 | | `RENAME`             | `RENOMBRAR`                |
| `DATETIME`          | `FECHA_HORA`            | | `RESTRICT`           | `RESTRINGIR`               |
| `DEFAULT`           | `POR DEFECTO`           | | `RIGHT JOIN`         | `UNIR DERECHA`             |
| `DELETE FROM`       | `ELIMINAR DE`           | | `ROLLBACK`           | `REVERTIR`                 |
| `DESCRIBE`          | `DESCRIBIR`             | | `SELECT`             | `SELECCIONAR`              |
| `DISTINCT`          | `DISTINTO`              | | `SET`                | `ESTABLECER`               |
| `DOUBLE`            | `DOBLE`                 | | `SET NULL`           | `ESTABLECER NULO`          |
| `DROP`              | `BORRAR`                | | `SHOW`               | `MOSTRAR`                  |
| `ELSE`              | `SINO`                  | | `START TRANSACTION`  | `INICIAR TRANSACCION`      |
| `END`               | `FIN`                   | | `TABLE`              | `TABLA`                    |
| `ENUM`              | `ENUMERADO`             | | `TEXT`               | `TEXTO`                    |
| `EXISTS`            | `EXISTE`                | | `THEN`               | `ENTONCES`                 |
| `FALSE`             | `FALSO`                 | | `TIME`               | `HORA`                     |
| `FIRST`             | `PRIMERO`               | | `TO`                 | `A`                        |
| `FLOAT`             | `FLOTANTE`              | | `TRUE`               | `VERDADERO`                |
| `FOREIGN KEY`       | `CLAVE FORANEA`         | | `TRUNCATE`           | `VACIAR`                   |
| `FROM`              | `DE`                    | | `UNION ALL`          | `UNION TODO`               |
| `GROUP BY`          | `AGRUPAR POR`           | | `UNIQUE`             | `UNICO`                    |
| `HAVING`            | `TENIENDO`              | | `UPDATE`             | `ACTUALIZAR`               |
| `IF EXISTS`         | `SI EXISTE`             | | `USE`                | `USAR`                     |
| `IGNORE`            | `IGNORAR`               | | `VALUES`             | `VALORES`                  |
| `IN`                | `EN`                    | | `VARCHAR`            | `CADENA`                   |
| `INDEX`             | `INDICE`                | | `VIEW`               | `VISTA`                    |
| `INNER JOIN`        | `UNIR INTERNA`          | | `WHEN`               | `CUANDO`                   |
|                     |                         | | `WHERE`              | `DONDE`                    |

← [Errores frecuentes](17-Errores-frecuentes.md) · Siguiente: [Ejercicios →](19-Ejercicios.md)
