# 20. Cómo funciona por dentro

¿Qué pasa desde que escribes una sentencia hasta que ves la tabla de resultados? AstroDB está
escrito en Python puro (unas 6000 líneas, sin dependencias) precisamente para que se pueda
leer y entender. Esta página es una visita guiada al código.

```text
 "SELECCIONAR nombre DE clientes DONDE edad >= 18"
        │
        ▼
 ┌──────────────┐  lexico.py       Trocea el texto en "tokens" (palabras, números, símbolos)
 │   Léxico     │
 └──────┬───────┘
        ▼
 ┌──────────────┐  analizador.py   Comprueba la gramática y construye un árbol (AST)
 │  Analizador  │  sintaxis.py     Las clases de los nodos del árbol
 └──────┬───────┘
        ▼
 ┌──────────────┐  motor.py        Ejecuta el árbol: recorre tablas, filtra, une, agrupa...
 │    Motor     │  evaluador.py    Calcula expresiones y funciones fila a fila
 └──────┬───────┘  tipos.py, valores.py   Tipos de datos, comparaciones, NULO
        ▼
 ┌──────────────┐  almacenamiento.py   Lee y escribe las tablas en disco (JSON)
 │ Almacenamiento│
 └──────────────┘
```

## 1. Léxico (lexico.py)

El primer paso trocea el texto en **tokens**:

```text
SELECCIONAR nombre DE clientes DONDE edad >= 18;

PALABRA  'SELECCIONAR'
PALABRA  'nombre'
PALABRA  'DE'
PALABRA  'clientes'
PALABRA  'DONDE'
PALABRA  'edad'
SIMBOLO  '>='
NUMERO   18
SIMBOLO  ';'
FIN
```

El léxico se ocupa de los detalles molestos:
- los comentarios (`-- ...`, `# ...`, `/* ... */`), que descarta;
- los textos entre comillas, con sus escapes (`'O''Brien'`, `'\n'`);
- los nombres entre acentos graves (`` `mi tabla` ``);
- los números (`18` → entero, `3.14` → decimal exacto, `1e3` → doble).

Cada palabra guarda también una versión **normalizada**: en mayúsculas y sin tildes. Por eso
`dónde`, `DONDE` y `Donde` son la misma palabra clave.

## 2. Analizador (analizador.py)

El analizador es un **analizador descendente recursivo**: hay una función por cada elemento de
la gramática (`sentencia()`, `seleccionar()`, `expresion()`...) y unas llaman a otras. El
resultado es un **árbol de sintaxis abstracta** (AST):

```text
Seleccionar
├── columnas: [Columna(nombre)]
├── desde:    TablaRef(clientes)
└── donde:    Binaria('>=')
              ├── Columna(edad)
              └── Literal(18)
```

La **precedencia de operadores** (que `1 + 2 * 3` sea 7 y que `Y` vaya antes que `O`) sale de
la forma en que se encadenan las funciones:

```text
expresion → o_logico → y_logico → no_logico → comparacion → suma → producto → unaria → atomo
```

Cuanto más abajo de la cadena, más "fuerte" es el operador.

Cuando algo no encaja, el analizador lanza el error 1064 indicando dónde se paró. Si la palabra
en la que se paró es una palabra de MariaDB (`SELECT`, `WHERE`...), añade la pista en español.
Esos datos están en `vocabulario.py`.

## 3. Motor (motor.py)

El motor recibe el árbol y lo ejecuta. Para un `SELECCIONAR`, el orden **lógico** es este, y es
el mismo en cualquier base de datos SQL:

```text
1. DE / UNIR      → construir las filas de partida (uniendo tablas)
2. DONDE          → quedarse con las filas que cumplen la condición
3. AGRUPAR POR    → hacer grupos
4. TENIENDO       → quedarse con los grupos que cumplen la condición
5. SELECCIONAR    → calcular las columnas del resultado
6. DISTINTO       → quitar repetidos
7. ORDENAR POR    → ordenar
8. LIMITE         → cortar
```

Este orden explica muchas cosas. Por ejemplo, por qué en `DONDE` no puedes usar un alias de
`SELECCIONAR` (paso 5 > paso 2) pero en `ORDENAR POR` sí (paso 7 > paso 5), o por qué
`CONTAR(*)` no se puede usar en `DONDE`.

Las uniones se hacen con **bucles anidados** (*nested loop join*): para cada fila de la
izquierda se recorren todas las de la derecha y se comprueba la condición `SOBRE`. Es el
algoritmo más sencillo. MariaDB lo usa también, pero apoyándose en índices para no recorrer
la tabla entera. También tiene otros algoritmos, como el *hash join*.

### Las restricciones y la atomicidad

Antes de cambiar una tabla, el motor guarda una **copia** de sus filas. Si la sentencia falla a
mitad (por ejemplo, la tercera fila de un `INSERTAR` viola una clave), restaura la copia: así
cada sentencia es atómica. Las transacciones usan la misma idea: la copia se guarda al primer
cambio de cada tabla y `REVERTIR` la restaura. Solo al `CONFIRMAR` se escribe en disco.

MariaDB (InnoDB) es mucho más sofisticado: guarda un **registro de deshacer** (*undo log*) con
los cambios y un **registro de rehacer** (*redo log*) para recuperarse si se va la luz.

## 4. Evaluador de expresiones (evaluador.py)

`evaluar(expresion, contexto)` calcula el valor de una expresión para una fila. Lo más
delicado es el `NULO` y su **lógica de tres valores**: `VERDADERO`, `FALSO` y *desconocido*
(`NULO`):

| `a`      | `b`      | `a Y b`  | `a O b`  |
|----------|----------|----------|----------|
| VERDADERO| NULO     | NULO     | VERDADERO|
| FALSO    | NULO     | FALSO    | NULO     |
| NULO     | NULO     | NULO     | NULO     |

Las funciones están en un diccionario: nombre → (función de Python, nº mínimo de argumentos,
nº máximo, si devuelve `NULO` cuando algún argumento es `NULO`). Para añadir una función nueva
basta con añadir una línea.

## 5. Tipos y comparación de textos (tipos.py, valores.py)

- `DECIMAL` usa el `decimal.Decimal` de Python: `0.1 + 0.2` da exactamente `0.3`. Con `DOBLE`
  daría `0.30000000000000004`.
- Al comparar textos se ignoran mayúsculas y tildes, pero la `ñ` es distinta de la `n`, como
  en la intercalación (*collation*) `utf8mb4_spanish_ci` de MariaDB. Por eso
  `'Núñez' = 'NUÑEZ'` es verdadero y `'año' = 'ano'` es falso.
- Cada tipo sabe convertir y validar los valores (`convertir()`), y lanza los mismos errores que
  MariaDB en modo estricto (1264, 1265, 1292, 1366, 1406).

## 6. Almacenamiento (almacenamiento.py)

Cada tabla se guarda en un archivo JSON legible:

```text
~/.astrodb/datos/
└── tienda/                       ← una carpeta por base de datos
    ├── categorias.tabla.json     ← un archivo por tabla
    ├── clientes.tabla.json
    ├── ...
    └── _vistas.json              ← las definiciones de las vistas
```

```text
{
 "formato": "astrodb-tabla-1",
 "nombre": "categorias",
 "columnas": [
  {"nombre": "id", "tipo": {"nombre": "ENTERO", "params": []}, "nulo": false, "auto_incremento": true, ...},
  {"nombre": "nombre", "tipo": {"nombre": "CADENA", "params": [50]}, "nulo": false, ...}
 ],
 "clave_primaria": ["id"],
 "indices": [{"nombre": "nombre", "columnas": ["nombre"], "unico": true}],
 "foraneas": [],
 "verificaciones": [],
 "auto_incremento": 5,
 "filas": [[1, "Informática"], [2, "Hogar"], [3, "Libros"], [4, "Deportes"]]
}
```

Para no dejar un archivo a medio escribir si el programa se corta, primero se escribe un
archivo temporal y luego se **renombra** encima del original. El renombrado es atómico en el
sistema operativo.

MariaDB guarda los datos en **páginas** binarias de 16 KB organizadas en **árboles B+**
(*B+ trees*), ordenados por la clave primaria. Por eso buscar por clave primaria es tan rápido
incluso con miles de millones de filas.

## 7. Traductor (traductor.py)

El traductor recorre el árbol y lo vuelve a escribir como texto, en español (AstroSQL) o en
inglés (MariaDB). Como trabaja sobre el árbol y no sobre el texto, sabe distinguir una palabra
clave de un nombre. Por ejemplo, en `SELECCIONAR de DE t`, la columna `de` se queda como está
y la palabra clave `DE` se traduce a `FROM`. También añade acentos graves a los nombres que
sean palabras reservadas en MariaDB, como una columna llamada `order`.

Lo usan `traducir`, `\ingles`, `astrodb-volcado --ingles` y `MOSTRAR CREAR TABLA`.

## Mapa de archivos

| Archivo              | Qué hace                                                        |
|----------------------|-----------------------------------------------------------------|
| `lexico.py`          | Texto → tokens                                                  |
| `vocabulario.py`     | Palabras reservadas, funciones y diccionario español↔inglés     |
| `sintaxis.py`        | Clases del árbol (AST)                                          |
| `analizador.py`      | Tokens → árbol                                                  |
| `tipos.py`           | Tipos de datos y conversiones                                   |
| `valores.py`         | Comparaciones, `NULO`, `PARECE`, ordenación                     |
| `evaluador.py`       | Cálculo de expresiones y funciones                              |
| `motor.py`           | Ejecución de sentencias, sesiones y transacciones               |
| `almacenamiento.py`  | Archivos de las tablas                                          |
| `errores.py`         | Catálogo de errores con sus códigos de MariaDB                  |
| `traductor.py`       | Árbol → AstroSQL o MariaDB                                      |
| `cliente.py`         | La consola `astrodb`                                            |
| `red.py`             | `astrodb-servidor` y conexiones remotas                         |
| `volcado.py`         | `astrodb-volcado`                                               |
| `ayuda.py`           | Textos del comando `ayuda`                                      |

## Ideas para seguir aprendiendo

Si te ha picado la curiosidad, estas son buenas mejoras para hacer tú mismo:

1. **Una función nueva**: añade `CAPITALIZAR(texto)` (primera letra en mayúscula) en
   `evaluador.py` y `vocabulario.py`.
2. **Índices de verdad**: haz que `DONDE id = 5` use el índice de la clave primaria en lugar de
   recorrer toda la tabla (un diccionario de Python basta para empezar).
3. **`EXPLICAR`**: una sentencia que muestre el plan de ejecución, como `EXPLAIN` en MariaDB.
4. **Vistas actualizables**: permite `ACTUALIZAR` sobre vistas sencillas.

Las pruebas están en `tests/`. Ejecútalas con `python -m pytest` para comprobar que no rompes
nada.

← [Ejercicios](19-Ejercicios.md) · [Volver al inicio](Inicio.md)
