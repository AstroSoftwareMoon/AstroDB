# 5. Insertar, actualizar y eliminar

Estas tres sentencias cambian las **filas** de una tabla (son el *DML*):

| AstroDB          | MariaDB        | Qué hace                    |
|------------------|----------------|-----------------------------|
| `INSERTAR EN`    | `INSERT INTO`  | Añade filas nuevas.         |
| `ACTUALIZAR`     | `UPDATE`       | Cambia filas que ya existen.|
| `ELIMINAR DE`    | `DELETE FROM`  | Quita filas.                |

## INSERTAR

```text
INSERTAR EN tabla (columna1, columna2, ...) VALORES (valor1, valor2, ...);
```

```mariadb
INSERT INTO tabla (columna1, columna2, ...) VALUES (valor1, valor2, ...);
```

```text
AstroDB [tienda]> INSERTAR EN categorias (nombre) VALORES ('Juguetes');
Consulta OK, 1 fila afectada (0,00 seg)

AstroDB [tienda]> SELECCIONAR ULTIMO_ID_INSERTADO();
+-----------------------+
| ULTIMO_ID_INSERTADO() |
+-----------------------+
|                     5 |
+-----------------------+
```

`ULTIMO_ID_INSERTADO()` (`LAST_INSERT_ID()`) devuelve el número que `AUTO_INCREMENTO` acaba de
generar en tu conexión. Es muy útil para insertar después filas relacionadas.

### Varias filas de una vez

```text
AstroDB [tienda]> INSERTAR EN clientes (nombre, ciudad) VALORES ('Sara Gil', 'Bilbao'), ('Iván Mora', 'Madrid');
Consulta OK, 2 filas afectadas (0,00 seg)
Registros: 2  Duplicados: 0  Advertencias: 0

AstroDB [tienda]> SELECCIONAR * DE clientes DONDE id > 6;
+----+-----------+-------+--------+------------+
| id | nombre    | email | ciudad | fecha_alta |
+----+-----------+-------+--------+------------+
|  7 | Sara Gil  | NULL  | Bilbao | 2024-01-01 |
|  8 | Iván Mora | NULL  | Madrid | 2024-01-01 |
+----+-----------+-------+--------+------------+
```

Las columnas que no indicas reciben su valor **por defecto**: `id` el siguiente número,
`email` `NULO` y `fecha_alta` el `POR DEFECTO '2024-01-01'` de la tabla.

### Sin lista de columnas

Si no pones la lista de columnas, hay que dar un valor para **todas**, en el orden de la tabla:

```sql
INSERTAR EN categorias VALORES (10, 'Música');
```

Es más cómodo de escribir pero más frágil: si un día añades una columna, la sentencia deja de
funcionar con el error `1136: El número de columnas no coincide con el número de valores`.

### El valor POR DEFECTO

Puedes pedir explícitamente el valor por defecto de una columna:

```sql
INSERTAR EN productos (nombre, precio, stock) VALORES ('Pelota', 5, POR DEFECTO);
```

```mariadb
INSERT INTO productos (nombre, precio, stock) VALUES ('Pelota', 5, DEFAULT);
```

### Insertar el resultado de una consulta

```sql
CREAR TABLA clientes_madrid (id ENTERO, nombre CADENA(100));
INSERTAR EN clientes_madrid SELECCIONAR id, nombre DE clientes DONDE ciudad = 'Madrid';
```

```mariadb
CREATE TABLE clientes_madrid (id INT, nombre VARCHAR(100));
INSERT INTO clientes_madrid SELECT id, nombre FROM clientes WHERE ciudad = 'Madrid';
```

### Cuando algo falla

Si una fila incumple una regla, **la sentencia entera se cancela** (ninguna fila se inserta):

```text
AstroDB [tienda]> INSERTAR EN categorias (nombre) VALORES ('Hogar');
ERROR 1062 (23000): Entrada duplicada 'Hogar' para la clave 'nombre'
AstroDB [tienda]> INSERTAR EN clientes (email) VALORES ('x@x.es');
ERROR 1364 (HY000): El campo 'nombre' no tiene un valor por defecto
```

Con `INSERTAR IGNORAR` (`INSERT IGNORE`) las filas duplicadas se saltan y el resto se inserta:

```text
AstroDB [tienda]> INSERTAR IGNORAR EN categorias (nombre) VALORES ('Hogar'), ('Jardín');
Consulta OK, 1 fila afectada (0,00 seg)
Registros: 2  Duplicados: 1  Advertencias: 0
```

## ACTUALIZAR

```sql
ACTUALIZAR tabla ESTABLECER columna1 = valor1, columna2 = valor2 DONDE condición;
```

```mariadb
UPDATE tabla SET columna1 = valor1, columna2 = valor2 WHERE condición;
```

Ejemplo: bajar un 10 % los libros (categoría 3):

```text
AstroDB [tienda]> ACTUALIZAR productos ESTABLECER precio = precio * 0.90 DONDE categoria_id = 3;
Consulta OK, 2 filas afectadas (0,00 seg)
Filas coincidentes: 2  Cambiadas: 2  Advertencias: 0

AstroDB [tienda]> SELECCIONAR nombre, precio DE productos DONDE categoria_id = 3;
+---------------------+--------+
| nombre              | precio |
+---------------------+--------+
| Novela "El Quijote" |  11.25 |
| Libro de SQL        |  26.99 |
+---------------------+--------+
```

* **Filas coincidentes** son las que cumplen el `DONDE`.
* **Cambiadas** son las que de verdad han cambiado. Si pones el mismo valor que ya tenían, no
  cuentan:

```text
AstroDB [tienda]> ACTUALIZAR productos ESTABLECER stock = 0 DONDE stock = 0;
Consulta OK, 0 filas afectadas (0,00 seg)
Filas coincidentes: 1  Cambiadas: 0  Advertencias: 0
```

Varias columnas a la vez:

```sql
ACTUALIZAR productos ESTABLECER stock = stock + 10, precio = 60 DONDE nombre = 'Cafetera';
```

> Igual que en MariaDB, las asignaciones se hacen **de izquierda a derecha**: en
> `ESTABLECER a = 5, b = a`, la columna `b` recibe el **nuevo** valor de `a` (5).

Las reglas de la tabla se siguen cumpliendo:

```text
AstroDB [tienda]> ACTUALIZAR productos ESTABLECER precio = -5 DONDE id = 1;
ERROR 4025 (23000): Restricción VERIFICAR `precio` fallida para `tienda`.`productos`
```

## ELIMINAR

```sql
ELIMINAR DE tabla DONDE condición;
```

```mariadb
DELETE FROM tabla WHERE condición;
```

```sql
ELIMINAR DE productos DONDE stock = 0;
```

Si un cliente tiene pedidos y la clave foránea dice `AL ELIMINAR CASCADA`, al eliminar el
cliente también se eliminan sus pedidos (y las líneas de esos pedidos):

```text
AstroDB [tienda]> ELIMINAR DE clientes DONDE id = 1;
Consulta OK, 1 fila afectada (0,00 seg)

AstroDB [tienda]> SELECCIONAR CONTAR(*) DE pedidos DONDE cliente_id = 1;
+-----------+
| CONTAR(*) |
+-----------+
|         0 |
+-----------+
```

Más sobre esto en [Restricciones y claves](12-Restricciones-y-claves.md#acciones-al-eliminar-y-al-actualizar).

## ¡Cuidado con olvidar el DONDE!

```sql
ACTUALIZAR productos ESTABLECER precio = 0;   -- ¡pone TODOS los precios a 0!
ELIMINAR DE clientes;                         -- ¡elimina TODOS los clientes!
```

Es el error más famoso de SQL. Consejos:

1. Escribe primero un `SELECCIONAR` con el mismo `DONDE` para ver qué filas vas a tocar.
2. Usa una [transacción](14-Transacciones.md): si te equivocas, `REVERTIR` lo deshace.
3. Puedes limitar el número de filas con `LIMITE`:

```sql
ELIMINAR DE pedidos DONDE estado = 'pendiente' ORDENAR POR fecha LIMITE 1;
```

```mariadb
DELETE FROM pedidos WHERE estado = 'pendiente' ORDER BY fecha LIMIT 1;
```

← [Bases de datos y tablas](04-Bases-de-datos-y-tablas.md) · Siguiente: [Consultas con SELECCIONAR →](06-Consultas-SELECCIONAR.md)
