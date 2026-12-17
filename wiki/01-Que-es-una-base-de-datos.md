# 1. ¿Qué es una base de datos?

Una **base de datos** es un lugar donde se guarda información de forma ordenada para poder
consultarla y modificarla fácilmente. El programa que la gestiona se llama
**sistema gestor de bases de datos** (SGBD; en inglés *DBMS*). MariaDB, MySQL, PostgreSQL
y AstroDB son SGBD.

## Bases de datos relacionales

MariaDB y AstroDB son **relacionales**: guardan la información en **tablas**, parecidas a una
hoja de cálculo.

![Partes de una tabla: nombre de la tabla, columnas, filas, clave primaria y valor NULO](../docs/img/tabla.svg)

| Concepto            | Qué es                                                        | En inglés            |
|---------------------|---------------------------------------------------------------|----------------------|
| **Base de datos**   | Un conjunto de tablas relacionadas (por ejemplo, `tienda`).   | *database*, *schema* |
| **Tabla**           | Una colección de datos del mismo tipo (clientes, productos).  | *table*              |
| **Columna (campo)** | Un dato concreto de cada fila (nombre, precio...). Tiene un **tipo**. | *column*, *field* |
| **Fila (registro)** | Un elemento de la tabla (un cliente concreto).                | *row*, *record*      |
| **Clave primaria**  | La columna que identifica cada fila sin repetirse (`id`).     | *primary key*        |
| **Clave foránea**   | Una columna que apunta a la clave primaria de otra tabla.     | *foreign key*        |
| **Consulta**        | Una pregunta a la base de datos.                              | *query*              |
| **NULO**            | "Sin valor" o "desconocido". No es 0 ni texto vacío.          | *NULL*               |

## Relaciones entre tablas

Lo potente de una base de datos relacional es que las tablas se **relacionan** entre sí.
En la tienda de ejemplo, cada pedido pertenece a un cliente:

```text
clientes                    pedidos
+----+------------+         +----+------------+------------+
| id | nombre     |         | id | cliente_id | fecha      |
+----+------------+         +----+------------+------------+
|  1 | Ana García | ◄────── |  1 |          1 | 2024-06-01 |
|  2 | Luis Pérez | ◄──┐    |  2 |          1 | 2024-06-15 |
+----+------------+    └─── |  3 |          2 | 2024-06-03 |
                            +----+------------+------------+
```

`pedidos.cliente_id` es una **clave foránea**: guarda el `id` del cliente. Así no hace falta
copiar el nombre del cliente en cada pedido, y si el cliente cambia de nombre se cambia en un
solo sitio. Esto se llama **normalizar** los datos.

Las relaciones pueden ser:

* **Uno a muchos (1:N)**: un cliente tiene muchos pedidos. Es la más común.
* **Muchos a muchos (N:M)**: un pedido tiene muchos productos y un producto está en muchos
  pedidos. Se resuelve con una tabla intermedia (`lineas_pedido`).
* **Uno a uno (1:1)**: poco frecuente, por ejemplo, un usuario y su perfil.

Así se relacionan las tablas de la tienda de ejemplo. Este dibujo se llama **diagrama
entidad-relación** (*ER*). Las patas de gallo `}o` indican el lado "muchos":

```mermaid
erDiagram
    clientes ||--o{ pedidos : "hace"
    pedidos ||--|{ lineas_pedido : "contiene"
    productos ||--o{ lineas_pedido : "aparece en"
    categorias |o--o{ productos : "agrupa"
    clientes {
        ENTERO id PK
        CADENA nombre
        CADENA email
        CADENA ciudad
        FECHA fecha_alta
    }
    pedidos {
        ENTERO id PK
        ENTERO cliente_id FK
        FECHA fecha
        ENUMERADO estado
    }
    lineas_pedido {
        ENTERO pedido_id PK, FK
        ENTERO producto_id PK, FK
        ENTERO cantidad
        DECIMAL precio_unidad
    }
    productos {
        ENTERO id PK
        CADENA nombre
        ENTERO categoria_id FK
        DECIMAL precio
        ENTERO stock
    }
    categorias {
        ENTERO id PK
        CADENA nombre
    }
```

## SQL: el lenguaje de las bases de datos

Para hablar con una base de datos relacional se usa el lenguaje **SQL** (*Structured Query
Language*). Sus sentencias se agrupan en familias:

| Familia | Para qué sirve                  | AstroDB                                        | MariaDB                               |
|---------|---------------------------------|------------------------------------------------|---------------------------------------|
| **DDL** (definición)   | Crear y cambiar la estructura | `CREAR`, `ALTERAR`, `BORRAR`, `VACIAR`, `RENOMBRAR` | `CREATE`, `ALTER`, `DROP`, `TRUNCATE`, `RENAME` |
| **DML** (manipulación) | Trabajar con las filas       | `INSERTAR`, `ACTUALIZAR`, `ELIMINAR`            | `INSERT`, `UPDATE`, `DELETE`           |
| **DQL** (consulta)     | Preguntar                    | `SELECCIONAR`                                   | `SELECT`                               |
| **TCL** (transacciones)| Agrupar cambios              | `INICIAR TRANSACCION`, `CONFIRMAR`, `REVERTIR`  | `START TRANSACTION`, `COMMIT`, `ROLLBACK` |
| **DCL** (permisos)     | Usuarios y permisos          | *(no disponible en AstroDB)*                    | `GRANT`, `REVOKE`                      |

SQL es **declarativo**: dices *qué* quieres, no *cómo* conseguirlo. El motor decide cómo
buscar los datos.

```sql
-- "Dame el nombre de los clientes de Madrid"
SELECCIONAR nombre DE clientes DONDE ciudad = 'Madrid';
```

```mariadb
SELECT nombre FROM clientes WHERE ciudad = 'Madrid';
```

## Cliente y servidor

MariaDB funciona con dos programas:

* El **servidor** (`mariadbd`) guarda los datos y ejecuta las sentencias. Escucha en el
  puerto 3306.
* El **cliente** (`mariadb`) es donde tú escribes. Envía las sentencias al servidor y muestra
  los resultados.

AstroDB funciona igual (`astrodb-servidor` y `astrodb`), pero además puede trabajar
**sin servidor**: el cliente abre directamente la carpeta de datos. Es lo más cómodo para
aprender. Lo verás en [Cliente, servidor y Python](15-Cliente-servidor-y-Python.md).

## AstroDB y MariaDB: ¿qué es igual y qué cambia?

**Igual**:

* El modelo relacional, los tipos de datos, las restricciones y las transacciones.
* El formato de las tablas de resultados del cliente y los mensajes (`Consulta OK, 1 fila afectada`).
* Los **códigos de error** (por ejemplo, `ERROR 1146 (42S02)` cuando una tabla no existe).
* Comportamientos como que `'Ana' = 'ANA'` sea verdadero o que dividir por cero dé `NULO`.

**Cambia**:

* Las palabras clave, los tipos y las funciones están en español.
* AstroDB es mucho más sencillo: guarda todo en memoria y en archivos JSON, no tiene usuarios
  ni permisos, y está pensado para aprender, no para millones de filas.

Siguiente: [Instalación y primeros pasos →](02-Instalacion-y-primeros-pasos.md)
