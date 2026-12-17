<div align="center">

<img src="docs/img/banner.png" alt="AstroDB: la base de datos que habla español" width="100%">

<br>

[![Pruebas](https://github.com/AstroSoftwareMoon/AstroDB/actions/workflows/pruebas.yml/badge.svg)](https://github.com/AstroSoftwareMoon/AstroDB/actions/workflows/pruebas.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Sin dependencias](https://img.shields.io/badge/dependencias-0-2ea44f)](pyproject.toml)
[![SQL en español](https://img.shields.io/badge/SQL-en%20espa%C3%B1ol-8b5cf6)](wiki/18-Diccionario-espanol-ingles.md)
[![Wiki: 20 lecciones](https://img.shields.io/badge/wiki-20%20lecciones-06b6d4)](wiki/Inicio.md)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)
[![Estrellas](https://img.shields.io/github/stars/AstroSoftwareMoon/AstroDB?style=social)](https://github.com/AstroSoftwareMoon/AstroDB/stargazers)

**Una base de datos relacional como MariaDB, pero con todo el SQL en español.**<br>
Aprende bases de datos en tu idioma y, cuando quieras, pasa a MariaDB o MySQL cambiando solo las palabras.

[**📚 Wiki**](wiki/Inicio.md) ·
[**🚀 Empezar**](#-empezar-en-1-minuto) ·
[**🧩 Ejercicios**](wiki/19-Ejercicios.md) ·
[**📖 Diccionario ES ↔ EN**](wiki/18-Diccionario-espanol-ingles.md) ·
[**🇬🇧 English**](#-in-english)

<br>

<img src="docs/img/demo.gif" alt="Demostración de la consola de AstroDB: consultas en español, traducción a MariaDB y pistas de error" width="880">

</div>

---

## ✨ ¿Por qué AstroDB?

Aprender SQL ya es bastante difícil. Si además tienes que aprenderlo **en inglés**, tienes dos
problemas a la vez. AstroDB te deja aprender **los conceptos** en español y te muestra en todo
momento **cómo se dice en MariaDB**. Así, el día que uses una base de datos "de verdad", ya lo
sabrás todo.

<table>
<tr>
<th width="50%">🇪🇸 AstroSQL (AstroDB)</th>
<th width="50%">🌍 SQL de MariaDB / MySQL</th>
</tr>
<tr>
<td>

```sql
CREAR TABLA clientes (
  id     ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  nombre CADENA(100) NO NULO,
  ciudad CADENA(50)
);

INSERTAR EN clientes (nombre, ciudad)
VALORES ('Ana', 'Madrid'), ('Luis', 'Sevilla');

SELECCIONAR ciudad, CONTAR(*) COMO total
DE clientes
DONDE nombre PARECE 'A%'
AGRUPAR POR ciudad
ORDENAR POR total DESC;
```

</td>
<td>

```sql
CREATE TABLE clientes (
  id     INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  ciudad VARCHAR(50)
);

INSERT INTO clientes (nombre, ciudad)
VALUES ('Ana', 'Madrid'), ('Luis', 'Sevilla');

SELECT ciudad, COUNT(*) AS total
FROM clientes
WHERE nombre LIKE 'A%'
GROUP BY ciudad
ORDER BY total DESC;
```

</td>
</tr>
</table>

## 🚀 Empezar en 1 minuto

Solo necesitas **Python 3.8 o superior**. No hay nada más que instalar.

```bash
git clone https://github.com/AstroSoftwareMoon/AstroDB.git
cd AstroDB
pip install .

astrodb < ejemplos/tienda.sql     # carga la tienda de ejemplo
astrodb tienda                    # ¡y a jugar!
```

¿No quieres instalar nada? Ejecuta `python -m astrodb` desde la carpeta del proyecto.

<div align="center">
<img src="docs/img/consola.png" alt="La consola de AstroDB con una consulta agrupada y el modo \ingles que muestra el equivalente en MariaDB" width="760">
</div>

## 🎁 Qué incluye

<table>
<tr>
<td width="50%" valign="top">

### 🗣️ Todo el SQL en español
`SELECCIONAR`, `INSERTAR`, `ACTUALIZAR`, `ELIMINAR`, `CREAR TABLA`, `ALTERAR`, `UNIR`,
`AGRUPAR POR`, `TENIENDO`, `UNION`, subconsultas, `CASO`, `EXISTE`... Las palabras clave no
distinguen mayúsculas ni tildes: `DÓNDE` = `donde`.

</td>
<td width="50%" valign="top">

### 🔁 Traductor a MariaDB incorporado
Escribe `\ingles` en la consola y cada sentencia aparecerá también en inglés. Con
`traducir <sentencia>` traduces sin ejecutar, y con `astrodb-volcado --ingles` exportas toda tu
base de datos a SQL de MariaDB.

</td>
</tr>
<tr>
<td valign="top">

### 🧠 Se comporta como MariaDB
Usa los mismos códigos de error (1062, 1452, 1064...), el modo estricto, la lógica de tres
valores con `NULO`, `AUTO_INCREMENTO` y `ULTIMO_ID_INSERTADO()`, y la comparación de textos
sin distinguir mayúsculas ni tildes (la `ñ` sigue siendo distinta de la `n`).

</td>
<td valign="top">

### 🔐 Integridad de verdad
`CLAVE PRIMARIA`, `UNICO`, `NO NULO`, `VERIFICAR`, y `CLAVE FORANEA` con `CASCADA`,
`RESTRINGIR` y `ESTABLECER NULO`. Además: transacciones (`INICIAR TRANSACCION`, `CONFIRMAR`,
`REVERTIR`), vistas e índices.

</td>
</tr>
<tr>
<td valign="top">

### 🧰 Las herramientas de MariaDB
| AstroDB | MariaDB |
|---|---|
| `astrodb` | `mariadb` |
| `astrodb-servidor` | `mariadbd` |
| `astrodb-volcado` | `mariadb-dump` |

</td>
<td valign="top">

### 🐍 Se usa desde Python
```python
import astrodb

con = astrodb.conectar(base_datos="tienda")
con.consultar(
    "SELECCIONAR * DE clientes DONDE ciudad = ?",
    ["Madrid"])
```

</td>
</tr>
</table>

### 💡 Errores que te enseñan

¿Se te escapa el inglés? AstroDB te dice cómo se escribe en español. Y todos los errores llevan
el mismo código que en MariaDB, así que puedes buscarlos en internet.

<div align="center">
<img src="docs/img/pista.png" alt="Errores de AstroDB: pista cuando se escribe SELECT, tabla inexistente y entrada duplicada" width="760">
</div>

## 📚 La wiki: un curso completo

La [**wiki**](wiki/Inicio.md) enseña bases de datos desde cero. **Cada ejemplo aparece en
AstroSQL, en MariaDB y con el resultado real**, y todos se comprueban automáticamente en las
pruebas.

| 🌱 Primeros pasos | 🏗️ Definir datos | 🔎 Consultar | 🛠️ Herramientas |
|---|---|---|---|
| [¿Qué es una base de datos?](wiki/01-Que-es-una-base-de-datos.md) | [Bases de datos y tablas](wiki/04-Bases-de-datos-y-tablas.md) | [SELECCIONAR](wiki/06-Consultas-SELECCIONAR.md) | [Cliente, servidor y Python](wiki/15-Cliente-servidor-y-Python.md) |
| [Instalación](wiki/02-Instalacion-y-primeros-pasos.md) | [Restricciones y claves](wiki/12-Restricciones-y-claves.md) | [Funciones](wiki/08-Funciones.md) | [Copias de seguridad](wiki/16-Copias-de-seguridad.md) |
| [Tipos de datos](wiki/03-Tipos-de-datos.md) | [Índices y vistas](wiki/13-Indices-y-vistas.md) | [Agrupar](wiki/09-Agrupar-y-agregar.md) · [JOIN](wiki/10-Uniones-JOIN.md) | [Errores frecuentes](wiki/17-Errores-frecuentes.md) |
| [Insertar y modificar](wiki/05-Insertar-actualizar-eliminar.md) | [Transacciones](wiki/14-Transacciones.md) | [Subconsultas y UNION](wiki/11-Subconsultas-y-UNION.md) | [Cómo funciona por dentro](wiki/20-Como-funciona-por-dentro.md) |

📖 [Diccionario español ↔ inglés](wiki/18-Diccionario-espanol-ingles.md) · 🧩 [Ejercicios con soluciones](wiki/19-Ejercicios.md)

<div align="center">
<img src="docs/img/uniones.svg" alt="Diagramas de UNIR INTERNA, UNIR IZQUIERDA, UNIR DERECHA y anti-unión" width="760">
</div>

### 🛒 La base de datos de ejemplo

Todos los ejemplos usan una pequeña tienda ([`ejemplos/tienda.sql`](ejemplos/tienda.sql)):

```mermaid
erDiagram
    clientes ||--o{ pedidos : "hace"
    pedidos ||--|{ lineas_pedido : "contiene"
    productos ||--o{ lineas_pedido : "aparece en"
    categorias |o--o{ productos : "agrupa"

    clientes {
        ENTERO id PK
        CADENA nombre
        CADENA email "UNICO"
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
        CADENA nombre "UNICO"
    }
```

## ⚖️ AstroDB y MariaDB

AstroDB es una herramienta **para aprender**, no para producción:

| | AstroDB | MariaDB |
|---|:---:|:---:|
| SQL en español | ✅ | ❌ |
| Te enseña el equivalente en inglés | ✅ | — |
| Tablas, claves, JOIN, subconsultas, vistas, transacciones | ✅ | ✅ |
| Mismos códigos de error | ✅ | ✅ |
| Instalación | `pip install .` (Python puro) | servidor completo |
| Millones de filas, índices B+, concurrencia real | ❌ | ✅ |
| Usuarios y permisos, procedimientos, disparadores | ❌ | ✅ |

Cuando domines AstroDB, exporta tu base de datos con `astrodb-volcado --ingles` y cárgala en
MariaDB. Funcionará tal cual.

## 🤝 Contribuir

¡Toda ayuda es bienvenida! Puedes corregir una errata en la wiki, añadir un ejercicio,
implementar una función nueva o mejorar el motor. Lee la [guía para contribuir](CONTRIBUTING.md).

```bash
python -m pytest        # más de 300 pruebas, incluidos todos los ejemplos de la wiki
```

<div align="center">

### ⭐ Si AstroDB te ayuda a aprender, dale una estrella

Así llega a más gente que quiere aprender bases de datos en español.

</div>

---

## 🇬🇧 In English

**AstroDB** is an educational relational database that behaves like **MariaDB/MySQL**, but its
whole SQL dialect (*AstroSQL*) is in **Spanish**: `SELECCIONAR … DE … DONDE` instead of
`SELECT … FROM … WHERE`. It is written in pure Python with no dependencies. It has a
MariaDB-style CLI, a network server, a dump tool and a Python API. It also has a built-in
translator that shows the MariaDB equivalent of every statement. The repository includes a
20-lesson Spanish course in the [wiki](wiki/Inicio.md), with every example shown in both
AstroSQL and MariaDB.

It is meant for Spanish speakers learning databases, and for teachers who want to explain SQL
concepts without the language barrier.

## 📄 Licencia

[MIT](LICENSE). Úsalo, modifícalo y compártelo libremente, también en clase.
