# 9. Agrupar y agregar

Las **funciones de agregación** resumen muchas filas en un solo valor: cuántas hay, cuánto
suman, cuál es la mayor...

## Funciones de agregación

| AstroDB                                 | MariaDB                               | Qué calcula                         |
|-----------------------------------------|---------------------------------------|-------------------------------------|
| `CONTAR(*)`                             | `COUNT(*)`                            | Número de filas                     |
| `CONTAR(col)`                           | `COUNT(col)`                          | Número de valores **no nulos**      |
| `CONTAR(DISTINTO col)`                  | `COUNT(DISTINCT col)`                 | Número de valores distintos         |
| `SUMAR(col)`                            | `SUM(col)`                            | Suma                                |
| `PROMEDIO(col)`                         | `AVG(col)`                            | Media                               |
| `MINIMO(col)`                           | `MIN(col)`                            | El menor valor                      |
| `MAXIMO(col)`                           | `MAX(col)`                            | El mayor valor                      |
| `GRUPO_CONCATENAR(col SEPARADOR ', ')`  | `GROUP_CONCAT(col SEPARATOR ', ')`    | Une los valores en un texto         |

```text
AstroDB [tienda]> SELECCIONAR CONTAR(*), CONTAR(email), CONTAR(DISTINTO ciudad) DE clientes;
+-----------+---------------+-------------------------+
| CONTAR(*) | CONTAR(email) | CONTAR(DISTINTO ciudad) |
+-----------+---------------+-------------------------+
|         6 |             5 |                       4 |
+-----------+---------------+-------------------------+
```

* Hay 6 clientes, pero solo 5 tienen email (Jorge tiene `NULO`).
* Hay 4 ciudades distintas (`NULO` no cuenta como ciudad).

```text
AstroDB [tienda]> SELECCIONAR SUMAR(stock), PROMEDIO(precio), MINIMO(precio), MAXIMO(precio) DE productos;
+--------------+------------------+----------------+----------------+
| SUMAR(stock) | PROMEDIO(precio) | MINIMO(precio) | MAXIMO(precio) |
+--------------+------------------+----------------+----------------+
|          412 |       120.843333 |          12.50 |         799.00 |
+--------------+------------------+----------------+----------------+
```

```mariadb
SELECT SUM(stock), AVG(precio), MIN(precio), MAX(precio) FROM productos;
```

**Las agregaciones ignoran los `NULO`** (salvo `CONTAR(*)`, que cuenta filas). Si no hay
ninguna fila, `CONTAR` da 0 y las demás dan `NULO`:

```text
AstroDB [tienda]> SELECCIONAR CONTAR(*), SUMAR(precio) DE productos DONDE precio > 1000;
+-----------+---------------+
| CONTAR(*) | SUMAR(precio) |
+-----------+---------------+
|         0 | NULL          |
+-----------+---------------+
```

## AGRUPAR POR (GROUP BY)

`AGRUPAR POR` divide las filas en **grupos** con el mismo valor y calcula la agregación para
cada grupo. Es como hacer un subtotal por cada valor distinto.

```text
AstroDB [tienda]> SELECCIONAR ciudad, CONTAR(*) COMO clientes DE clientes AGRUPAR POR ciudad;
+-----------+----------+
| ciudad    | clientes |
+-----------+----------+
| NULL      |        1 |
| Barcelona |        1 |
| Madrid    |        2 |
| Sevilla   |        1 |
| Valencia  |        1 |
+-----------+----------+
```

```mariadb
SELECT ciudad, COUNT(*) AS clientes FROM clientes GROUP BY ciudad;
```

Cómo lo hace el motor:

```text
clientes                        grupos                   resultado
Ana    Madrid    ─┐
Marta  Madrid    ─┴──► Madrid    [Ana, Marta]   ──►  Madrid     2
Luis   Sevilla   ────► Sevilla   [Luis]         ──►  Sevilla    1
Jorge  Valencia  ────► Valencia  [Jorge]        ──►  Valencia   1
...
```

Varias agregaciones a la vez:

```sql
SELECCIONAR categoria_id,
       CONTAR(*) COMO productos,
       SUMAR(stock) COMO unidades,
       REDONDEAR(PROMEDIO(precio), 2) COMO precio_medio
DE productos
AGRUPAR POR categoria_id;
```

```text
+--------------+-----------+----------+--------------+
| categoria_id | productos | unidades | precio_medio |
+--------------+-----------+----------+--------------+
| NULL         |         1 |       12 |        18.75 |
|            1 |         3 |      200 |       302.80 |
|            2 |         2 |       25 |        46.98 |
|            3 |         2 |      115 |        21.25 |
|            4 |         1 |       60 |        24.00 |
+--------------+-----------+----------+--------------+
```

Puedes agrupar por una expresión, por ejemplo, por mes:

```text
AstroDB [tienda]> SELECCIONAR MES(fecha) COMO mes, CONTAR(*) COMO pedidos DE pedidos AGRUPAR POR MES(fecha);
+-----+---------+
| mes | pedidos |
+-----+---------+
|   6 |       5 |
|   7 |       1 |
+-----+---------+
```

O por varias columnas: `AGRUPAR POR ciudad, AÑO(fecha_alta)`.

> **Regla importante**: en un `SELECCIONAR` con `AGRUPAR POR`, cada columna del resultado
> debería estar en el `AGRUPAR POR` o dentro de una agregación. Si pones otra columna, MariaDB
> (y AstroDB) devuelven el valor de **una fila cualquiera** del grupo, lo que suele ser un error
> de lógica. Otras bases de datos, como PostgreSQL, directamente lo rechazan.

### GRUPO_CONCATENAR

```text
AstroDB [tienda]> SELECCIONAR ciudad, GRUPO_CONCATENAR(nombre SEPARADOR ', ') COMO quienes DE clientes AGRUPAR POR ciudad;
+-----------+---------------------------+
| ciudad    | quienes                   |
+-----------+---------------------------+
| NULL      | Pablo Núñez               |
| Barcelona | Lucía Romero              |
| Madrid    | Ana García, Marta Sánchez |
| Sevilla   | Luis Pérez                |
| Valencia  | Jorge Ruiz                |
+-----------+---------------------------+
```

```mariadb
SELECT ciudad, GROUP_CONCAT(nombre SEPARATOR ', ') AS quienes FROM clientes GROUP BY ciudad;
```

## TENIENDO (HAVING): filtrar grupos

`DONDE` filtra **filas** antes de agrupar; `TENIENDO` filtra **grupos** después de agrupar.
Por eso en `TENIENDO` sí se pueden usar agregaciones:

```text
AstroDB [tienda]> SELECCIONAR estado, CONTAR(*) COMO n DE pedidos AGRUPAR POR estado TENIENDO CONTAR(*) >= 2;
+-----------+---+
| estado    | n |
+-----------+---+
| entregado | 3 |
| enviado   | 2 |
+-----------+---+
```

```mariadb
SELECT estado, COUNT(*) AS n FROM pedidos GROUP BY estado HAVING COUNT(*) >= 2;
```

En `TENIENDO` y `ORDENAR POR` también puedes usar los alias:

```text
AstroDB [tienda]> SELECCIONAR pedido_id, SUMAR(cantidad * precio_unidad) COMO total
    -> DE lineas_pedido AGRUPAR POR pedido_id TENIENDO total > 50 ORDENAR POR total DESC;
+-----------+--------+
| pedido_id | total  |
+-----------+--------+
|         1 | 838.80 |
|         4 | 109.40 |
|         6 |  72.48 |
|         5 |  69.90 |
|         3 |  61.50 |
+-----------+--------+
```

Y en `DONDE` **no** se pueden usar agregaciones, porque los grupos todavía no existen:

```text
AstroDB [tienda]> SELECCIONAR nombre DE productos DONDE precio > PROMEDIO(precio);
ERROR 1111 (HY000): Uso no válido de una función de grupo
```

La forma correcta es con una [subconsulta](11-Subconsultas-y-UNION.md):

```sql
SELECCIONAR nombre DE productos DONDE precio > (SELECCIONAR PROMEDIO(precio) DE productos);
```

| Filtra...           | AstroDB     | MariaDB  | Se aplica       | ¿Admite CONTAR, SUMAR...? |
|---------------------|-------------|----------|-----------------|---------------------------|
| filas               | `DONDE`     | `WHERE`  | antes de agrupar | No                       |
| grupos              | `TENIENDO`  | `HAVING` | después de agrupar | Sí                     |

← [Funciones](08-Funciones.md) · Siguiente: [Uniones (JOIN) →](10-Uniones-JOIN.md)
