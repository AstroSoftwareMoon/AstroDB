# AstroDB

**AstroDB** es una base de datos relacional que funciona como **MariaDB**, pero con **todo el
lenguaje SQL en español**: el *AstroSQL*.

```sql
CREAR TABLA clientes (
  id     ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  nombre CADENA(100) NO NULO,
  ciudad CADENA(50)
);

INSERTAR EN clientes (nombre, ciudad) VALORES ('Ana', 'Madrid'), ('Luis', 'Sevilla');

SELECCIONAR ciudad, CONTAR(*) COMO total
DE clientes
DONDE nombre PARECE 'A%'
AGRUPAR POR ciudad
ORDENAR POR total DESC;
```

Lo mismo en MariaDB:

```sql
CREATE TABLE clientes (
  id     INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  ciudad VARCHAR(50)
);

INSERT INTO clientes (nombre, ciudad) VALUES ('Ana', 'Madrid'), ('Luis', 'Sevilla');

SELECT ciudad, COUNT(*) AS total
FROM clientes
WHERE nombre LIKE 'A%'
GROUP BY ciudad
ORDER BY total DESC;
```

Su objetivo es **enseñar bases de datos en español**. Cuando entiendas los conceptos, pasar a
MariaDB o MySQL es solo cambiar las palabras, y AstroDB te enseña en todo momento cómo se
escribiría cada sentencia en inglés.

## 📚 Wiki

La [**wiki**](wiki/Inicio.md) es un curso completo, desde "¿qué es una base de datos?" hasta
transacciones y cómo funciona el motor por dentro. Cada ejemplo aparece en AstroSQL, con su
equivalente en MariaDB y con el resultado real.

| | |
|---|---|
| [Primeros pasos](wiki/02-Instalacion-y-primeros-pasos.md) | [Consultas](wiki/06-Consultas-SELECCIONAR.md) |
| [Tipos de datos](wiki/03-Tipos-de-datos.md) | [Uniones (JOIN)](wiki/10-Uniones-JOIN.md) |
| [Restricciones y claves](wiki/12-Restricciones-y-claves.md) | [Transacciones](wiki/14-Transacciones.md) |
| [Diccionario español ↔ inglés](wiki/18-Diccionario-espanol-ingles.md) | [Ejercicios](wiki/19-Ejercicios.md) |

## Instalación

Solo necesitas **Python 3.8+**. No tiene dependencias.

```text
git clone https://github.com/AstroSoftwareMoon/AstroDB.git
cd AstroDB
pip install .
```

O sin instalar nada: `python -m astrodb`.

## Uso rápido

```text
$ astrodb < ejemplos/tienda.sql        # carga la base de datos de ejemplo
$ astrodb tienda                       # abre la consola
AstroDB [tienda]> SELECCIONAR nombre, precio DE productos DONDE precio > 50;
+------------------+--------+
| nombre           | precio |
+------------------+--------+
| Portátil 14"     | 799.00 |
| Teclado mecánico |  89.50 |
| Cafetera         |  59.00 |
+------------------+--------+
3 filas en el conjunto (0,001 seg)

AstroDB [tienda]> traducir SELECCIONAR nombre DE clientes DONDE ciudad ES NULO;
SELECT nombre FROM clientes WHERE ciudad IS NULL;
```

| Programa           | Equivale a      | Para qué                                          |
|--------------------|-----------------|---------------------------------------------------|
| `astrodb`          | `mariadb`       | Consola interactiva y ejecución de guiones `.sql` |
| `astrodb-servidor` | `mariadbd`      | Servidor de red (puerto 3307)                     |
| `astrodb-volcado`  | `mariadb-dump`  | Copias de seguridad, en AstroSQL o en SQL de MariaDB (`--ingles`) |

Desde Python:

```python
import astrodb

con = astrodb.conectar(datos="./misdatos", base_datos="tienda")
for fila in con.consultar("SELECCIONAR * DE clientes DONDE ciudad = ?", ["Madrid"]):
    print(fila)
```

## Qué incluye

- **SQL en español**: `SELECCIONAR`, `INSERTAR`, `ACTUALIZAR`, `ELIMINAR`, `CREAR`, `ALTERAR`,
  `BORRAR`, `UNIR`, `AGRUPAR POR`, `TENIENDO`, `UNION`, subconsultas, `CASO`, `EXISTE`...
  Las palabras clave ignoran mayúsculas y tildes (`DÓNDE` = `donde`).
- **Tipos**: `ENTERO`, `ENTERO_GRANDE`, `DECIMAL`, `FLOTANTE`, `DOBLE`, `CADENA`, `TEXTO`,
  `BOOLEANO`, `FECHA`, `FECHA_HORA`, `HORA`, `ENUMERADO`.
- **Restricciones**: `CLAVE PRIMARIA`, `UNICO`, `NO NULO`, `POR DEFECTO`, `AUTO_INCREMENTO`,
  `VERIFICAR`, y `CLAVE FORANEA` con `CASCADA`, `RESTRINGIR` y `ESTABLECER NULO`.
- **Vistas, índices y transacciones** (`INICIAR TRANSACCION`, `CONFIRMAR`, `REVERTIR`).
- **Más de 50 funciones**: `CONTAR`, `SUMAR`, `MAYUSCULAS`, `CONCATENAR`, `REDONDEAR`,
  `DIFERENCIA_DIAS`, `SI_NULO`...
- **Comportamiento de MariaDB**: los mismos códigos de error (1062, 1452, 1064...), modo
  estricto, lógica de tres valores con `NULO`, comparación de textos sin distinguir mayúsculas
  ni tildes (la `ñ` sigue siendo distinta de la `n`), división entera que devuelve decimal...
- **Traductor a MariaDB**: `traducir`, `\ingles`, `astrodb.a_mariadb()` y
  `astrodb-volcado --ingles`.
- **Pistas al escribir en inglés**: si escribes `SELECT`, AstroDB te dice que en AstroDB se
  escribe `SELECCIONAR`.

## Diferencias con MariaDB

AstroDB es una herramienta **educativa**, no un sustituto de MariaDB en producción:

- Guarda cada tabla en un archivo JSON y recorre las tablas fila a fila. Va bien con miles de
  filas, no con millones.
- No tiene usuarios ni permisos (`GRANT`), procedimientos almacenados, disparadores
  (*triggers*) ni funciones de ventana.
- Las transacciones no se aíslan entre conexiones simultáneas.
- Las vistas son de solo lectura.

## Pruebas

```text
python -m pytest
```

Las pruebas incluyen la comprobación de que **todos** los ejemplos AstroSQL de la wiki son
sintácticamente correctos.

## Licencia

MIT
