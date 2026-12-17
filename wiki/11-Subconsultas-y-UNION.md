# 11. Subconsultas y UNION

Una **subconsulta** es un `SELECCIONAR` metido dentro de otra sentencia, entre paréntesis.
`UNION` sirve para pegar los resultados de varias consultas uno debajo del otro.

## Subconsulta que devuelve un solo valor (escalar)

¿Qué productos cuestan más que la media?

```sql
SELECCIONAR nombre, precio DE productos
DONDE precio > (SELECCIONAR PROMEDIO(precio) DE productos);
```

```mariadb
SELECT nombre, precio FROM productos
WHERE precio > (SELECT AVG(precio) FROM productos);
```

```text
+--------------+--------+
| nombre       | precio |
+--------------+--------+
| Portátil 14" | 799.00 |
+--------------+--------+
```

También se puede usar en la lista de columnas:

```sql
SELECCIONAR nombre, precio,
       precio - (SELECCIONAR PROMEDIO(precio) DE productos) COMO diferencia
DE productos DONDE categoria_id = 1;
```

```text
+-------------------+--------+-------------+
| nombre            | precio | diferencia  |
+-------------------+--------+-------------+
| Portátil 14"      | 799.00 |  678.156667 |
| Ratón inalámbrico |  19.90 | -100.943333 |
| Teclado mecánico  |  89.50 |  -31.343333 |
+-------------------+--------+-------------+
```

Si una subconsulta escalar devuelve más de una fila, da error:

```text
AstroDB [tienda]> SELECCIONAR (SELECCIONAR id DE clientes);
ERROR 1242 (21000): La subconsulta devuelve más de 1 fila
```

## EN / NO EN con subconsulta (IN / NOT IN)

Productos que alguien ha comprado de 2 en 2 o más:

```sql
SELECCIONAR nombre DE productos
DONDE id EN (SELECCIONAR producto_id DE lineas_pedido DONDE cantidad >= 2);
```

```mariadb
SELECT nombre FROM productos
WHERE id IN (SELECT producto_id FROM lineas_pedido WHERE cantidad >= 2);
```

```text
+-----------------------+
| nombre                |
+-----------------------+
| Ratón inalámbrico     |
| Lámpara de escritorio |
| Novela "El Quijote"   |
| Libro de SQL          |
+-----------------------+
```

Productos que **nunca** se han vendido:

```sql
SELECCIONAR nombre DE productos
DONDE id NO EN (SELECCIONAR producto_id DE lineas_pedido);
```

```text
+-------------------+
| nombre            |
+-------------------+
| Cafetera          |
| Esterilla de yoga |
+-------------------+
```

> ⚠️ **Trampa clásica**: si la subconsulta de un `NO EN` devuelve algún `NULO`, el resultado
> es vacío. `x NO EN (1, NULO)` vale `NULO`, no `VERDADERO`, porque no se sabe si `x` es igual
> al valor desconocido. Pasa igual en MariaDB. Para evitarlo, añade
> `DONDE columna NO ES NULO` en la subconsulta o usa `NO EXISTE`.

## EXISTE / NO EXISTE (EXISTS / NOT EXISTS)

`EXISTE (subconsulta)` es verdadero si la subconsulta devuelve al menos una fila. Normalmente
la subconsulta mira una columna de la consulta de fuera; a eso se le llama **subconsulta
correlacionada**:

```sql
SELECCIONAR c.nombre DE clientes c
DONDE EXISTE (SELECCIONAR 1 DE pedidos p
              DONDE p.cliente_id = c.id Y p.estado = 'enviado');
```

```mariadb
SELECT c.nombre FROM clientes c
WHERE EXISTS (SELECT 1 FROM pedidos p
              WHERE p.cliente_id = c.id AND p.estado = 'enviado');
```

```text
+---------------+
| nombre        |
+---------------+
| Ana García    |
| Marta Sánchez |
+---------------+
```

Una subconsulta correlacionada también puede ir en la lista de columnas. Se ejecuta una vez
por cada fila:

```sql
SELECCIONAR c.nombre,
       (SELECCIONAR CONTAR(*) DE pedidos p DONDE p.cliente_id = c.id) COMO pedidos
DE clientes c;
```

```text
+---------------+---------+
| nombre        | pedidos |
+---------------+---------+
| Ana García    |       2 |
| Luis Pérez    |       1 |
| Marta Sánchez |       2 |
| Jorge Ruiz    |       0 |
| Lucía Romero  |       1 |
| Pablo Núñez   |       0 |
+---------------+---------+
```

## Tablas derivadas (subconsulta en DE)

Una subconsulta puede usarse como si fuera una tabla. Es **obligatorio** ponerle un alias:

```sql
SELECCIONAR ciudad, total
DE (SELECCIONAR ciudad, CONTAR(*) COMO total DE clientes AGRUPAR POR ciudad) COMO t
DONDE total > 1;
```

```mariadb
SELECT ciudad, total
FROM (SELECT ciudad, COUNT(*) AS total FROM clientes GROUP BY ciudad) AS t
WHERE total > 1;
```

```text
+--------+-------+
| ciudad | total |
+--------+-------+
| Madrid |     2 |
+--------+-------+
```

Sin alias se obtiene `ERROR 1248 (42000): Toda tabla derivada debe tener su propio alias`.

## UNION y UNION TODO (UNION / UNION ALL)

`UNION` pone los resultados de dos o más consultas uno debajo de otro. Las consultas deben
tener el **mismo número de columnas**. Los nombres de las columnas salen de la primera.

```sql
SELECCIONAR nombre, 'cliente' COMO tipo DE clientes DONDE ciudad = 'Madrid'
UNION
SELECCIONAR nombre, 'categoría' DE categorias
ORDENAR POR nombre;
```

```mariadb
SELECT nombre, 'cliente' AS tipo FROM clientes WHERE ciudad = 'Madrid'
UNION
SELECT nombre, 'categoría' FROM categorias
ORDER BY nombre;
```

```text
+---------------+-----------+
| nombre        | tipo      |
+---------------+-----------+
| Ana García    | cliente   |
| Deportes      | categoría |
| Hogar         | categoría |
| Informática   | categoría |
| Libros        | categoría |
| Marta Sánchez | cliente   |
+---------------+-----------+
```

El `ORDENAR POR` y el `LIMITE` del final se aplican al resultado completo.

- `UNION` **quita las filas repetidas**, como `DISTINTO`.
- `UNION TODO` (*UNION ALL*) **las conserva**. Es más rápido porque no tiene que buscar
  duplicados.

```sql
SELECCIONAR ciudad DE clientes DONDE ciudad = 'Madrid'
UNION TODO
SELECCIONAR 'Madrid';
```

```text
+--------+
| ciudad |
+--------+
| Madrid |
| Madrid |
| Madrid |
+--------+
```

Con `UNION` a secas solo saldría una fila `Madrid`.

Si el número de columnas no coincide, da error:

```text
AstroDB [tienda]> SELECCIONAR id, nombre DE clientes UNION SELECCIONAR nombre DE categorias;
ERROR 1222 (21000): Las sentencias SELECCIONAR utilizadas tienen un número diferente de columnas
```

## Resumen

| AstroDB                              | MariaDB                           |
|--------------------------------------|-----------------------------------|
| `x = (SELECCIONAR ...)`              | `x = (SELECT ...)`                |
| `x EN (SELECCIONAR ...)`             | `x IN (SELECT ...)`               |
| `x NO EN (SELECCIONAR ...)`          | `x NOT IN (SELECT ...)`           |
| `EXISTE (SELECCIONAR ...)`           | `EXISTS (SELECT ...)`             |
| `NO EXISTE (SELECCIONAR ...)`        | `NOT EXISTS (SELECT ...)`         |
| `DE (SELECCIONAR ...) COMO t`        | `FROM (SELECT ...) AS t`          |
| `... UNION ...`                      | `... UNION ...`                   |
| `... UNION TODO ...`                 | `... UNION ALL ...`               |

← [Uniones (JOIN)](10-Uniones-JOIN.md) · Siguiente: [Restricciones y claves →](12-Restricciones-y-claves.md)
