# 3. Tipos de datos

Cada columna tiene un **tipo** que dice qué clase de valor puede guardar. El tipo protege tus
datos: no podrás meter un texto en una columna de números ni una fecha imposible.

## Tabla de tipos

| AstroDB              | MariaDB               | Qué guarda                                       | Ejemplo de valor        |
|----------------------|-----------------------|--------------------------------------------------|-------------------------|
| `ENTERO`             | `INT`                 | Números enteros de −2 147 483 648 a 2 147 483 647 | `42`                    |
| `ENTERO_GRANDE`      | `BIGINT`              | Enteros enormes (64 bits)                        | `9000000000`            |
| `DECIMAL(p,s)`       | `DECIMAL(p,s)`        | Números **exactos** con `p` dígitos, `s` decimales. Para dinero. | `19.99`  |
| `FLOTANTE`           | `FLOAT`               | Números aproximados (coma flotante)              | `3.14`                  |
| `DOBLE`              | `DOUBLE`              | Números aproximados de doble precisión           | `2.718281828`           |
| `CADENA(n)`          | `VARCHAR(n)`          | Texto de hasta `n` caracteres                    | `'Ana'`                 |
| `TEXTO`              | `TEXT`                | Texto largo (hasta 65 535 caracteres)            | `'Érase una vez...'`    |
| `BOOLEANO`           | `BOOLEAN` / `BOOL`    | Verdadero (1) o falso (0)                        | `VERDADERO`             |
| `FECHA`              | `DATE`                | Una fecha `AAAA-MM-DD`                           | `'2024-05-06'`          |
| `FECHA_HORA`         | `DATETIME`            | Fecha y hora `AAAA-MM-DD hh:mm:ss`               | `'2024-05-06 14:30:00'` |
| `HORA`               | `TIME`                | Una hora `hh:mm:ss`                              | `'09:00:00'`            |
| `ENUMERADO('a','b')` | `ENUM('a','b')`       | Uno de los valores de la lista                   | `'b'`                   |

Sinónimos aceptados: `ENTERO_LARGO` = `ENTERO_GRANDE`, `LOGICO`/`BOOL` = `BOOLEANO`,
`NUMERICO` = `DECIMAL`, `REAL` = `DOBLE`.

> En MariaDB hay muchos más tipos (`TINYINT`, `SMALLINT`, `CHAR`, `BLOB`, `TIMESTAMP`, `JSON`...).
> AstroDB incluye los más usados para aprender.

## Ejemplo con todos los tipos

```sql
CREAR TABLA tipos (
  entero    ENTERO,
  grande    ENTERO_GRANDE,
  dinero    DECIMAL(8,2),
  medida    DOBLE,
  nombre    CADENA(20),
  notas     TEXTO,
  activo    BOOLEANO,
  nacido    FECHA,
  creado    FECHA_HORA,
  apertura  HORA,
  talla     ENUMERADO('S','M','L')
);

INSERTAR EN tipos VALORES (42, 9000000000, 19.999, 3.14159, 'Ana', 'Un texto largo',
                           VERDADERO, '2000-02-29', '2024-05-06 14:30', '9:00', 'm');
```

```mariadb
CREATE TABLE tipos (
  entero    INT,
  grande    BIGINT,
  dinero    DECIMAL(8,2),
  medida    DOUBLE,
  nombre    VARCHAR(20),
  notas     TEXT,
  activo    BOOLEAN,
  nacido    DATE,
  creado    DATETIME,
  apertura  TIME,
  talla     ENUM('S','M','L')
);

INSERT INTO tipos VALUES (42, 9000000000, 19.999, 3.14159, 'Ana', 'Un texto largo',
                          TRUE, '2000-02-29', '2024-05-06 14:30', '9:00', 'm');
```

```text
AstroDB [demo]> SELECCIONAR * DE tipos\G
*************************** 1. fila ***************************
  entero: 42
  grande: 9000000000
  dinero: 20.00
  medida: 3.14159
  nombre: Ana
   notas: Un texto largo
  activo: 1
  nacido: 2000-02-29
  creado: 2024-05-06 14:30:00
apertura: 09:00:00
   talla: M
1 fila en el conjunto (0,00 seg)
```

Observa cómo la base de datos **normaliza** los valores al guardarlos:

* `19.999` en un `DECIMAL(8,2)` se redondea a `20.00` (2 decimales).
* `VERDADERO` se guarda como `1`. En MariaDB, `BOOLEAN` es en realidad un número pequeño
  (`TINYINT(1)`), así que `VERDADERO` es 1 y `FALSO` es 0.
* `'2024-05-06 14:30'` se completa con los segundos y `'9:00'` se convierte en `09:00:00`.
* `'m'` se guarda como `'M'`, que es el valor exacto del `ENUMERADO`.

## Los tipos te protegen: modo estricto

Igual que MariaDB en su modo por defecto (*strict mode*), AstroDB rechaza los valores que no
encajan en la columna, con el mismo código de error:

```text
AstroDB [demo]> INSERTAR EN tipos (entero) VALORES ('hola');
ERROR 1366 (22007): Valor entero incorrecto: 'hola' para la columna `entero` en la fila 1
AstroDB [demo]> INSERTAR EN tipos (entero) VALORES (3000000000);
ERROR 1264 (22003): Valor fuera de rango para la columna 'entero' en la fila 1
AstroDB [demo]> INSERTAR EN tipos (dinero) VALORES (1234567.5);
ERROR 1264 (22003): Valor fuera de rango para la columna 'dinero' en la fila 1
AstroDB [demo]> INSERTAR EN tipos (nombre) VALORES ('Un nombre demasiado largo');
ERROR 1406 (22001): Datos demasiado largos para la columna 'nombre' en la fila 1
AstroDB [demo]> INSERTAR EN tipos (nacido) VALORES ('2023-02-29');
ERROR 1292 (22007): Valor de fecha incorrecto: '2023-02-29' para la columna `nacido` en la fila 1
AstroDB [demo]> INSERTAR EN tipos (talla) VALORES ('XL');
ERROR 1265 (01000): Datos truncados para la columna 'talla' en la fila 1
```

En MariaDB verías, por ejemplo:

```text
ERROR 1406 (22001): Data too long for column 'nombre' at row 1
```

Pero los valores que **sí** se pueden convertir se convierten: el texto `'15'` cabe en un
`ENTERO` y el número `15` cabe en una `CADENA`.

```sql
INSERTAR EN tipos (entero, nombre) VALORES ('15', 15);
```

## Números exactos y aproximados

`DECIMAL` guarda los números **exactamente**. `FLOTANTE` y `DOBLE` los guardan de forma
**aproximada** (en binario), y eso produce pequeños errores:

```text
AstroDB [demo]> SELECCIONAR 0.1 + 0.2, 0.1e0 + 0.2e0;
+-----------+---------------------+
| 0.1 + 0.2 | 0.1e0 + 0.2e0       |
+-----------+---------------------+
|       0.3 | 0.30000000000000004 |
+-----------+---------------------+
```

Un número escrito con punto (`0.1`) es exacto; con exponente (`0.1e0`), aproximado. Pasa lo
mismo en MariaDB. **Regla de oro: usa `DECIMAL` para el dinero.**

## Fechas y horas

* Escribe las fechas como texto con el formato `'AAAA-MM-DD'` (año-mes-día).
* Como ese formato se ordena igual que las fechas, puedes compararlas directamente:
  `DONDE fecha >= '2024-06-01'`.
* Hay muchas funciones de fecha: `AÑO()`, `MES()`, `DIFERENCIA_DIAS()`, `FORMATO_FECHA()`...
  Las verás en [Funciones](08-Funciones.md).

## Convertir entre tipos: CONVERTIR

`CONVERTIR(valor COMO tipo)` es el `CAST(valor AS tipo)` de MariaDB:

```sql
SELECCIONAR CONVERTIR('2024-05-06 10:00' COMO FECHA),
            CONVERTIR(19.99 COMO ENTERO),
            CONVERTIR(5 COMO CADENA(10));
```

```mariadb
SELECT CAST('2024-05-06 10:00' AS DATE),
       CAST(19.99 AS SIGNED),
       CAST(5 AS CHAR(10));
```

```text
+------------------------------------------+------------------------------+------------------------------+
| CONVERTIR('2024-05-06 10:00' COMO FECHA) | CONVERTIR(19.99 COMO ENTERO) | CONVERTIR(5 COMO CADENA(10)) |
+------------------------------------------+------------------------------+------------------------------+
| 2024-05-06                               |                           20 | 5                            |
+------------------------------------------+------------------------------+------------------------------+
```

> En MariaDB, `CAST` a entero se escribe `AS SIGNED` (con signo) o `AS UNSIGNED` (sin signo),
> y a texto `AS CHAR`. El traductor de AstroDB lo hace por ti.

## NULO: la ausencia de valor

Cualquier columna (salvo que sea `NO NULO`) puede contener `NULO` (`NULL`), que significa
"no se sabe" o "no tiene valor". **No es lo mismo que 0 ni que el texto vacío `''`.**
`NULO` tiene reglas especiales que verás en [Operadores y expresiones](07-Operadores-y-expresiones.md#el-valor-nulo).

← [Instalación y primeros pasos](02-Instalacion-y-primeros-pasos.md) · Siguiente: [Bases de datos y tablas →](04-Bases-de-datos-y-tablas.md)
