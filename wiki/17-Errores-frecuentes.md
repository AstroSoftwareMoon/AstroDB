# 17. Errores frecuentes

Todos los errores de AstroDB tienen la forma de MariaDB:

```text
ERROR 1146 (42S02): La tabla 'tienda.cliente' no existe
      ^^^^  ^^^^^   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      código SQLSTATE  mensaje
```

- El **código** (1146) es el mismo que daría MariaDB. Si buscas `mariadb error 1146` en
  internet encontrarás mucha ayuda (en inglés).
- El **SQLSTATE** (42S02) es un código estándar de SQL. Los que empiezan por `42` son errores
  de sintaxis o de nombres. Los que empiezan por `23` son violaciones de restricciones. Los
  que empiezan por `22` son datos no válidos.

Esta tabla resume los errores más comunes con su mensaje en MariaDB, y debajo se explica cada uno.

| Código | AstroDB                                              | MariaDB                                          |
|--------|------------------------------------------------------|--------------------------------------------------|
| 1064   | Tienes un error en tu sintaxis AstroSQL...           | You have an error in your SQL syntax...          |
| 1046   | No se ha seleccionado ninguna base de datos          | No database selected                             |
| 1049   | Base de datos desconocida 'x'                        | Unknown database 'x'                             |
| 1146   | La tabla 'bd.x' no existe                            | Table 'db.x' doesn't exist                       |
| 1050   | La tabla 'x' ya existe                               | Table 'x' already exists                         |
| 1054   | Columna desconocida 'x' en 'lista de campos'         | Unknown column 'x' in 'field list'               |
| 1052   | La columna 'x' en ... es ambigua                     | Column 'x' in ... is ambiguous                   |
| 1062   | Entrada duplicada 'v' para la clave 'k'              | Duplicate entry 'v' for key 'k'                  |
| 1048   | La columna 'x' no puede ser nula                     | Column 'x' cannot be null                        |
| 1364   | El campo 'x' no tiene un valor por defecto           | Field 'x' doesn't have a default value           |
| 1136   | El número de columnas no coincide con el número de valores... | Column count doesn't match value count... |
| 1406   | Datos demasiado largos para la columna 'x'...        | Data too long for column 'x'...                  |
| 1366   | Valor ... incorrecto: 'v' para la columna...         | Incorrect ... value: 'v' for column...           |
| 1292   | Valor de fecha incorrecto: 'v'...                    | Incorrect date value: 'v'...                     |
| 1264   | Valor fuera de rango para la columna 'x'...          | Out of range value for column 'x'...             |
| 1265   | Datos truncados para la columna 'x'...               | Data truncated for column 'x'...                 |
| 1451   | No se puede eliminar o actualizar una fila padre...  | Cannot delete or update a parent row...          |
| 1452   | No se puede agregar o actualizar una fila hija...    | Cannot add or update a child row...              |
| 4025   | Restricción VERIFICAR `x` fallida...                 | CONSTRAINT `x` failed...                         |
| 1111   | Uso no válido de una función de grupo                | Invalid use of group function                    |
| 1242   | La subconsulta devuelve más de 1 fila                | Subquery returns more than 1 row                 |
| 1305   | La FUNCION bd.x no existe                            | FUNCTION db.x does not exist                     |

![Errores en la consola de AstroDB: pista al escribir SELECT, tabla inexistente y entrada duplicada](../docs/img/pista.png)

## 1064: error de sintaxis

Es el más común. AstroDB te dice **dónde** se ha liado: el texto tras `cerca de` es justo donde
dejó de entender la sentencia. Busca el fallo justo **antes** de ese punto.

**Escribir en inglés por costumbre.** AstroDB lo detecta y te da una pista:

```text
AstroDB [tienda]> SELECT * FROM clientes;
ERROR 1064 (42000): Tienes un error en tu sintaxis AstroSQL; consulta la wiki de AstroDB para ver la sintaxis correcta cerca de 'SELECT * FROM clientes' en la línea 1 (Pista: en AstroDB se escribe SELECCIONAR en lugar de SELECT)
```

**Olvidar una palabra.** Es `ORDENAR POR`, `AGRUPAR POR`, `INSERTAR EN`, `ELIMINAR DE`:

```text
AstroDB [tienda]> SELECCIONAR * DE clientes ORDENAR ciudad;
ERROR 1064 (42000): ... cerca de 'ciudad' en la línea 1
```

**Una comilla dentro de un texto.** El apóstrofo de O'Brien cierra el texto antes de tiempo:

```text
AstroDB [tienda]> SELECCIONAR nombre DE clientes DONDE nombre = 'O'Brien';
ERROR 1064 (42000): ... cerca de '';' en la línea 1
```

Solución: duplica la comilla (`'O''Brien'`), escápala (`'O\'Brien'`) o usa comillas dobles
(`"O'Brien"`). Desde Python, usa parámetros `?` y no tendrás este problema.

**Usar una palabra reservada como nombre.** Palabras como `de`, `en`, `como` o `valores`
forman parte del lenguaje y no pueden ser nombres sin más:

```text
AstroDB [tienda]> CREAR TABLA t (id ENTERO, en CADENA(10));
ERROR 1064 (42000): ... cerca de 'en CADENA(10))' en la línea 1 (Pista: 'en' es una palabra reservada; si es un nombre escríbelo entre acentos graves: `en`)
```

Solución: elige otro nombre o escríbelo entre acentos graves: `` `en` ``. Los nombres de
tipos (`fecha`, `hora`, `texto`) sí se pueden usar como columnas sin comillas, igual que en
MariaDB se puede tener una columna `date`.

**Sentencia sin terminar**: si te falta el `;`, la consola espera más texto y muestra `->`.
Escribe `;` y pulsa Enter. Para cancelar lo escrito, usa `\c`.

## 1046 / 1049 / 1146: base de datos o tabla que no existe

```text
ERROR 1046 (3D000): No se ha seleccionado ninguna base de datos
```

Te falta `USAR tienda;` o escribir `tienda.clientes`. Comprueba en qué base estás: lo indica el
indicador `AstroDB [tienda]>` o `SELECCIONAR BASE_DATOS();`.

```text
AstroDB [tienda]> USAR tiend;
ERROR 1049 (42000): Base de datos desconocida 'tiend'
AstroDB [tienda]> SELECCIONAR * DE cliente;
ERROR 1146 (42S02): La tabla 'tienda.cliente' no existe
```

Casi siempre es un error al escribir el nombre (¿`cliente` o `clientes`?). Usa
`MOSTRAR BASES DE DATOS;` y `MOSTRAR TABLAS;`.

## 1054: columna desconocida

```text
AstroDB [tienda]> SELECCIONAR orden DE clientes;
ERROR 1054 (42S22): Columna desconocida 'orden' en 'lista de campos'
```

Revisa con `DESCRIBIR clientes;`. Causas típicas:

- Un error al escribir el nombre de la columna.
- Usar un texto sin comillas: `DONDE ciudad = Madrid` busca una **columna** llamada Madrid.
  Lo correcto es `'Madrid'`.
- Usar en `DONDE` un alias de `SELECCIONAR`. El `DONDE` se evalúa antes y aún no conoce el
  alias. Usa la expresión completa o pon la condición en `TENIENDO`.

## 1052: columna ambigua

Aparece en las uniones cuando dos tablas tienen una columna con el mismo nombre. Escribe
`tabla.columna` o `alias.columna`. Mira [Uniones](10-Uniones-JOIN.md#alias-y-nombres-ambiguos).

## 1062: entrada duplicada

```text
ERROR 1062 (23000): Entrada duplicada '12345678A' para la clave 'dni'
```

Intentas repetir un valor en una columna `CLAVE PRIMARIA` o `UNICO`. Si quieres "insertar o
ignorar si ya existe", usa `INSERTAR IGNORAR`.

## 1048 / 1364 / 1136: valores que faltan

```text
ERROR 1048 (23000): La columna 'nombre' no puede ser nula
ERROR 1364 (HY000): El campo 'nombre' no tiene un valor por defecto
ERROR 1136 (21S01): El número de columnas no coincide con el número de valores en la fila 1
```

- **1048**: has puesto `NULO` en una columna `NO NULO`.
- **1364**: no has dado valor a una columna `NO NULO` que no tiene `POR DEFECTO`.
- **1136**: `INSERTAR EN categorias VALORES ('Juegos')` sin lista de columnas exige un valor
  para **cada** columna, también para `id`. Indica las columnas:
  `INSERTAR EN categorias (nombre) VALORES ('Juegos')`.

## 1406 / 1366 / 1292 / 1264 / 1265: el dato no vale para el tipo

```text
ERROR 1406 (22001): Datos demasiado largos para la columna 'nombre' en la fila 1
ERROR 1366 (22007): Valor decimal incorrecto: 'barata' para la columna `precio` en la fila 1
ERROR 1292 (22007): Valor de fecha incorrecto: '2024-02-30' para la columna `fecha` en la fila 1
ERROR 1264 (22003): Valor fuera de rango para la columna 'stock' en la fila 1
ERROR 1265 (01000): Datos truncados para la columna 'estado' en la fila 1
```

AstroDB funciona como MariaDB en **modo estricto** (lo normal desde MariaDB 10.2.4): en vez de
recortar o inventarse el dato, rechaza la sentencia.

- **1406**: el texto supera la longitud de `CADENA(n)`.
- **1366**: un texto donde va un número.
- **1292**: una fecha imposible (no existe el 30 de febrero) o mal escrita. El formato es
  `'AAAA-MM-DD'`.
- **1264**: el número no cabe en el tipo (un `ENTERO` llega hasta 2 147 483 647).
- **1265**: un valor que no está en la lista de un `ENUMERADO`.

## 1451 / 1452: claves foráneas

```text
ERROR 1452 (23000): No se puede agregar o actualizar una fila hija: ...
ERROR 1451 (23000): No se puede eliminar o actualizar una fila padre: ...
```

- **1452**: el valor que pones en la clave foránea no existe en la tabla padre. Crea antes el
  padre.
- **1451**: el padre que quieres borrar o cambiar tiene hijos. Borra antes los hijos, o define
  la clave con `AL ELIMINAR CASCADA` / `ESTABLECER NULO`. Ocurre también con
  `BORRAR TABLA` de una tabla padre.

Mira [Restricciones y claves](12-Restricciones-y-claves.md#acciones-al-eliminar-y-al-actualizar).

## 1111: función de grupo mal usada

```text
AstroDB [tienda]> SELECCIONAR ciudad DE clientes DONDE CONTAR(*) > 1 AGRUPAR POR ciudad;
ERROR 1111 (HY000): Uso no válido de una función de grupo
```

`DONDE` filtra **filas**, antes de agrupar, así que todavía no hay nada que contar. Las
condiciones sobre `CONTAR`, `SUMAR`... van en `TENIENDO`:

```sql
SELECCIONAR ciudad DE clientes AGRUPAR POR ciudad TENIENDO CONTAR(*) > 1;
```

## 1305: la función no existe

```text
AstroDB [tienda]> SELECCIONAR MAYUSCULA(nombre) DE clientes;
ERROR 1305 (42000): La FUNCION tienda.MAYUSCULA no existe
```

El nombre está mal escrito (es `MAYUSCULAS`, en plural). La lista completa está en
[Funciones](08-Funciones.md); también puedes escribir `ayuda funciones` en la consola.

## Un resultado raro que NO es un error

```sql
SELECCIONAR ciudad, nombre, CONTAR(*) DE clientes AGRUPAR POR ciudad;
```

Para Madrid sale `Ana García` y 2 clientes. ¿Por qué Ana y no Marta? Porque `nombre` no está en
`AGRUPAR POR` ni dentro de una función de grupo, así que se muestra **uno cualquiera** del grupo.
MariaDB lo permite por defecto, pero el resultado no tiene sentido. Con el modo
`ONLY_FULL_GROUP_BY` (por defecto en MySQL 5.7+) sería un error. **Regla**: todo lo que va en
`SELECCIONAR` debe estar en `AGRUPAR POR` o dentro de `CONTAR`/`SUMAR`/... .

← [Copias de seguridad](16-Copias-de-seguridad.md) · Siguiente: [Diccionario español-inglés →](18-Diccionario-espanol-ingles.md)
