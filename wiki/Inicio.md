# Wiki de AstroDB

**AstroDB** es una base de datos relacional que funciona como **MariaDB** (y MySQL),
pero con **todo el lenguaje SQL en español**. Se llama *AstroSQL* a este SQL en español.

```sql
SELECCIONAR nombre, precio DE productos DONDE precio > 50 ORDENAR POR precio DESC;
```

Esto en MariaDB, que usa palabras en inglés, se escribe así:

```mariadb
SELECT nombre, precio FROM productos WHERE precio > 50 ORDER BY precio DESC;
```

AstroDB sirve para aprender bases de datos en tu idioma. Cuando ya entiendas los conceptos,
pasar a MariaDB es cuestión de cambiar palabras, y esta wiki te enseña siempre las dos versiones.

> 💡 **Truco**: en el cliente de AstroDB escribe `\ingles` y verás, antes de cada resultado,
> cómo se escribiría tu sentencia en MariaDB. También puedes escribir
> `traducir SELECCIONAR * DE clientes;` para traducir sin ejecutar nada.

---

## Índice

### Primeros pasos
1. [¿Qué es una base de datos?](01-Que-es-una-base-de-datos.md): tablas, filas, columnas, claves y SQL.
2. [Instalación y primeros pasos](02-Instalacion-y-primeros-pasos.md): instalar, abrir el cliente y tu primera tabla.
3. [Tipos de datos](03-Tipos-de-datos.md): `ENTERO`, `CADENA`, `FECHA`... y sus equivalentes en MariaDB.

### Definir los datos (DDL)
4. [Bases de datos y tablas](04-Bases-de-datos-y-tablas.md): `CREAR`, `BORRAR`, `ALTERAR`, `DESCRIBIR`...
5. [Restricciones y claves](12-Restricciones-y-claves.md): claves primarias, únicas, foráneas y `VERIFICAR`.
6. [Índices y vistas](13-Indices-y-vistas.md)

### Manipular los datos (DML)
7. [Insertar, actualizar y eliminar](05-Insertar-actualizar-eliminar.md)
8. [Consultas con SELECCIONAR](06-Consultas-SELECCIONAR.md): filtrar, ordenar y limitar.
9. [Operadores y expresiones](07-Operadores-y-expresiones.md): `Y`, `O`, `NO`, `ENTRE`, `EN`, `PARECE`, `CASO` y el valor `NULO`.
10. [Funciones](08-Funciones.md): de texto, números, fechas y control.
11. [Agrupar y agregar](09-Agrupar-y-agregar.md): `CONTAR`, `SUMAR`, `AGRUPAR POR`, `TENIENDO`.
12. [Uniones (JOIN)](10-Uniones-JOIN.md): combinar varias tablas.
13. [Subconsultas y UNION](11-Subconsultas-y-UNION.md)
14. [Transacciones](14-Transacciones.md): `INICIAR TRANSACCION`, `CONFIRMAR`, `REVERTIR`.

### Herramientas
15. [Cliente, servidor y uso desde Python](15-Cliente-servidor-y-Python.md)
16. [Copias de seguridad y paso a MariaDB](16-Copias-de-seguridad.md)
17. [Errores frecuentes](17-Errores-frecuentes.md): qué significa cada código de error.

### Referencia y práctica
18. [Diccionario español ↔ inglés](18-Diccionario-espanol-ingles.md): todas las palabras de AstroSQL con su equivalente en MariaDB.
19. [Ejercicios con soluciones](19-Ejercicios.md)
20. [Cómo funciona AstroDB por dentro](20-Como-funciona-por-dentro.md): léxico, parser y motor.

---

## Chuleta rápida

| Quiero...                         | AstroDB (español)                                  | MariaDB (inglés)                              |
|-----------------------------------|----------------------------------------------------|-----------------------------------------------|
| Crear una base de datos           | `CREAR BASE DE DATOS tienda;`                      | `CREATE DATABASE tienda;`                     |
| Empezar a usarla                  | `USAR tienda;`                                     | `USE tienda;`                                 |
| Ver las tablas                    | `MOSTRAR TABLAS;`                                  | `SHOW TABLES;`                                |
| Ver las columnas de una tabla     | `DESCRIBIR clientes;`                              | `DESCRIBE clientes;`                          |
| Crear una tabla                   | `CREAR TABLA t (id ENTERO CLAVE PRIMARIA);`        | `CREATE TABLE t (id INT PRIMARY KEY);`        |
| Añadir filas                      | `INSERTAR EN t VALORES (1);`                       | `INSERT INTO t VALUES (1);`                   |
| Consultar                         | `SELECCIONAR * DE t DONDE id = 1;`                 | `SELECT * FROM t WHERE id = 1;`               |
| Modificar filas                   | `ACTUALIZAR t ESTABLECER id = 2 DONDE id = 1;`     | `UPDATE t SET id = 2 WHERE id = 1;`           |
| Eliminar filas                    | `ELIMINAR DE t DONDE id = 2;`                      | `DELETE FROM t WHERE id = 2;`                 |
| Borrar la tabla entera            | `BORRAR TABLA t;`                                  | `DROP TABLE t;`                               |

> ⚠️ Fíjate en la diferencia entre **ELIMINAR** (quita *filas*, es `DELETE`) y **BORRAR**
> (destruye una *tabla* o *base de datos* completa, es `DROP`). En AstroDB, igual que en
> MariaDB, son cosas muy distintas.

## La base de datos de ejemplo

Casi todos los ejemplos de la wiki usan la base de datos `tienda`, que está en
[`ejemplos/tienda.sql`](../ejemplos/tienda.sql). Cárgala así y podrás probar cada ejemplo:

```text
$ astrodb < ejemplos/tienda.sql
$ astrodb tienda
AstroDB [tienda]>
```

Tiene estas tablas:

```text
clientes (id, nombre, email, ciudad, fecha_alta)
categorias (id, nombre)
productos (id, nombre, categoria_id → categorias, precio, stock)
pedidos (id, cliente_id → clientes, fecha, estado)
lineas_pedido (pedido_id → pedidos, producto_id → productos, cantidad, precio_unidad)
resumen_clientes  ← es una VISTA
```

## Cómo leer esta wiki

* Los bloques de código marcados como `sql` están escritos en **AstroSQL** (español) y puedes
  pegarlos en AstroDB.
* Los bloques marcados como `mariadb` muestran **lo mismo en MariaDB** (inglés).
* Los bloques `text` muestran lo que aparece en pantalla.
