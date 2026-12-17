# 19. Ejercicios

Practica con la base de datos de ejemplo. Antes de empezar, cárgala (o recárgala para
dejarla como nueva):

```text
$ astrodb < ejemplos/tienda.sql
$ astrodb tienda
```

Intenta cada ejercicio antes de abrir la solución. Cada solución trae también la versión en
MariaDB y el resultado esperado. Si cambias datos (nivel 4), vuelve a cargar `tienda.sql`
cuando termines.

Recuerda las tablas: `clientes`, `categorias`, `productos`, `pedidos`, `lineas_pedido` y la
vista `resumen_clientes`. Usa `DESCRIBIR tabla;` para ver sus columnas.

---

## Nivel 1: consultas sencillas

**1.1** Nombre y email de los clientes de Madrid.

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre, email DE clientes DONDE ciudad = 'Madrid';
```

```mariadb
SELECT nombre, email FROM clientes WHERE ciudad = 'Madrid';
```

```text
+---------------+-----------------+
| nombre        | email           |
+---------------+-----------------+
| Ana García    | ana@correo.es   |
| Marta Sánchez | marta@correo.es |
+---------------+-----------------+
```
</details>

**1.2** Los 3 productos más caros, con su precio.

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre, precio DE productos ORDENAR POR precio DESC LIMITE 3;
```

```mariadb
SELECT nombre, precio FROM productos ORDER BY precio DESC LIMIT 3;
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
</details>

**1.3** Productos con menos de 20 unidades en stock (hay que reponerlos).

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre, stock DE productos DONDE stock < 20;
```

```mariadb
SELECT nombre, stock FROM productos WHERE stock < 20;
```

```text
+-------------------+-------+
| nombre            | stock |
+-------------------+-------+
| Portátil 14"      |    10 |
| Cafetera          |     0 |
| Esterilla de yoga |    12 |
+-------------------+-------+
```
</details>

**1.4** Clientes a los que les falta el email o la ciudad.

<details><summary>Solución</summary>

Con `NULO` no vale `=`: hay que usar `ES NULO`.

```sql
SELECCIONAR nombre DE clientes DONDE email ES NULO O ciudad ES NULO;
```

```mariadb
SELECT nombre FROM clientes WHERE email IS NULL OR ciudad IS NULL;
```

```text
+-------------+
| nombre      |
+-------------+
| Jorge Ruiz  |
| Pablo Núñez |
+-------------+
```
</details>

**1.5** Productos cuyo nombre contiene "libro" o "novela" (da igual mayúsculas o minúsculas).

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre, precio DE productos
DONDE nombre PARECE '%libro%' O nombre PARECE '%novela%';
```

```mariadb
SELECT nombre, precio FROM productos
WHERE nombre LIKE '%libro%' OR nombre LIKE '%novela%';
```

```text
+---------------------+--------+
| nombre              | precio |
+---------------------+--------+
| Novela "El Quijote" |  12.50 |
| Libro de SQL        |  29.99 |
+---------------------+--------+
```
</details>

---

## Nivel 2: agrupar

**2.1** ¿Cuántos clientes hay y cuántos tienen email?

<details><summary>Solución</summary>

`CONTAR(*)` cuenta filas; `CONTAR(columna)` cuenta los valores que no son `NULO`.

```sql
SELECCIONAR CONTAR(*) COMO clientes, CONTAR(email) COMO con_email DE clientes;
```

```mariadb
SELECT COUNT(*) AS clientes, COUNT(email) AS con_email FROM clientes;
```

```text
+----------+-----------+
| clientes | con_email |
+----------+-----------+
|        6 |         5 |
+----------+-----------+
```
</details>

**2.2** Número de pedidos en cada estado.

<details><summary>Solución</summary>

```sql
SELECCIONAR estado, CONTAR(*) COMO pedidos DE pedidos AGRUPAR POR estado;
```

```mariadb
SELECT estado, COUNT(*) AS pedidos FROM pedidos GROUP BY estado;
```

```text
+-----------+---------+
| estado    | pedidos |
+-----------+---------+
| entregado |       3 |
| enviado   |       2 |
| pendiente |       1 |
+-----------+---------+
```
</details>

**2.3** Para cada categoría con al menos 2 productos: cuántos productos tiene y su precio
medio.

<details><summary>Solución</summary>

La condición sobre `CONTAR` va en `TENIENDO`, no en `DONDE`.

```sql
SELECCIONAR categoria_id, CONTAR(*) COMO productos, PROMEDIO(precio) COMO precio_medio
DE productos AGRUPAR POR categoria_id TENIENDO CONTAR(*) >= 2;
```

```mariadb
SELECT categoria_id, COUNT(*) AS productos, AVG(precio) AS precio_medio
FROM productos GROUP BY categoria_id HAVING COUNT(*) >= 2;
```

```text
+--------------+-----------+--------------+
| categoria_id | productos | precio_medio |
+--------------+-----------+--------------+
|            1 |         3 |   302.800000 |
|            2 |         2 |    46.975000 |
|            3 |         2 |    21.245000 |
+--------------+-----------+--------------+
```
</details>

**2.4** Importe total de cada pedido (cantidad × precio de sus líneas), del más caro al más
barato.

<details><summary>Solución</summary>

```sql
SELECCIONAR pedido_id COMO pedido, SUMAR(cantidad * precio_unidad) COMO total
DE lineas_pedido AGRUPAR POR pedido_id ORDENAR POR total DESC;
```

```mariadb
SELECT pedido_id AS pedido, SUM(cantidad * precio_unidad) AS total
FROM lineas_pedido GROUP BY pedido_id ORDER BY total DESC;
```

```text
+--------+--------+
| pedido | total  |
+--------+--------+
|      1 | 838.80 |
|      4 | 109.40 |
|      6 |  72.48 |
|      5 |  69.90 |
|      3 |  61.50 |
|      2 |  29.99 |
+--------+--------+
```
</details>

**2.5** Para cada ciudad, la lista de sus clientes separados por comas (sin los clientes sin
ciudad).

<details><summary>Solución</summary>

```sql
SELECCIONAR ciudad, GRUPO_CONCATENAR(nombre SEPARADOR ', ') COMO clientes
DE clientes DONDE ciudad NO ES NULO AGRUPAR POR ciudad;
```

```mariadb
SELECT ciudad, GROUP_CONCAT(nombre SEPARATOR ', ') AS clientes
FROM clientes WHERE ciudad IS NOT NULL GROUP BY ciudad;
```

```text
+-----------+---------------------------+
| ciudad    | clientes                  |
+-----------+---------------------------+
| Barcelona | Lucía Romero              |
| Madrid    | Ana García, Marta Sánchez |
| Sevilla   | Luis Pérez                |
| Valencia  | Jorge Ruiz                |
+-----------+---------------------------+
```
</details>

---

## Nivel 3: uniones y subconsultas

**3.1** Todos los productos con el nombre de su categoría. Los productos sin categoría
deben salir con el texto "Sin categoría". Ordena por categoría y producto.

<details><summary>Solución</summary>

`UNIR IZQUIERDA` para no perder la esterilla, y `COALESCER` para cambiar el `NULO` por un texto.

```sql
SELECCIONAR pr.nombre COMO producto, COALESCER(cat.nombre, 'Sin categoría') COMO categoria
DE productos pr UNIR IZQUIERDA categorias cat SOBRE cat.id = pr.categoria_id
ORDENAR POR categoria, producto;
```

```mariadb
SELECT pr.nombre AS producto, COALESCE(cat.nombre, 'Sin categoría') AS categoria
FROM productos pr LEFT JOIN categorias cat ON cat.id = pr.categoria_id
ORDER BY categoria, producto;
```

```text
+-----------------------+---------------+
| producto              | categoria     |
+-----------------------+---------------+
| Balón de fútbol       | Deportes      |
| Cafetera              | Hogar         |
| Lámpara de escritorio | Hogar         |
| Portátil 14"          | Informática   |
| Ratón inalámbrico     | Informática   |
| Teclado mecánico      | Informática   |
| Libro de SQL          | Libros        |
| Novela "El Quijote"   | Libros        |
| Esterilla de yoga     | Sin categoría |
+-----------------------+---------------+
```
</details>

**3.2** Cuánto ha gastado cada cliente **solo en pedidos entregados**.

<details><summary>Solución</summary>

```sql
SELECCIONAR c.nombre, SUMAR(l.cantidad * l.precio_unidad) COMO total
DE clientes c
UNIR pedidos p       SOBRE p.cliente_id = c.id
UNIR lineas_pedido l SOBRE l.pedido_id = p.id
DONDE p.estado = 'entregado'
AGRUPAR POR c.nombre ORDENAR POR total DESC;
```

```mariadb
SELECT c.nombre, SUM(l.cantidad * l.precio_unidad) AS total
FROM clientes c
JOIN pedidos p       ON p.cliente_id = c.id
JOIN lineas_pedido l ON l.pedido_id = p.id
WHERE p.estado = 'entregado'
GROUP BY c.nombre ORDER BY total DESC;
```

```text
+--------------+--------+
| nombre       | total  |
+--------------+--------+
| Ana García   | 838.80 |
| Lucía Romero |  69.90 |
| Luis Pérez   |  61.50 |
+--------------+--------+
```
</details>

**3.3** Productos que nunca se han vendido.

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre DE productos
DONDE id NO EN (SELECCIONAR producto_id DE lineas_pedido);
```

```mariadb
SELECT nombre FROM productos
WHERE id NOT IN (SELECT producto_id FROM lineas_pedido);
```

```text
+-------------------+
| nombre            |
+-------------------+
| Cafetera          |
| Esterilla de yoga |
+-------------------+
```

También vale con `UNIR IZQUIERDA ... DONDE l.producto_id ES NULO` o con `NO EXISTE`.
</details>

**3.4** El producto del que más unidades se han vendido.

<details><summary>Solución</summary>

```sql
SELECCIONAR pr.nombre, SUMAR(l.cantidad) COMO unidades
DE productos pr UNIR lineas_pedido l SOBRE l.producto_id = pr.id
AGRUPAR POR pr.nombre
ORDENAR POR unidades DESC LIMITE 1;
```

```mariadb
SELECT pr.nombre, SUM(l.cantidad) AS unidades
FROM productos pr JOIN lineas_pedido l ON l.producto_id = pr.id
GROUP BY pr.nombre
ORDER BY unidades DESC LIMIT 1;
```

```text
+---------------------+----------+
| nombre              | unidades |
+---------------------+----------+
| Novela "El Quijote" |        4 |
+---------------------+----------+
```
</details>

**3.5** Clientes que han gastado más que la media de lo que gastan los clientes (usa la
vista `resumen_clientes`). Muestra también su ciudad.

<details><summary>Solución</summary>

```sql
SELECCIONAR c.nombre, c.ciudad, r.total_gastado
DE resumen_clientes r UNIR clientes c SOBRE c.nombre = r.nombre
DONDE r.total_gastado > (SELECCIONAR PROMEDIO(total_gastado) DE resumen_clientes);
```

```mariadb
SELECT c.nombre, c.ciudad, r.total_gastado
FROM resumen_clientes r JOIN clientes c ON c.nombre = r.nombre
WHERE r.total_gastado > (SELECT AVG(total_gastado) FROM resumen_clientes);
```

```text
+------------+--------+---------------+
| nombre     | ciudad | total_gastado |
+------------+--------+---------------+
| Ana García | Madrid |        868.79 |
+------------+--------+---------------+
```
</details>

**3.6** Clientes que no han hecho ningún pedido, usando `NO EXISTE`.

<details><summary>Solución</summary>

```sql
SELECCIONAR c.nombre DE clientes c
DONDE NO EXISTE (SELECCIONAR 1 DE pedidos p DONDE p.cliente_id = c.id);
```

```mariadb
SELECT c.nombre FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id);
```

```text
+-------------+
| nombre      |
+-------------+
| Jorge Ruiz  |
| Pablo Núñez |
+-------------+
```
</details>

---

## Nivel 4: expresiones, fechas y diseño

**4.1** Clasifica los productos en "barato" (menos de 20), "normal" (menos de 100) o "caro".

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre, precio,
  CASO CUANDO precio < 20  ENTONCES 'barato'
       CUANDO precio < 100 ENTONCES 'normal'
       SINO 'caro' FIN COMO gama
DE productos ORDENAR POR precio;
```

```mariadb
SELECT nombre, precio,
  CASE WHEN precio < 20  THEN 'barato'
       WHEN precio < 100 THEN 'normal'
       ELSE 'caro' END AS gama
FROM productos ORDER BY precio;
```

```text
+-----------------------+--------+--------+
| nombre                | precio | gama   |
+-----------------------+--------+--------+
| Novela "El Quijote"   |  12.50 | barato |
| Esterilla de yoga     |  18.75 | barato |
| Ratón inalámbrico     |  19.90 | barato |
| Balón de fútbol       |  24.00 | normal |
| Libro de SQL          |  29.99 | normal |
| Lámpara de escritorio |  34.95 | normal |
| Cafetera              |  59.00 | normal |
| Teclado mecánico      |  89.50 | normal |
| Portátil 14"          | 799.00 | caro   |
+-----------------------+--------+--------+
```
</details>

**4.2** Número de pedidos por mes, con el nombre del mes.

<details><summary>Solución</summary>

```sql
SELECCIONAR NOMBRE_MES(fecha) COMO mes, CONTAR(*) COMO pedidos
DE pedidos AGRUPAR POR MES(fecha), NOMBRE_MES(fecha) ORDENAR POR MES(fecha);
```

```mariadb
SELECT MONTHNAME(fecha) AS mes, COUNT(*) AS pedidos
FROM pedidos GROUP BY MONTH(fecha), MONTHNAME(fecha) ORDER BY MONTH(fecha);
```

```text
+-------+---------+
| mes   | pedidos |
+-------+---------+
| junio |       5 |
| julio |       1 |
+-------+---------+
```

(MariaDB devuelve los meses en inglés, `June`, salvo que cambies `lc_time_names` a `es_ES`.)
</details>

**4.3** ¿Cuántos días llevaba cada cliente dado de alta el 1 de julio de 2024?

<details><summary>Solución</summary>

```sql
SELECCIONAR nombre, fecha_alta, DIFERENCIA_DIAS('2024-07-01', fecha_alta) COMO dias
DE clientes ORDENAR POR dias DESC;
```

```mariadb
SELECT nombre, fecha_alta, DATEDIFF('2024-07-01', fecha_alta) AS dias
FROM clientes ORDER BY dias DESC;
```

```text
+---------------+------------+------+
| nombre        | fecha_alta | dias |
+---------------+------------+------+
| Ana García    | 2024-01-15 |  168 |
| Luis Pérez    | 2024-02-03 |  149 |
| Marta Sánchez | 2024-02-20 |  132 |
| Jorge Ruiz    | 2024-03-11 |  112 |
| Lucía Romero  | 2024-04-02 |   90 |
| Pablo Núñez   | 2024-05-19 |   43 |
+---------------+------------+------+
```
</details>

**4.4** Sube un 10 % el precio de los libros (categoría 3), redondeando a 2 decimales.

<details><summary>Solución</summary>

Antes de un `ACTUALIZAR`, comprueba con un `SELECCIONAR` y el mismo `DONDE` qué filas vas a
cambiar.

```sql
ACTUALIZAR productos ESTABLECER precio = REDONDEAR(precio * 1.10, 2) DONDE categoria_id = 3;
SELECCIONAR nombre, precio DE productos DONDE categoria_id = 3;
```

```mariadb
UPDATE productos SET precio = ROUND(precio * 1.10, 2) WHERE categoria_id = 3;
SELECT nombre, precio FROM productos WHERE categoria_id = 3;
```

```text
+---------------------+--------+
| nombre              | precio |
+---------------------+--------+
| Novela "El Quijote" |  13.75 |
| Libro de SQL        |  32.99 |
+---------------------+--------+
```
</details>

**4.5** Diseña una tabla `valoraciones` donde los clientes puntúan productos de 1 a 5
estrellas, con un comentario opcional. Reglas:
- cada cliente solo puede valorar una vez cada producto;
- si se borra el producto o el cliente, se borran sus valoraciones.

Inserta algunas valoraciones y calcula la media de estrellas de cada producto.

<details><summary>Solución</summary>

```sql
CREAR TABLA valoraciones (
  id          ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  producto_id ENTERO NO NULO,
  cliente_id  ENTERO NO NULO,
  estrellas   ENTERO NO NULO VERIFICAR (estrellas ENTRE 1 Y 5),
  comentario  TEXTO,
  UNICO (producto_id, cliente_id),
  CLAVE FORANEA (producto_id) REFERENCIA productos (id) AL ELIMINAR CASCADA,
  CLAVE FORANEA (cliente_id)  REFERENCIA clientes (id)  AL ELIMINAR CASCADA
);

INSERTAR EN valoraciones (producto_id, cliente_id, estrellas, comentario) VALORES
  (1, 1, 5, '¡Genial!'), (2, 1, 4, NULO), (2, 3, 2, 'Se rompió');

SELECCIONAR pr.nombre, PROMEDIO(v.estrellas) COMO media, CONTAR(*) COMO opiniones
DE valoraciones v UNIR productos pr SOBRE pr.id = v.producto_id
AGRUPAR POR pr.nombre;
```

```mariadb
CREATE TABLE valoraciones (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  producto_id INT NOT NULL,
  cliente_id  INT NOT NULL,
  estrellas   INT NOT NULL CHECK (estrellas BETWEEN 1 AND 5),
  comentario  TEXT,
  UNIQUE (producto_id, cliente_id),
  FOREIGN KEY (producto_id) REFERENCES productos (id) ON DELETE CASCADE,
  FOREIGN KEY (cliente_id)  REFERENCES clientes (id)  ON DELETE CASCADE
);
```

```text
+-------------------+--------+-----------+
| nombre            | media  | opiniones |
+-------------------+--------+-----------+
| Portátil 14"      | 5.0000 |         1 |
| Ratón inalámbrico | 3.0000 |         2 |
+-------------------+--------+-----------+
```

Comprueba que las reglas funcionan:

```text
AstroDB [tienda]> INSERTAR EN valoraciones (producto_id, cliente_id, estrellas) VALORES (1, 2, 6);
ERROR 4025 (23000): Restricción VERIFICAR `estrellas` fallida para `tienda`.`valoraciones`
```
</details>

**4.6** (Reto) Haz una transacción que cree un pedido de Jorge Ruiz (cliente 4) con 2
balones de fútbol (producto 8) al precio actual, y que baje el stock. Comprueba el resultado
y **revierte** la transacción. Después, comprueba que todo quedó como estaba.

<details><summary>Solución</summary>

```sql
INICIAR TRANSACCION;
INSERTAR EN pedidos (cliente_id, fecha) VALORES (4, FECHA_ACTUAL());
INSERTAR EN lineas_pedido (pedido_id, producto_id, cantidad, precio_unidad)
  SELECCIONAR ULTIMO_ID_INSERTADO(), id, 2, precio DE productos DONDE id = 8;
ACTUALIZAR productos ESTABLECER stock = stock - 2 DONDE id = 8;

SELECCIONAR * DE pedidos DONDE cliente_id = 4;
SELECCIONAR stock DE productos DONDE id = 8;

REVERTIR;

SELECCIONAR * DE pedidos DONDE cliente_id = 4;      -- conjunto vacío
SELECCIONAR stock DE productos DONDE id = 8;        -- 60 otra vez
```

```mariadb
START TRANSACTION;
INSERT INTO pedidos (cliente_id, fecha) VALUES (4, CURDATE());
INSERT INTO lineas_pedido (pedido_id, producto_id, cantidad, precio_unidad)
  SELECT LAST_INSERT_ID(), id, 2, precio FROM productos WHERE id = 8;
UPDATE productos SET stock = stock - 2 WHERE id = 8;
ROLLBACK;
```

Fíjate en el truco de `INSERTAR ... SELECCIONAR` para copiar el precio actual del producto
sin escribirlo a mano.
</details>

---

¿Has terminado? Ya sabes lo esencial de SQL. Todo lo que has aprendido sirve en MariaDB y
MySQL cambiando las palabras por las de la columna "MariaDB". Muchas cosas sirven también en
PostgreSQL, SQLite o SQL Server, porque todos siguen el estándar SQL.

← [Diccionario español-inglés](18-Diccionario-espanol-ingles.md) · Siguiente: [Cómo funciona por dentro →](20-Como-funciona-por-dentro.md)
