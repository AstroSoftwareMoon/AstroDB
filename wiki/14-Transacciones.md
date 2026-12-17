# 14. Transacciones

Una **transacción** agrupa varias sentencias para que se apliquen **todas o ninguna**.

El ejemplo clásico es una transferencia bancaria: restar 100 € de una cuenta y sumarlos a otra.
Si el programa falla justo entre las dos operaciones, el dinero desaparecería. Con una
transacción, o se hacen las dos o no se hace ninguna.

| AstroDB                                | MariaDB                                   | Qué hace                           |
|----------------------------------------|-------------------------------------------|------------------------------------|
| `INICIAR TRANSACCION`                  | `START TRANSACTION` / `BEGIN`             | Empieza una transacción            |
| `CONFIRMAR`                            | `COMMIT`                                  | Guarda definitivamente los cambios |
| `REVERTIR` (o `DESHACER`)              | `ROLLBACK`                                | Anula todos los cambios desde el inicio |

## REVERTIR: deshacer los cambios

```sql
SELECCIONAR id, nombre, stock DE productos DONDE id EN (1, 2);

INICIAR TRANSACCION;
ACTUALIZAR productos ESTABLECER stock = stock - 1 DONDE id = 1;
ACTUALIZAR productos ESTABLECER stock = stock - 2 DONDE id = 2;
SELECCIONAR id, nombre, stock DE productos DONDE id EN (1, 2);
REVERTIR;

SELECCIONAR id, nombre, stock DE productos DONDE id EN (1, 2);
```

```mariadb
SELECT id, nombre, stock FROM productos WHERE id IN (1, 2);

START TRANSACTION;
UPDATE productos SET stock = stock - 1 WHERE id = 1;
UPDATE productos SET stock = stock - 2 WHERE id = 2;
SELECT id, nombre, stock FROM productos WHERE id IN (1, 2);
ROLLBACK;

SELECT id, nombre, stock FROM productos WHERE id IN (1, 2);
```

```text
Antes:                                   Dentro de la transacción:
+----+-------------------+-------+       +----+-------------------+-------+
| id | nombre            | stock |       | id | nombre            | stock |
+----+-------------------+-------+       +----+-------------------+-------+
|  1 | Portátil 14"      |    10 |       |  1 | Portátil 14"      |     9 |
|  2 | Ratón inalámbrico |   150 |       |  2 | Ratón inalámbrico |   148 |
+----+-------------------+-------+       +----+-------------------+-------+

Después de REVERTIR:
+----+-------------------+-------+
| id | nombre            | stock |
+----+-------------------+-------+
|  1 | Portátil 14"      |    10 |
|  2 | Ratón inalámbrico |   150 |
+----+-------------------+-------+
```

Dentro de la transacción **tú** ves tus cambios, pero no se guardan en disco. `REVERTIR` vuelve
todo a como estaba al hacer `INICIAR TRANSACCION`.

## CONFIRMAR: guardar los cambios

Crear un pedido supone tres cosas: el pedido, sus líneas y bajar el stock. Lo correcto es
hacerlas en una transacción:

```sql
INICIAR TRANSACCION;
INSERTAR EN pedidos (cliente_id, fecha) VALORES (4, '2024-07-20');
INSERTAR EN lineas_pedido VALORES (ULTIMO_ID_INSERTADO(), 6, 1, 59.00);
ACTUALIZAR productos ESTABLECER stock = stock - 1 DONDE id = 6;
CONFIRMAR;
```

```mariadb
START TRANSACTION;
INSERT INTO pedidos (cliente_id, fecha) VALUES (4, '2024-07-20');
INSERT INTO lineas_pedido VALUES (LAST_INSERT_ID(), 6, 1, 59.00);
UPDATE productos SET stock = stock - 1 WHERE id = 6;
COMMIT;
```

Si a mitad algo sale mal (por ejemplo, el producto no existe), escribes `REVERTIR` en vez de
`CONFIRMAR` y no queda un pedido a medias.

## Sin transacción: modo autoconfirmación (autocommit)

Si no escribes `INICIAR TRANSACCION`, cada sentencia es su propia transacción y se confirma
sola en cuanto termina. Es el modo normal tanto en AstroDB como en MariaDB (`autocommit = 1`).

Aun así, **cada sentencia es atómica**: si una sentencia que afecta a varias filas falla a
mitad, no se aplica ninguna de sus filas.

```sql
INSERTAR EN categorias (nombre) VALORES ('Juguetes'), ('Jardín'), ('Libros');
```

```text
ERROR 1062 (23000): Entrada duplicada 'Libros' para la clave 'nombre'
```

'Libros' ya existía, así que **tampoco** se insertan 'Juguetes' ni 'Jardín'. Así funciona
InnoDB, el motor de tablas por defecto de MariaDB.

## Sentencias que confirman solas (commit implícito)

Igual que en MariaDB, las sentencias que cambian la **estructura** (`CREAR`, `ALTERAR`,
`BORRAR`, `VACIAR`, `RENOMBRAR`...) **confirman la transacción abierta** antes de ejecutarse.
Ya no se puede revertir lo anterior:

```sql
INICIAR TRANSACCION;
ELIMINAR DE lineas_pedido;        -- ¡ups!
CREAR TABLA tmp (a ENTERO);       -- esto confirma el ELIMINAR
REVERTIR;                         -- ya es tarde: no hay nada que revertir
SELECCIONAR CONTAR(*) DE lineas_pedido;
```

```text
+-----------+
| CONTAR(*) |
+-----------+
|         0 |
+-----------+
```

Escribir `INICIAR TRANSACCION` con otra transacción abierta también confirma la primera.

## Las propiedades ACID

Son las cuatro garantías que da una base de datos transaccional:

| Letra | Propiedad        | Significado                                                       |
|-------|------------------|-------------------------------------------------------------------|
| **A** | Atomicidad       | Todo o nada: una transacción no se queda a medias.                |
| **C** | Consistencia     | Las restricciones (claves, `VERIFICAR`...) se cumplen siempre.    |
| **I** | Aislamiento      | Las transacciones simultáneas no se estorban entre sí.            |
| **D** | Durabilidad      | Lo confirmado no se pierde aunque se vaya la luz.                 |

> 🎓 **Diferencia con MariaDB (aislamiento)**: AstroDB es una base de datos para aprender y
> simplifica la **I**. Si dos clientes conectados al mismo servidor usan transacciones a la
> vez, uno puede ver los cambios sin confirmar del otro, y no hay bloqueos de filas. MariaDB
> (InnoDB) usa por defecto el nivel `REPEATABLE READ`: cada transacción ve una "foto" fija de
> los datos y bloquea las filas que modifica hasta el `COMMIT`. Para practicar transacciones
> en AstroDB, usa una sola conexión.

## Consejos

- Haz las transacciones **cortas**: en MariaDB una transacción abierta mantiene filas
  bloqueadas y otros usuarios tienen que esperar.
- No metas `CREAR`/`ALTERAR` dentro de una transacción, porque la confirman.
- En un programa, envuelve la transacción en un `try`: si algo falla, `REVERTIR`. Hay un
  ejemplo en Python en [Cliente, servidor y Python](15-Cliente-servidor-y-Python.md).

← [Índices y vistas](13-Indices-y-vistas.md) · Siguiente: [Cliente, servidor y Python →](15-Cliente-servidor-y-Python.md)
