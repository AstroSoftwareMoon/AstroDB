# 6. Consultas con SELECCIONAR

`SELECCIONAR` (`SELECT`) es la sentencia más usada: sirve para **preguntar** a la base de datos.
No cambia nada, solo lee.

## La forma completa

```text
SELECCIONAR [DISTINTO] columnas      -- qué columnas quiero
DE tabla                             -- de dónde
[DONDE condición]                    -- qué filas
[AGRUPAR POR columnas]               -- cómo agruparlas
[TENIENDO condición]                 -- qué grupos
[ORDENAR POR columnas [ASC|DESC]]    -- en qué orden
[LIMITE n [DESPLAZAR m]];            -- cuántas
```

```mariadb
SELECT [DISTINCT] columns
FROM table
[WHERE condition]
[GROUP BY columns]
[HAVING condition]
[ORDER BY columns [ASC|DESC]]
[LIMIT n [OFFSET m]];
```

Las cláusulas **siempre van en este orden**. `AGRUPAR POR` y `TENIENDO` se explican en
[Agrupar y agregar](09-Agrupar-y-agregar.md).

## Elegir columnas

```text
AstroDB [tienda]> SELECCIONAR nombre, ciudad DE clientes;
+---------------+-----------+
| nombre        | ciudad    |
+---------------+-----------+
| Ana García    | Madrid    |
| Luis Pérez    | Sevilla   |
| Marta Sánchez | Madrid    |
| Jorge Ruiz    | Valencia  |
| Lucía Romero  | Barcelona |
| Pablo Núñez   | NULL      |
+---------------+-----------+
6 filas en el conjunto (0,00 seg)
```

* `SELECCIONAR *` trae **todas** las columnas (`SELECT *`).
* Puedes calcular cosas: `SELECCIONAR precio * 2 DE productos`.
* Ni siquiera hace falta una tabla:

```text
AstroDB [tienda]> SELECCIONAR 2 + 3, 'hola', AHORA() > '2000-01-01';
+-------+------+------------------------+
| 2 + 3 | hola | AHORA() > '2000-01-01' |
+-------+------+------------------------+
|     5 | hola |                      1 |
+-------+------+------------------------+
```

## Alias: COMO

`COMO` (`AS`) pone otro nombre a una columna del resultado o a una tabla:

```text
AstroDB [tienda]> SELECCIONAR nombre COMO producto, precio * 1.21 COMO 'precio con IVA' DE productos DONDE id <= 3;
+-------------------+----------------+
| producto          | precio con IVA |
+-------------------+----------------+
| Portátil 14"      |       966.7900 |
| Ratón inalámbrico |        24.0790 |
| Teclado mecánico  |       108.2950 |
+-------------------+----------------+
```

```mariadb
SELECT nombre AS producto, precio * 1.21 AS 'precio con IVA' FROM productos WHERE id <= 3;
```

`COMO` se puede omitir: `SELECCIONAR nombre producto DE productos` también funciona.
Con las tablas, el alias ahorra escribir (sobre todo en las [uniones](10-Uniones-JOIN.md)):

```sql
SELECCIONAR p.nombre, p.precio DE productos COMO p DONDE p.id = 2;
SELECCIONAR p.nombre, p.precio DE productos p DONDE p.id = 2;   -- igual, sin COMO
```

## Filtrar filas: DONDE

`DONDE` (`WHERE`) se queda solo con las filas que cumplen una condición.

```text
AstroDB [tienda]> SELECCIONAR nombre, precio DE productos DONDE precio >= 30 Y stock > 0;
+-----------------------+--------+
| nombre                | precio |
+-----------------------+--------+
| Portátil 14"          | 799.00 |
| Teclado mecánico      |  89.50 |
| Lámpara de escritorio |  34.95 |
+-----------------------+--------+
```

```mariadb
SELECT nombre, precio FROM productos WHERE precio >= 30 AND stock > 0;
```

Algunas condiciones útiles (todas en [Operadores y expresiones](07-Operadores-y-expresiones.md)):

| AstroDB                              | MariaDB                               |
|--------------------------------------|---------------------------------------|
| `DONDE ciudad = 'Madrid'`            | `WHERE ciudad = 'Madrid'`             |
| `DONDE precio ENTRE 10 Y 30`         | `WHERE precio BETWEEN 10 AND 30`      |
| `DONDE ciudad EN ('Madrid', 'Sevilla')` | `WHERE ciudad IN ('Madrid', 'Sevilla')` |
| `DONDE nombre PARECE 'L%'`           | `WHERE nombre LIKE 'L%'`              |
| `DONDE email ES NULO`                | `WHERE email IS NULL`                 |
| `DONDE NO (stock > 0)`               | `WHERE NOT (stock > 0)`               |

> Al comparar textos no se distinguen mayúsculas ni tildes, como en MariaDB:
> `DONDE ciudad = 'MADRID'` también encuentra `'Madrid'`.

## Ordenar: ORDENAR POR

```text
AstroDB [tienda]> SELECCIONAR nombre, precio, stock DE productos ORDENAR POR precio DESC LIMITE 3;
+------------------+--------+-------+
| nombre           | precio | stock |
+------------------+--------+-------+
| Portátil 14"     | 799.00 |    10 |
| Teclado mecánico |  89.50 |    40 |
| Cafetera         |  59.00 |     0 |
+------------------+--------+-------+
```

* `ASC` (o `ASCENDENTE`) ordena de menor a mayor; es lo que se hace si no pones nada.
* `DESC` (o `DESCENDENTE`) ordena de mayor a menor.
* Puedes ordenar por varias columnas: primero por la primera y, si empatan, por la segunda.
* Los `NULO` van **primero** en orden ascendente (como en MariaDB).

```text
AstroDB [tienda]> SELECCIONAR nombre, ciudad DE clientes ORDENAR POR ciudad, nombre;
+---------------+-----------+
| nombre        | ciudad    |
+---------------+-----------+
| Pablo Núñez   | NULL      |
| Lucía Romero  | Barcelona |
| Ana García    | Madrid    |
| Marta Sánchez | Madrid    |
| Luis Pérez    | Sevilla   |
| Jorge Ruiz    | Valencia  |
+---------------+-----------+
```

También puedes ordenar por un alias o por la posición de la columna en el resultado:
`ORDENAR POR 2 DESC` ordena por la segunda columna.

> Sin `ORDENAR POR` el orden de las filas **no está garantizado**. Si el orden te importa,
> pídelo siempre.

## Limitar: LIMITE y DESPLAZAR

`LIMITE n` (`LIMIT n`) devuelve como mucho `n` filas. `DESPLAZAR m` (`OFFSET m`) se salta las
`m` primeras. Juntos sirven para **paginar** (página 2 de 3 en 3):

```text
AstroDB [tienda]> SELECCIONAR nombre, precio DE productos ORDENAR POR precio LIMITE 3 DESPLAZAR 3;
+-----------------------+--------+
| nombre                | precio |
+-----------------------+--------+
| Balón de fútbol       |  24.00 |
| Libro de SQL          |  29.99 |
| Lámpara de escritorio |  34.95 |
+-----------------------+--------+
```

La forma corta `LIMITE 3, 3` (desplazamiento, cantidad) también existe, como `LIMIT 3, 3` en MariaDB.

## Quitar repetidos: DISTINTO

```text
AstroDB [tienda]> SELECCIONAR DISTINTO ciudad DE clientes;
+-----------+
| ciudad    |
+-----------+
| Madrid    |
| Sevilla   |
| Valencia  |
| Barcelona |
| NULL      |
+-----------+
```

```mariadb
SELECT DISTINCT ciudad FROM clientes;
```

## Resultado en vertical: \G

Cuando una fila tiene muchas columnas, termina la sentencia con `\G` en vez de `;`:

```text
AstroDB [tienda]> SELECCIONAR * DE productos DONDE id = 2\G
*************************** 1. fila ***************************
          id: 2
      nombre: Ratón inalámbrico
categoria_id: 1
      precio: 19.90
       stock: 150
1 fila en el conjunto (0,00 seg)
```

## El orden en que se ejecuta una consulta

Aunque se escribe empezando por `SELECCIONAR`, el motor la ejecuta en este orden. Entenderlo
explica muchos errores:

1. **DE** y **UNIR**: junta las tablas.
2. **DONDE**: filtra filas.
3. **AGRUPAR POR**: forma grupos.
4. **TENIENDO**: filtra grupos.
5. **SELECCIONAR**: calcula las columnas del resultado (y sus alias).
6. **DISTINTO**: quita repetidos.
7. **ORDENAR POR**: ordena (aquí ya se pueden usar los alias).
8. **LIMITE / DESPLAZAR**: recorta.

Por eso **no puedes usar un alias en el `DONDE`** (todavía no existe), pero sí en el
`ORDENAR POR`.

← [Insertar, actualizar y eliminar](05-Insertar-actualizar-eliminar.md) · Siguiente: [Operadores y expresiones →](07-Operadores-y-expresiones.md)
