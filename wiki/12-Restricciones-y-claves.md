# 12. Restricciones y claves

Las **restricciones** (*constraints*) son reglas que la base de datos hace cumplir siempre.
Así, aunque un programa tenga un fallo, no podrán entrar datos imposibles: dos clientes con el
mismo DNI, un pedido de un cliente que no existe, una edad negativa...

| AstroDB                     | MariaDB              | Qué garantiza                                     |
|-----------------------------|----------------------|---------------------------------------------------|
| `NO NULO`                   | `NOT NULL`           | La columna siempre tiene valor                    |
| `POR DEFECTO valor`         | `DEFAULT value`      | Valor que se usa si no se indica ninguno          |
| `UNICO`                     | `UNIQUE`             | No hay dos filas con el mismo valor               |
| `CLAVE PRIMARIA`            | `PRIMARY KEY`        | Identifica cada fila: única y no nula             |
| `AUTO_INCREMENTO`           | `AUTO_INCREMENT`     | Numera las filas automáticamente                  |
| `CLAVE FORANEA ... REFERENCIA` | `FOREIGN KEY ... REFERENCES` | El valor existe en otra tabla          |
| `VERIFICAR (condición)`     | `CHECK (condition)`  | La condición se cumple en todas las filas         |
| `RESTRICCION nombre`        | `CONSTRAINT name`    | Pone nombre a una restricción                     |

## Un ejemplo con casi todo

```sql
CREAR TABLA socios (
  id     ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  dni    CADENA(9) NO NULO UNICO,
  nombre CADENA(60) NO NULO,
  edad   ENTERO VERIFICAR (edad >= 18),
  cuota  DECIMAL(6,2) POR DEFECTO 30.00
);
INSERTAR EN socios (dni, nombre, edad) VALORES ('12345678A', 'Ana', 30);
```

```mariadb
CREATE TABLE socios (
  id     INT AUTO_INCREMENT PRIMARY KEY,
  dni    VARCHAR(9) NOT NULL UNIQUE,
  nombre VARCHAR(60) NOT NULL,
  edad   INT CHECK (edad >= 18),
  cuota  DECIMAL(6,2) DEFAULT 30.00
);
INSERT INTO socios (dni, nombre, edad) VALUES ('12345678A', 'Ana', 30);
```

```text
+----+-----------+--------+------+-------+
| id | dni       | nombre | edad | cuota |
+----+-----------+--------+------+-------+
|  1 | 12345678A | Ana    |   30 | 30.00 |
+----+-----------+--------+------+-------+
```

Fíjate en que `id` y `cuota` se rellenaron solos. Ahora mira lo que pasa al intentar saltarse
las reglas:

```text
AstroDB [tienda]> INSERTAR EN socios (dni, nombre, edad) VALORES ('12345678A', 'Otra', 40);
ERROR 1062 (23000): Entrada duplicada '12345678A' para la clave 'dni'

AstroDB [tienda]> INSERTAR EN socios (dni, edad) VALORES ('87654321B', 40);
ERROR 1364 (HY000): El campo 'nombre' no tiene un valor por defecto

AstroDB [tienda]> INSERTAR EN socios (dni, nombre, edad) VALORES ('87654321B', NULO, 25);
ERROR 1048 (23000): La columna 'nombre' no puede ser nula

AstroDB [tienda]> INSERTAR EN socios (dni, nombre, edad) VALORES ('87654321B', 'Leo', 15);
ERROR 4025 (23000): Restricción VERIFICAR `edad` fallida para `tienda`.`socios`
```

Son los mismos códigos de error que da MariaDB, así que puedes buscarlos en internet.

## NO NULO y POR DEFECTO

- Una columna sin `NO NULO` admite `NULO`. Si no le das valor, queda `NULO`.
- Una columna `NO NULO` sin `POR DEFECTO` es **obligatoria** al insertar (error 1364).
- `POR DEFECTO` admite números, textos, `NULO`, `VERDADERO`/`FALSO` y también
  `FECHA_ACTUAL()`/`AHORA()` (`CURRENT_DATE`/`NOW()`).

```sql
CREAR TABLA notas (
  id     ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  texto  TEXTO NO NULO,
  creada FECHA_HORA POR DEFECTO AHORA(),
  leida  BOOLEANO NO NULO POR DEFECTO FALSO
);
```

## Clave primaria (PRIMARY KEY)

Cada tabla debería tener una. Es el "DNI" de la fila: **única** y **nunca nula**. Puede estar
formada por varias columnas (**clave compuesta**); entonces se escribe aparte:

```sql
CREAR TABLA t (a ENTERO, b ENTERO, CLAVE PRIMARIA (a, b));
INSERTAR EN t VALORES (1, 1), (1, 2);
INSERTAR EN t VALORES (1, 2);
```

```text
ERROR 1062 (23000): Entrada duplicada '1-2' para la clave 'PRIMARIA'
```

(MariaDB llama a esa clave `'PRIMARY'`.) Repetir `1` en `a` está permitido; lo que no puede
repetirse es la **pareja** `(1, 2)`.

### AUTO_INCREMENTO

Si la clave primaria es un entero con `AUTO_INCREMENTO`, no hace falta darle valor: se usa el
mayor número usado hasta ahora + 1. Con `ULTIMO_ID_INSERTADO()` (`LAST_INSERT_ID()`) sabes
qué número se asignó. Igual que en MariaDB, los números **no se reutilizan** aunque borres
filas (salvo con `VACIAR TABLA`, que reinicia el contador).

## UNICO (UNIQUE)

Como la clave primaria, pero:
- puede haber varias por tabla,
- **sí admite `NULO`**, y además varias filas pueden tener `NULO` (un valor desconocido no se
  considera igual a otro).

```sql
CREAR TABLA usuarios (
  id    ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  email CADENA(100) UNICO,
  alias CADENA(30),
  RESTRICCION alias_unico UNICO (alias)
);
```

## Claves foráneas (FOREIGN KEY)

Una **clave foránea** dice: "el valor de esta columna tiene que existir en la clave de otra
tabla". En la tienda, `pedidos.cliente_id` apunta a `clientes.id`:

```sql
CREAR TABLA pedidos (
  id         ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  cliente_id ENTERO NO NULO,
  fecha      FECHA NO NULO,
  RESTRICCION fk_pedido_cliente
    CLAVE FORANEA (cliente_id) REFERENCIA clientes (id)
    AL ELIMINAR CASCADA
);
```

```mariadb
CREATE TABLE pedidos (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  cliente_id INT NOT NULL,
  fecha      DATE NOT NULL,
  CONSTRAINT fk_pedido_cliente
    FOREIGN KEY (cliente_id) REFERENCES clientes (id)
    ON DELETE CASCADE
);
```

Se llama tabla **padre** a la referenciada (`clientes`) e **hija** a la que tiene la clave
foránea (`pedidos`). Hay dos errores típicos:

```text
AstroDB [tienda]> INSERTAR EN pedidos (cliente_id, fecha) VALORES (99, '2024-08-01');
ERROR 1452 (23000): No se puede agregar o actualizar una fila hija: falla una restricción de clave foránea (`tienda`.`pedidos`, RESTRICCION `fk_pedido_cliente` CLAVE FORANEA (`cliente_id`) REFERENCIA `clientes` (`id`))

AstroDB [tienda]> ELIMINAR DE categorias DONDE id = 4;
ERROR 1451 (23000): No se puede eliminar o actualizar una fila padre: falla una restricción de clave foránea (`tienda`.`productos`, RESTRICCION `productos_ibfk_1` CLAVE FORANEA (`categoria_id`) REFERENCIA `categorias` (`id`))
```

- **1452**: insertas un hijo cuyo padre no existe (no hay cliente 99).
- **1451**: borras un padre que todavía tiene hijos (hay productos de la categoría 4).

Si no le das nombre, AstroDB lo genera igual que MariaDB: `tabla_ibfk_1`, `tabla_ibfk_2`...

También se puede escribir la referencia **en la misma columna** (forma corta):

```sql
CREAR TABLA productos (
  id           ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  categoria_id ENTERO REFERENCIA categorias (id)
);
```

Reglas: la columna referenciada debe ser clave primaria o `UNICO`, y los tipos deben ser
compatibles. Si no, se obtiene el error 1005 (clave foránea mal formada).

### Acciones al eliminar y al actualizar

¿Qué hacer con los hijos cuando se borra o cambia el padre?

| AstroDB                         | MariaDB                 | Efecto en las filas hijas                       |
|---------------------------------|-------------------------|-------------------------------------------------|
| `AL ELIMINAR RESTRINGIR` (por defecto) | `ON DELETE RESTRICT` | Prohíbe borrar el padre (error 1451)       |
| `AL ELIMINAR CASCADA`           | `ON DELETE CASCADE`     | Borra también los hijos                         |
| `AL ELIMINAR ESTABLECER NULO`   | `ON DELETE SET NULL`    | Pone la clave foránea de los hijos a `NULO`     |
| `AL ELIMINAR NO ACCION`         | `ON DELETE NO ACTION`   | Igual que `RESTRINGIR`                          |
| `AL ACTUALIZAR ...`             | `ON UPDATE ...`         | Lo mismo, cuando cambia la clave del padre      |

En la tienda, pedidos y líneas tienen `AL ELIMINAR CASCADA`: si borras un cliente, desaparecen
sus pedidos y las líneas de esos pedidos. Un ejemplo con las dos acciones:

```sql
CREAR TABLA autores (id ENTERO CLAVE PRIMARIA, nombre TEXTO);
CREAR TABLA libros (
  id       ENTERO CLAVE PRIMARIA,
  titulo   TEXTO,
  autor_id ENTERO,
  CLAVE FORANEA (autor_id) REFERENCIA autores (id)
    AL ELIMINAR ESTABLECER NULO
    AL ACTUALIZAR CASCADA
);
INSERTAR EN autores VALORES (1, 'Cervantes'), (2, 'Lorca');
INSERTAR EN libros VALORES (10, 'El Quijote', 1), (11, 'Bodas de sangre', 2), (12, 'Yerma', 2);

ACTUALIZAR autores ESTABLECER id = 20 DONDE id = 2;   -- los libros de Lorca pasan a 20
ELIMINAR DE autores DONDE id = 1;                     -- El Quijote se queda sin autor
SELECCIONAR * DE libros;
```

```text
+----+-----------------+----------+
| id | titulo          | autor_id |
+----+-----------------+----------+
| 10 | El Quijote      | NULL     |
| 11 | Bodas de sangre |       20 |
| 12 | Yerma           |       20 |
+----+-----------------+----------+
```

> `ESTABLECER NULO` exige que la columna hija admita `NULO` (sin `NO NULO`).

Una tabla padre referenciada no se puede `VACIAR` (error 1701); usa `ELIMINAR DE`.

## VERIFICAR (CHECK)

Una condición que toda fila debe cumplir. Puede ir en la columna o aparte con nombre:

```sql
CREAR TABLA cuentas (
  id     ENTERO CLAVE PRIMARIA,
  saldo  DECIMAL(10,2) VERIFICAR (saldo >= 0),
  minimo DECIMAL(10,2),
  maximo DECIMAL(10,2),
  RESTRICCION rango_valido VERIFICAR (minimo <= maximo)
);
```

Como en `DONDE`, una condición que da `NULO` **no** cuenta como fallo: `VERIFICAR (edad >= 18)`
deja pasar una edad `NULO`. Si quieres prohibirla, añade `NO NULO`.

## Añadir y quitar restricciones a una tabla existente

| AstroDB                                                   | MariaDB                                          |
|-----------------------------------------------------------|--------------------------------------------------|
| `ALTERAR TABLA t AGREGAR CLAVE PRIMARIA (id)`             | `ALTER TABLE t ADD PRIMARY KEY (id)`             |
| `ALTERAR TABLA t BORRAR CLAVE PRIMARIA`                   | `ALTER TABLE t DROP PRIMARY KEY`                 |
| `ALTERAR TABLA t AGREGAR UNICO (email)`                   | `ALTER TABLE t ADD UNIQUE (email)`               |
| `ALTERAR TABLA t AGREGAR RESTRICCION fk CLAVE FORANEA (x) REFERENCIA p (id)` | `ALTER TABLE t ADD CONSTRAINT fk FOREIGN KEY (x) REFERENCES p (id)` |
| `ALTERAR TABLA t BORRAR CLAVE FORANEA fk`                 | `ALTER TABLE t DROP FOREIGN KEY fk`              |
| `ALTERAR TABLA t AGREGAR RESTRICCION c VERIFICAR (x > 0)` | `ALTER TABLE t ADD CONSTRAINT c CHECK (x > 0)`   |
| `ALTERAR TABLA t BORRAR RESTRICCION c`                    | `ALTER TABLE t DROP CONSTRAINT c`                |

Al añadir una restricción, AstroDB comprueba **las filas que ya existen**; si alguna no la
cumple, la sentencia falla y la tabla queda como estaba.

```sql
ALTERAR TABLA clientes AGREGAR RESTRICCION email_valido VERIFICAR (email PARECE '%@%');
ACTUALIZAR clientes ESTABLECER email = 'sin-arroba' DONDE id = 2;
```

```text
ERROR 4025 (23000): Restricción VERIFICAR `email_valido` fallida para `tienda`.`clientes`
```

Para ver todas las restricciones de una tabla: `MOSTRAR CREAR TABLA pedidos\G`.

← [Subconsultas y UNION](11-Subconsultas-y-UNION.md) · Siguiente: [Índices y vistas →](13-Indices-y-vistas.md)
