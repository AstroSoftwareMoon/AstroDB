# 8. Funciones

Una función recibe valores (sus **argumentos**, entre paréntesis) y devuelve un resultado:
`MAYUSCULAS('hola')` → `'HOLA'`. Casi todas devuelven `NULO` si algún argumento es `NULO`.

Las funciones de **agregación** (`CONTAR`, `SUMAR`, `PROMEDIO`, `MINIMO`, `MAXIMO`,
`GRUPO_CONCATENAR`) son especiales y tienen su propia página:
[Agrupar y agregar](09-Agrupar-y-agregar.md).

> Si escribes el nombre en inglés, AstroDB te avisa:
> `ERROR 1305 (42000): La FUNCION tienda.COUNT no existe (Pista: en AstroDB se escribe CONTAR en lugar de COUNT)`

## Funciones de texto

| AstroDB                           | MariaDB                    | Qué hace                                  | Ejemplo → resultado                         |
|-----------------------------------|----------------------------|-------------------------------------------|---------------------------------------------|
| `MAYUSCULAS(t)`                   | `UPPER(t)`                 | Pasa a mayúsculas                         | `MAYUSCULAS('Ana')` → `ANA`                 |
| `MINUSCULAS(t)`                   | `LOWER(t)`                 | Pasa a minúsculas                         | `MINUSCULAS('Ana')` → `ana`                 |
| `LONGITUD(t)`                     | `CHAR_LENGTH(t)`           | Número de caracteres                      | `LONGITUD('ñandú')` → `5`                   |
| `CONCATENAR(a, b, ...)`           | `CONCAT(a, b, ...)`        | Une textos (NULO si alguno es NULO)       | `CONCATENAR('a', 'b')` → `ab`               |
| `CONCATENAR_SEP(sep, a, b, ...)`  | `CONCAT_WS(sep, a, b, ...)`| Une con separador, saltando los NULO      | `CONCATENAR_SEP('-', 'a', NULO, 'c')` → `a-c` |
| `SUBCADENA(t, pos [, n])`         | `SUBSTRING(t, pos [, n])`  | Trozo desde `pos` (la 1ª es 1)            | `SUBCADENA('Base de datos', 6, 2)` → `de`   |
| `IZQUIERDA(t, n)`                 | `LEFT(t, n)`               | Primeros `n` caracteres                   | `IZQUIERDA('Madrid', 3)` → `Mad`            |
| `DERECHA(t, n)`                   | `RIGHT(t, n)`              | Últimos `n` caracteres                    | `DERECHA('Madrid', 3)` → `rid`              |
| `RECORTAR(t)`                     | `TRIM(t)`                  | Quita espacios de los extremos            | `RECORTAR('  hola ')` → `hola`              |
| `RECORTAR_IZQ(t)` / `RECORTAR_DER(t)` | `LTRIM(t)` / `RTRIM(t)` | Quita espacios de un lado                 |                                             |
| `REEMPLAZAR(t, de, a)`            | `REPLACE(t, from, to)`     | Sustituye un texto por otro               | `REEMPLAZAR('2024-06-01', '-', '/')` → `2024/06/01` |
| `INVERTIR(t)`                     | `REVERSE(t)`               | Da la vuelta al texto                     | `INVERTIR('roma')` → `amor`                 |
| `REPETIR(t, n)`                   | `REPEAT(t, n)`             | Repite `n` veces                          | `REPETIR('ja', 3)` → `jajaja`               |
| `POSICION(sub, t)`                | `LOCATE(sub, t)`           | Dónde aparece `sub` (0 si no está)        | `POSICION('de', 'Base de datos')` → `6`     |
| `RELLENAR_IZQ(t, n, r)`           | `LPAD(t, n, r)`            | Rellena por la izquierda hasta `n`        | `RELLENAR_IZQ('42', 5, '0')` → `00042`      |
| `RELLENAR_DER(t, n, r)`           | `RPAD(t, n, r)`            | Rellena por la derecha                    | `RELLENAR_DER('ab', 4, '.')` → `ab..`       |

Ejemplo práctico: mostrar cada cliente con su ciudad, o un aviso si no la tiene:

```sql
SELECCIONAR CONCATENAR(nombre, ' (', SI_NULO(ciudad, 'sin ciudad'), ')') COMO cliente DE clientes;
```

```mariadb
SELECT CONCAT(nombre, ' (', IFNULL(ciudad, 'sin ciudad'), ')') AS cliente FROM clientes;
```

```text
+--------------------------+
| cliente                  |
+--------------------------+
| Ana García (Madrid)      |
| Luis Pérez (Sevilla)     |
| Marta Sánchez (Madrid)   |
| Jorge Ruiz (Valencia)    |
| Lucía Romero (Barcelona) |
| Pablo Núñez (sin ciudad) |
+--------------------------+
```

## Funciones numéricas

| AstroDB              | MariaDB           | Qué hace                                 | Ejemplo → resultado          |
|----------------------|-------------------|------------------------------------------|------------------------------|
| `REDONDEAR(x [, d])` | `ROUND(x [, d])`  | Redondea a `d` decimales (0 si no se dice) | `REDONDEAR(19.456, 1)` → `19.5` |
| `TRUNCAR(x, d)`      | `TRUNCATE(x, d)`  | Corta a `d` decimales sin redondear      | `TRUNCAR(19.456, 1)` → `19.4` |
| `TECHO(x)`           | `CEIL(x)`         | Entero hacia arriba                      | `TECHO(4.1)` → `5`           |
| `PISO(x)`            | `FLOOR(x)`        | Entero hacia abajo                       | `PISO(4.9)` → `4`            |
| `ABSOLUTO(x)`        | `ABS(x)`          | Valor absoluto                           | `ABSOLUTO(-7)` → `7`         |
| `POTENCIA(x, y)`     | `POW(x, y)`       | x elevado a y                            | `POTENCIA(2, 10)` → `1024`   |
| `RAIZ(x)`            | `SQRT(x)`         | Raíz cuadrada                            | `RAIZ(16)` → `4`             |
| `MODULO(a, b)`       | `MOD(a, b)`       | Resto de a / b (igual que `a % b`)       | `MODULO(17, 5)` → `2`        |
| `SIGNO(x)`           | `SIGN(x)`         | −1, 0 o 1                                | `SIGNO(-3)` → `-1`           |
| `PI()`               | `PI()`            | El número π                              | `REDONDEAR(PI(), 4)` → `3.1416` |
| `ALEATORIO()`        | `RAND()`          | Número aleatorio entre 0 y 1             |                              |

`ORDENAR POR ALEATORIO() LIMITE 1` es un truco clásico para elegir una fila al azar.

## Funciones de fecha y hora

| AstroDB                      | MariaDB                    | Qué hace                                  | Ejemplo → resultado                    |
|------------------------------|----------------------------|-------------------------------------------|----------------------------------------|
| `AHORA()`                    | `NOW()`                    | Fecha y hora actuales                     | `2024-06-15 18:30:00`                  |
| `FECHA_ACTUAL()`             | `CURDATE()`                | Fecha de hoy                              | `2024-06-15`                           |
| `HORA_ACTUAL()`              | `CURTIME()`                | Hora actual                               | `18:30:00`                             |
| `FECHA(fh)`                  | `DATE(fh)`                 | Parte de fecha                            | `FECHA('2024-06-15 18:30:00')` → `2024-06-15` |
| `AÑO(f)` o `ANIO(f)`         | `YEAR(f)`                  | Año                                       | `AÑO('2024-06-15')` → `2024`           |
| `MES(f)`                     | `MONTH(f)`                 | Mes (1-12)                                | `6`                                    |
| `DIA(f)`                     | `DAY(f)`                   | Día del mes                               | `15`                                   |
| `HORA(h)` `MINUTO(h)` `SEGUNDO(h)` | `HOUR` `MINUTE` `SECOND` | Partes de la hora                       | `HORA('18:30:05')` → `18`              |
| `DIA_SEMANA(f)`              | `DAYOFWEEK(f)`             | 1 = domingo ... 7 = sábado                | `DIA_SEMANA('2024-06-15')` → `7`       |
| `NOMBRE_DIA(f)`              | `DAYNAME(f)`               | Nombre del día (en español)               | `sábado`                               |
| `NOMBRE_MES(f)`              | `MONTHNAME(f)`             | Nombre del mes (en español)               | `junio`                                |
| `DIFERENCIA_DIAS(a, b)`      | `DATEDIFF(a, b)`           | Días entre `b` y `a`                      | `DIFERENCIA_DIAS('2024-12-25', '2024-06-15')` → `193` |
| `SUMAR_DIAS(f, n)`           | `ADDDATE(f, n)`            | Suma (o resta) días                       | `SUMAR_DIAS('2024-06-15', 30)` → `2024-07-15` |
| `FORMATO_FECHA(f, formato)`  | `DATE_FORMAT(f, format)`   | Escribe la fecha a tu manera              | ver abajo                              |

> En MariaDB, `DAYNAME` y `MONTHNAME` devuelven los nombres en inglés (*Saturday*, *June*)
> salvo que cambies `lc_time_names` a `'es_ES'`. AstroDB los da siempre en español.

`FORMATO_FECHA` usa los mismos códigos que `DATE_FORMAT`:

| Código | Significa             | Código | Significa                 |
|--------|-----------------------|--------|---------------------------|
| `%Y`   | año (2024)            | `%H`   | hora 00-23                |
| `%y`   | año corto (24)        | `%i`   | minutos 00-59             |
| `%m`   | mes 01-12             | `%s`   | segundos 00-59            |
| `%d`   | día 01-31             | `%W`   | nombre del día (sábado)   |
| `%e`   | día 1-31              | `%M`   | nombre del mes (junio)    |

```text
AstroDB [tienda]> SELECCIONAR FORMATO_FECHA('2024-06-15 18:30:00', '%W, %d de %M de %Y a las %H:%i');
+------------------------------------------------------------------------+
| FORMATO_FECHA('2024-06-15 18:30:00', '%W, %d de %M de %Y a las %H:%i') |
+------------------------------------------------------------------------+
| sábado, 15 de junio de 2024 a las 18:30                                |
+------------------------------------------------------------------------+
```

Ejemplo práctico: ¿cuántos días pasaron entre cada pedido de junio y el 1 de julio?

```sql
SELECCIONAR id, fecha, DIFERENCIA_DIAS('2024-07-01', fecha) COMO dias
DE pedidos DONDE MES(fecha) = 6;
```

```mariadb
SELECT id, fecha, DATEDIFF('2024-07-01', fecha) AS dias
FROM pedidos WHERE MONTH(fecha) = 6;
```

```text
+----+------------+------+
| id | fecha      | dias |
+----+------------+------+
|  1 | 2024-06-01 |   30 |
|  2 | 2024-06-15 |   16 |
|  3 | 2024-06-03 |   28 |
|  4 | 2024-06-10 |   21 |
|  5 | 2024-06-12 |   19 |
+----+------------+------+
```

## Funciones de control

| AstroDB                     | MariaDB                    | Qué hace                                         |
|-----------------------------|----------------------------|--------------------------------------------------|
| `SI(cond, a, b)`            | `IF(cond, a, b)`           | `a` si la condición es verdadera, si no `b`      |
| `SI_NULO(x, alternativa)`   | `IFNULL(x, alt)`           | `x`, o la alternativa si `x` es NULO             |
| `COALESCER(a, b, c, ...)`   | `COALESCE(a, b, c, ...)`   | El primer valor que no sea NULO                  |
| `NULO_SI(a, b)`             | `NULLIF(a, b)`             | NULO si `a = b`; si no, `a`                      |
| `CONVERTIR(x COMO tipo)`    | `CAST(x AS type)`          | Cambia el tipo (ver [Tipos de datos](03-Tipos-de-datos.md#convertir-entre-tipos-convertir)) |
| `CASO ... FIN`              | `CASE ... END`             | Ver [Operadores](07-Operadores-y-expresiones.md#caso-case-elegir-un-valor-según-condiciones) |

```sql
SELECCIONAR nombre, SI(stock > 0, 'sí', 'no') COMO hay_stock DE productos;
SELECCIONAR COALESCER(NULO, NULO, 'tercero'), NULO_SI(5, 5), NULO_SI(5, 6);
```

`NULO_SI` es muy útil para evitar divisiones entre cero: `total / NULO_SI(cantidad, 0)`.

## Funciones de información

| AstroDB                 | MariaDB             | Qué devuelve                                     |
|-------------------------|---------------------|--------------------------------------------------|
| `BASE_DATOS()`          | `DATABASE()`        | La base de datos que estás usando                |
| `VERSION()`             | `VERSION()`         | La versión del servidor (`1.0.0-AstroDB`)        |
| `ULTIMO_ID_INSERTADO()` | `LAST_INSERT_ID()`  | El último `AUTO_INCREMENTO` generado en tu sesión |

← [Operadores y expresiones](07-Operadores-y-expresiones.md) · Siguiente: [Agrupar y agregar →](09-Agrupar-y-agregar.md)
