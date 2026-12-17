# 13. Índices y vistas

## Índices (INDEX)

Un **índice** es como el índice alfabético de un libro: en vez de leer todas las páginas para
encontrar "Sevilla", vas directo a la página correcta. En una base de datos real los índices
hacen que `DONDE`, `UNIR` y `ORDENAR POR` vayan mucho más rápido en tablas grandes.

| AstroDB                                      | MariaDB                                   |
|----------------------------------------------|-------------------------------------------|
| `CREAR INDICE idx SOBRE tabla (col)`         | `CREATE INDEX idx ON tabla (col)`         |
| `CREAR INDICE UNICO idx SOBRE tabla (col)`   | `CREATE UNIQUE INDEX idx ON tabla (col)`  |
| `BORRAR INDICE idx SOBRE tabla`              | `DROP INDEX idx ON tabla`                 |
| `ALTERAR TABLA t AGREGAR INDICE idx (col)`   | `ALTER TABLE t ADD INDEX idx (col)`       |
| `ALTERAR TABLA t BORRAR INDICE idx`          | `ALTER TABLE t DROP INDEX idx`            |
| `MOSTRAR INDICES DE tabla`                   | `SHOW INDEX FROM tabla`                   |
| `INDICE idx (col)` dentro de `CREAR TABLA`   | `INDEX idx (col)` inside `CREATE TABLE`   |

> En inglés `UNIQUE` va delante (`CREATE UNIQUE INDEX`). En AstroDB puedes escribir
> `CREAR INDICE UNICO` (más natural en español) o `CREAR UNICO INDICE`; los dos valen.

```sql
CREAR INDICE idx_ciudad SOBRE clientes (ciudad);
MOSTRAR INDICES DE clientes;
```

```mariadb
CREATE INDEX idx_ciudad ON clientes (ciudad);
SHOW INDEX FROM clientes;
```

```text
+----------+----------+--------------+-----------+----------------+------+
| Tabla    | No_unico | Nombre_clave | Secuencia | Nombre_columna | Nulo |
+----------+----------+--------------+-----------+----------------+------+
| clientes |        0 | PRIMARIA     |         1 | id             |      |
| clientes |        0 | email        |         1 | email          | SI   |
| clientes |        1 | idx_ciudad   |         1 | ciudad         | SI   |
+----------+----------+--------------+-----------+----------------+------+
```

- La **clave primaria** y cada columna **UNICO** tienen siempre un índice (por eso salen
  `PRIMARIA` y `email`).
- `No_unico = 0` quiere decir que el índice no admite valores repetidos.

Un **índice único** es otra forma de crear una restricción `UNICO`:

```sql
CREAR INDICE UNICO idx_nombre SOBRE clientes (nombre);
INSERTAR EN clientes (nombre, email, ciudad) VALORES ('Ana García', 'otra@x.com', 'Lugo');
```

```text
ERROR 1062 (23000): Entrada duplicada 'Ana García' para la clave 'idx_nombre'
```

Un índice puede tener **varias columnas**: `CREAR INDICE idx_ciudad_nombre SOBRE clientes
(ciudad, nombre);`. Sirve para buscar por `ciudad` o por `ciudad` y `nombre` juntos.

### ¿Cuándo crear un índice?

- En columnas que usas mucho en `DONDE`, `UNIR ... SOBRE` u `ORDENAR POR`.
- En las columnas de **claves foráneas** (MariaDB las crea automáticamente).
- **No** en todas las columnas: cada índice ocupa espacio y hace más lentos los `INSERTAR`,
  `ACTUALIZAR` y `ELIMINAR`, porque hay que mantenerlo al día.

> 🎓 **Nota sobre AstroDB**: AstroDB es una base de datos para aprender. Comprueba y
> mantiene los índices únicos, pero sus consultas recorren las tablas fila a fila, así que en
> AstroDB un índice no acelera nada. En MariaDB sí, y muchísimo: en una tabla con millones de
> filas la diferencia es de segundos a milisegundos. Para ver si MariaDB usa un índice se
> escribe `EXPLAIN SELECT ...`.

## Vistas (VIEW)

Una **vista** es una consulta guardada con nombre. Se consulta como si fuera una tabla, pero no
guarda datos: cada vez que la usas se vuelve a ejecutar la consulta, así que siempre muestra
los datos actuales.

| AstroDB                                        | MariaDB                                      |
|------------------------------------------------|----------------------------------------------|
| `CREAR VISTA v COMO SELECCIONAR ...`           | `CREATE VIEW v AS SELECT ...`                |
| `CREAR O REEMPLAZAR VISTA v COMO ...`          | `CREATE OR REPLACE VIEW v AS ...`            |
| `BORRAR VISTA v` / `BORRAR VISTA SI EXISTE v`  | `DROP VIEW v` / `DROP VIEW IF EXISTS v`      |
| `MOSTRAR CREAR VISTA v`                        | `SHOW CREATE VIEW v`                         |

```sql
CREAR VISTA productos_caros COMO
  SELECCIONAR nombre, precio DE productos DONDE precio > 50;

SELECCIONAR * DE productos_caros ORDENAR POR precio DESC;
```

```mariadb
CREATE VIEW productos_caros AS
  SELECT nombre, precio FROM productos WHERE precio > 50;

SELECT * FROM productos_caros ORDER BY precio DESC;
```

```text
+------------------+--------+
| nombre           | precio |
+------------------+--------+
| Portátil 14"     | 799.00 |
| Teclado mecánico |  89.50 |
| Cafetera         |  59.00 |
+------------------+--------+
```

La base de datos de ejemplo ya trae una vista, `resumen_clientes`, que esconde una consulta
con tres tablas y agrupación:

```sql
SELECCIONAR * DE resumen_clientes;
```

```text
+---------------+---------+---------------+
| nombre        | pedidos | total_gastado |
+---------------+---------+---------------+
| Ana García    |       2 |        868.79 |
| Lucía Romero  |       1 |         69.90 |
| Luis Pérez    |       1 |         61.50 |
| Marta Sánchez |       2 |        181.88 |
+---------------+---------+---------------+
```

Para ver cómo está definida:

```text
AstroDB [tienda]> MOSTRAR CREAR VISTA resumen_clientes\G
*************************** 1. fila ***************************
      Vista: resumen_clientes
Crear Vista: CREAR VISTA `resumen_clientes` COMO SELECCIONAR c.nombre, CONTAR(DISTINTO p.id) COMO pedidos,
         SUMAR(l.cantidad * l.precio_unidad) COMO total_gastado
  DE clientes c
  UNIR pedidos p SOBRE p.cliente_id = c.id
  UNIR lineas_pedido l SOBRE l.pedido_id = p.id
  AGRUPAR POR c.nombre
```

Las vistas aparecen en `MOSTRAR TABLAS`, igual que en MariaDB.

### ¿Para qué sirven?

- **Simplificar**: escribes una consulta complicada una vez y luego solo `SELECCIONAR * DE vista`.
- **Seguridad**: en MariaDB puedes dar permiso para ver la vista sin dar acceso a la tabla
  entera (por ejemplo, sin la columna de sueldos).
- **Compatibilidad**: si cambias las tablas, puedes mantener una vista con la forma antigua
  para que los programas viejos sigan funcionando.

### Vistas de solo lectura

En AstroDB las vistas son **de solo lectura**: para cambiar datos hay que usar las tablas.

```text
AstroDB [tienda]> ACTUALIZAR resumen_clientes ESTABLECER nombre = 'x';
ERROR 1288 (HY000): La tabla destino resumen_clientes de ACTUALIZAR no es actualizable
```

En MariaDB, las vistas **simples** (una sola tabla, sin `GROUP BY`, `DISTINCT`, funciones de
agregado ni `UNION`) sí admiten `UPDATE`, `INSERT` y `DELETE`, que modifican la tabla de
debajo. Las vistas con agrupación, como `resumen_clientes`, tampoco son actualizables en
MariaDB y dan este mismo error 1288.

← [Restricciones y claves](12-Restricciones-y-claves.md) · Siguiente: [Transacciones →](14-Transacciones.md)
