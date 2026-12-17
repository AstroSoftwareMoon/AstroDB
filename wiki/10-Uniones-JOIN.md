# 10. Uniones (JOIN)

Los datos están repartidos en varias tablas (clientes, pedidos, productos...). Una **unión**
(*JOIN*) las combina en una sola consulta usando las columnas que las relacionan.

| AstroDB           | MariaDB                 | Devuelve                                                    |
|-------------------|-------------------------|-------------------------------------------------------------|
| `UNIR` / `UNIR INTERNA` | `JOIN` / `INNER JOIN` | Solo las filas que tienen pareja en las dos tablas         |
| `UNIR IZQUIERDA`  | `LEFT JOIN`             | Todas las de la izquierda, con pareja o con `NULO`          |
| `UNIR DERECHA`    | `RIGHT JOIN`            | Todas las de la derecha, con pareja o con `NULO`            |
| `UNIR CRUZADA`    | `CROSS JOIN`            | Todas las combinaciones posibles (producto cartesiano)      |
| `SOBRE condición` | `ON condition`          | Cómo se emparejan las filas                                 |

> En inglés el tipo va delante (`LEFT JOIN`); en AstroDB va detrás, como un adjetivo en
> español: `UNIR IZQUIERDA` ("unión izquierda").

```text
   UNIR INTERNA          UNIR IZQUIERDA         UNIR DERECHA
   ┌───┬───┬───┐         ┌───┬───┬───┐          ┌───┬───┬───┐
   │ A │███│ B │         │███│███│ B │          │ A │███│███│
   └───┴───┴───┘         └───┴───┴───┘          └───┴───┴───┘
   solo lo común         todo A + lo común      todo B + lo común
```

## UNIR (INNER JOIN)

¿Qué cliente hizo cada pedido?

```sql
SELECCIONAR p.id, c.nombre, p.fecha, p.estado
DE pedidos p
UNIR clientes c SOBRE c.id = p.cliente_id;
```

```mariadb
SELECT p.id, c.nombre, p.fecha, p.estado
FROM pedidos p
JOIN clientes c ON c.id = p.cliente_id;
```

```text
+----+---------------+------------+-----------+
| id | nombre        | fecha      | estado    |
+----+---------------+------------+-----------+
|  1 | Ana García    | 2024-06-01 | entregado |
|  2 | Ana García    | 2024-06-15 | enviado   |
|  3 | Luis Pérez    | 2024-06-03 | entregado |
|  4 | Marta Sánchez | 2024-06-10 | pendiente |
|  5 | Lucía Romero  | 2024-06-12 | entregado |
|  6 | Marta Sánchez | 2024-07-01 | enviado   |
+----+---------------+------------+-----------+
```

Para cada pedido, el motor busca el cliente cuyo `id` coincide con `cliente_id` y junta las dos
filas en una.

### Alias y nombres ambiguos

Cuando dos tablas tienen una columna con el mismo nombre (las dos tienen `id`), hay que decir
de cuál hablas con `tabla.columna`. Si no, aparece el error 1052:

```text
AstroDB [tienda]> SELECCIONAR nombre, id DE clientes UNIR pedidos SOBRE pedidos.cliente_id = clientes.id;
ERROR 1052 (23000): La columna 'id' en lista de campos es ambigua
```

Por eso se usan **alias cortos** para las tablas (`clientes c`, `pedidos p`).

## UNIR IZQUIERDA (LEFT JOIN)

Con `UNIR` normal, los clientes **sin pedidos** desaparecen del resultado. `UNIR IZQUIERDA`
conserva todas las filas de la tabla de la izquierda; si no tienen pareja, las columnas de la
derecha salen como `NULO`:

```sql
SELECCIONAR c.nombre, p.id COMO pedido
DE clientes c
UNIR IZQUIERDA pedidos p SOBRE p.cliente_id = c.id
ORDENAR POR c.nombre;
```

```mariadb
SELECT c.nombre, p.id AS pedido
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
ORDER BY c.nombre;
```

```text
+---------------+--------+
| nombre        | pedido |
+---------------+--------+
| Ana García    |      1 |
| Ana García    |      2 |
| Jorge Ruiz    | NULL   |
| Lucía Romero  |      5 |
| Luis Pérez    |      3 |
| Marta Sánchez |      4 |
| Marta Sánchez |      6 |
| Pablo Núñez   | NULL   |
+---------------+--------+
```

**Patrón muy útil**: buscar lo que *no* tiene pareja (clientes que nunca han comprado):

```sql
SELECCIONAR c.nombre
DE clientes c UNIR IZQUIERDA pedidos p SOBRE p.cliente_id = c.id
DONDE p.id ES NULO;
```

```text
+-------------+
| nombre      |
+-------------+
| Jorge Ruiz  |
| Pablo Núñez |
+-------------+
```

Combinado con agrupar, para contar pedidos incluyendo a quien tiene 0:

```sql
SELECCIONAR c.nombre, CONTAR(p.id) COMO pedidos
DE clientes c UNIR IZQUIERDA pedidos p SOBRE p.cliente_id = c.id
AGRUPAR POR c.nombre ORDENAR POR pedidos DESC, c.nombre;
```

```text
+---------------+---------+
| nombre        | pedidos |
+---------------+---------+
| Ana García    |       2 |
| Marta Sánchez |       2 |
| Lucía Romero  |       1 |
| Luis Pérez    |       1 |
| Jorge Ruiz    |       0 |
| Pablo Núñez   |       0 |
+---------------+---------+
```

Fíjate en `CONTAR(p.id)` y no `CONTAR(*)`: así los `NULO` de los clientes sin pedidos no se cuentan.

## UNIR DERECHA (RIGHT JOIN)

Es lo mismo que `UNIR IZQUIERDA` pero conservando todas las filas de la tabla de la **derecha**.
Aquí se ven todos los productos, incluso la esterilla, que no tiene categoría:

```sql
SELECCIONAR cat.nombre COMO categoria, pr.nombre COMO producto
DE categorias cat UNIR DERECHA productos pr SOBRE pr.categoria_id = cat.id
DONDE cat.id ES NULO O cat.id = 4;
```

```text
+-----------+-------------------+
| categoria | producto          |
+-----------+-------------------+
| Deportes  | Balón de fútbol   |
| NULL      | Esterilla de yoga |
+-----------+-------------------+
```

Cualquier `UNIR DERECHA` se puede escribir como `UNIR IZQUIERDA` cambiando el orden de las
tablas, que suele leerse mejor.

## Unir más de dos tablas

Se encadenan tantos `UNIR` como hagan falta. El detalle de los pedidos de Ana:

```sql
SELECCIONAR p.id COMO pedido, c.nombre COMO cliente, pr.nombre COMO producto,
       l.cantidad, l.cantidad * l.precio_unidad COMO subtotal
DE pedidos p
UNIR clientes c       SOBRE c.id = p.cliente_id
UNIR lineas_pedido l  SOBRE l.pedido_id = p.id
UNIR productos pr     SOBRE pr.id = l.producto_id
DONDE c.nombre = 'Ana García';
```

```mariadb
SELECT p.id AS pedido, c.nombre AS cliente, pr.nombre AS producto,
       l.cantidad, l.cantidad * l.precio_unidad AS subtotal
FROM pedidos p
JOIN clientes c       ON c.id = p.cliente_id
JOIN lineas_pedido l  ON l.pedido_id = p.id
JOIN productos pr     ON pr.id = l.producto_id
WHERE c.nombre = 'Ana García';
```

```text
+--------+------------+-------------------+----------+----------+
| pedido | cliente    | producto          | cantidad | subtotal |
+--------+------------+-------------------+----------+----------+
|      1 | Ana García | Portátil 14"      |        1 |   799.00 |
|      1 | Ana García | Ratón inalámbrico |        2 |    39.80 |
|      2 | Ana García | Libro de SQL      |        1 |    29.99 |
+--------+------------+-------------------+----------+----------+
```

## UNIR CRUZADA (CROSS JOIN)

Combina **cada** fila de una tabla con **cada** fila de la otra. Con 2 tallas y 2 colores salen
4 combinaciones:

```sql
SELECCIONAR t.talla, co.color
DE (SELECCIONAR 'S' COMO talla UNION SELECCIONAR 'M') t
UNIR CRUZADA (SELECCIONAR 'rojo' COMO color UNION SELECCIONAR 'azul') co;
```

```text
+-------+-------+
| talla | color |
+-------+-------+
| S     | rojo  |
| S     | azul  |
| M     | rojo  |
| M     | azul  |
+-------+-------+
```

Escribir las tablas separadas por comas (`DE a, b`) también hace una unión cruzada; con un
`DONDE` que las relacione equivale a un `UNIR`. Es la forma antigua de escribir uniones:

```sql
SELECCIONAR c.nombre, p.fecha DE clientes c, pedidos p DONDE p.cliente_id = c.id;
```

## Una tabla consigo misma

Una tabla puede unirse consigo misma usando dos alias. Ejemplo típico: empleados y sus jefes.

```sql
CREAR TABLA empleados (id ENTERO CLAVE PRIMARIA, nombre TEXTO, jefe_id ENTERO);
INSERTAR EN empleados VALORES (1, 'Jefa', NULO), (2, 'Ana', 1), (3, 'Luis', 2);

SELECCIONAR e.nombre COMO empleado, j.nombre COMO jefe
DE empleados e UNIR IZQUIERDA empleados j SOBRE j.id = e.jefe_id;
```

← [Agrupar y agregar](09-Agrupar-y-agregar.md) · Siguiente: [Subconsultas y UNION →](11-Subconsultas-y-UNION.md)
