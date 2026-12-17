# 7. Operadores y expresiones

Una **expresión** es cualquier cosa que da un valor: `precio * 2`, `'Hola'`,
`stock > 0 Y precio < 100`, `MAYUSCULAS(nombre)`... Se usan en `SELECCIONAR`, `DONDE`,
`ORDENAR POR`, `ESTABLECER`, etc.

## Aritméticos

Son iguales en AstroDB y en MariaDB.

| Operador | Significado                      | Ejemplo     | Resultado |
|----------|----------------------------------|-------------|-----------|
| `+`      | suma                             | `10 + 3`    | `13`      |
| `-`      | resta                            | `10 - 3`    | `7`       |
| `*`      | multiplicación                   | `10 * 3`    | `30`      |
| `/`      | división (con decimales)         | `10 / 3`    | `3.3333`  |
| `DIV`    | división entera                  | `10 DIV 3`  | `3`       |
| `%`      | resto (también `MODULO(10, 3)`)  | `10 % 3`    | `1`       |

```text
AstroDB [tienda]> SELECCIONAR 10 + 3, 10 - 3, 10 * 3, 10 / 3, 10 DIV 3, 10 % 3;
+--------+--------+--------+--------+----------+--------+
| 10 + 3 | 10 - 3 | 10 * 3 | 10 / 3 | 10 DIV 3 | 10 % 3 |
+--------+--------+--------+--------+----------+--------+
|     13 |      7 |     30 | 3.3333 |        3 |      1 |
+--------+--------+--------+--------+----------+--------+
```

Detalles que comparte con MariaDB:

* `/` entre enteros da un decimal con **4 cifras decimales** más que el dividendo (`3.3333`).
* Dividir entre 0 **no da error**: da `NULO`.
* Si mezclas texto y número, el texto se convierte: `'10' + 5` da `15`.

## De comparación

| Operador      | Significado          |
|---------------|----------------------|
| `=`           | igual                |
| `<>` o `!=`   | distinto             |
| `<` `>`       | menor, mayor         |
| `<=` `>=`     | menor o igual, mayor o igual |

El resultado es `1` (verdadero), `0` (falso) o `NULO` (desconocido):

```text
AstroDB [tienda]> SELECCIONAR 5 > 3, 5 = 3, 'abc' < 'abd', 'Ana' = 'ANA', 'canción' = 'cancion';
+-------+-------+---------------+---------------+-----------------------+
| 5 > 3 | 5 = 3 | 'abc' < 'abd' | 'Ana' = 'ANA' | 'canción' = 'cancion' |
+-------+-------+---------------+---------------+-----------------------+
|     1 |     0 |             1 |             1 |                     1 |
+-------+-------+---------------+---------------+-----------------------+
```

Los textos se comparan **sin distinguir mayúsculas ni tildes** (la *intercalación* o *collation*
por defecto de MariaDB hace lo mismo). La **ñ** sí es una letra distinta: `'año' = 'ano'` es falso.

## Lógicos

| AstroDB | MariaDB      | Verdadero cuando...                |
|---------|--------------|------------------------------------|
| `Y`     | `AND` / `&&` | se cumplen **las dos** condiciones |
| `O`     | `OR` / `\|\|` | se cumple **al menos una**         |
| `NO`    | `NOT`        | **no** se cumple la condición      |

```sql
SELECCIONAR nombre DE productos DONDE (precio < 20 O precio > 500) Y NO stock = 0;
```

```mariadb
SELECT nombre FROM productos WHERE (precio < 20 OR precio > 500) AND NOT stock = 0;
```

`Y` va antes que `O`, igual que la multiplicación va antes que la suma. **Usa paréntesis** para
que quede claro lo que quieres: `a O b Y c` significa `a O (b Y c)`.

## El valor NULO

`NULO` (`NULL`) significa **desconocido**. Por eso casi cualquier operación con `NULO` da `NULO`:
si no sé cuánto vale `x`, tampoco sé cuánto vale `x + 5` ni si `x = 5`.

```text
AstroDB [tienda]> SELECCIONAR NULO = NULO, NULO ES NULO, 5 + NULO, NULO Y FALSO, NULO O VERDADERO;
+-------------+--------------+----------+--------------+------------------+
| NULO = NULO | NULO ES NULO | 5 + NULO | NULO Y FALSO | NULO O VERDADERO |
+-------------+--------------+----------+--------------+------------------+
| NULL        |            1 | NULL     |            0 |                1 |
+-------------+--------------+----------+--------------+------------------+
```

* **`NULO = NULO` no es verdadero** (es `NULO`). Para preguntar si algo es nulo usa
  **`ES NULO`** / **`NO ES NULO`** (`IS NULL` / `IS NOT NULL`).
* `NULO Y FALSO` es `0`, porque con un falso ya basta para que el `Y` sea falso.
* `NULO O VERDADERO` es `1`, porque con un verdadero ya basta para el `O`.
* El `DONDE` solo deja pasar las filas cuya condición es **verdadera**; las `NULO` se descartan.

Mira lo que pasa con Pablo, que no tiene ciudad:

```text
AstroDB [tienda]> SELECCIONAR nombre DE clientes DONDE ciudad <> 'Madrid';
+--------------+
| nombre       |
+--------------+
| Luis Pérez   |
| Jorge Ruiz   |
| Lucía Romero |
+--------------+
```

Pablo no aparece porque `NULO <> 'Madrid'` es `NULO`, no verdadero. Para incluirlo:

```sql
SELECCIONAR nombre DE clientes DONDE ciudad <> 'Madrid' O ciudad ES NULO;
```

| AstroDB           | MariaDB          |
|-------------------|------------------|
| `x ES NULO`       | `x IS NULL`      |
| `x NO ES NULO`    | `x IS NOT NULL`  |
| `SI_NULO(x, 0)`   | `IFNULL(x, 0)`   |
| `COALESCER(a, b, c)` | `COALESCE(a, b, c)` |

(`x ES NO NULO` también se acepta.)

## ENTRE (BETWEEN)

`x ENTRE a Y b` equivale a `x >= a Y x <= b` (incluye los extremos):

```text
AstroDB [tienda]> SELECCIONAR nombre, precio DE productos DONDE precio ENTRE 20 Y 40;
+-----------------------+--------+
| nombre                | precio |
+-----------------------+--------+
| Lámpara de escritorio |  34.95 |
| Libro de SQL          |  29.99 |
| Balón de fútbol       |  24.00 |
+-----------------------+--------+
```

```mariadb
SELECT nombre, precio FROM productos WHERE precio BETWEEN 20 AND 40;
```

También funciona con fechas: `DONDE fecha ENTRE '2024-06-01' Y '2024-06-30'`.
Lo contrario: `NO ENTRE` (`NOT BETWEEN`).

## EN (IN)

`x EN (a, b, c)` equivale a `x = a O x = b O x = c`:

```text
AstroDB [tienda]> SELECCIONAR nombre, ciudad DE clientes DONDE ciudad EN ('Sevilla', 'Valencia', 'Bilbao');
+------------+----------+
| nombre     | ciudad   |
+------------+----------+
| Luis Pérez | Sevilla  |
| Jorge Ruiz | Valencia |
+------------+----------+
```

```mariadb
SELECT nombre, ciudad FROM clientes WHERE ciudad IN ('Sevilla', 'Valencia', 'Bilbao');
```

Dentro de los paréntesis también puede ir una [subconsulta](11-Subconsultas-y-UNION.md).
Lo contrario: `NO EN` (`NOT IN`).

> ⚠️ Trampa clásica: si la lista de `NO EN` contiene un `NULO`, el resultado nunca es verdadero.
> `3 NO EN (1, NULO)` es `NULO`, porque "no sé si 3 es igual al valor desconocido".

## PARECE (LIKE): buscar por patrón

`PARECE` compara un texto con un **patrón** con dos comodines:

| Comodín | Significa                        | Ejemplo        | Encaja con                  |
|---------|----------------------------------|----------------|-----------------------------|
| `%`     | cualquier texto (incluso vacío)  | `'L%'`         | Luis, Lucía, L              |
| `_`     | exactamente un carácter          | `'_a%'`        | Cafetera, Balón (2ª letra a)|

```text
AstroDB [tienda]> SELECCIONAR nombre DE clientes DONDE nombre PARECE '%ez';
+---------------+
| nombre        |
+---------------+
| Luis Pérez    |
| Marta Sánchez |
| Pablo Núñez   |
+---------------+
```

```mariadb
SELECT nombre FROM clientes WHERE nombre LIKE '%ez';
```

Para buscar un `%` o `_` de verdad, ponle delante una barra invertida: `PARECE '100\%'`.
Lo contrario: `NO PARECE` (`NOT LIKE`).

## CASO (CASE): elegir un valor según condiciones

Es el "si... entonces... si no..." de SQL. Tiene dos formas.

**Con condiciones** (la más flexible):

```sql
SELECCIONAR nombre, stock,
  CASO
    CUANDO stock = 0 ENTONCES 'agotado'
    CUANDO stock < 20 ENTONCES 'quedan pocos'
    SINO 'disponible'
  FIN COMO disponibilidad
DE productos ORDENAR POR stock LIMITE 4;
```

```mariadb
SELECT nombre, stock,
  CASE
    WHEN stock = 0 THEN 'agotado'
    WHEN stock < 20 THEN 'quedan pocos'
    ELSE 'disponible'
  END AS disponibilidad
FROM productos ORDER BY stock LIMIT 4;
```

```text
+-----------------------+-------+----------------+
| nombre                | stock | disponibilidad |
+-----------------------+-------+----------------+
| Cafetera              |     0 | agotado        |
| Portátil 14"          |    10 | quedan pocos   |
| Esterilla de yoga     |    12 | quedan pocos   |
| Lámpara de escritorio |    25 | disponible     |
+-----------------------+-------+----------------+
```

**Comparando un valor** (más corta):

```sql
SELECCIONAR id, CASO estado CUANDO 'entregado' ENTONCES '✔' SINO '…' FIN COMO icono DE pedidos;
```

Si ninguna condición se cumple y no hay `SINO`, el resultado es `NULO`.
Para casos sencillos existe la función `SI(condición, valor_si, valor_no)` (`IF` en MariaDB).

## Precedencia (qué se calcula antes)

De más fuerte a más débil:

1. `-` (signo negativo)
2. `*` `/` `DIV` `%`
3. `+` `-`
4. `=` `<>` `<` `>` `<=` `>=` `ES` `EN` `ENTRE` `PARECE`
5. `NO`
6. `Y`
7. `O`

← [Consultas con SELECCIONAR](06-Consultas-SELECCIONAR.md) · Siguiente: [Funciones →](08-Funciones.md)
