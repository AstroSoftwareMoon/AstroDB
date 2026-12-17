"""Textos de ayuda del cliente ``astrodb`` (comando ``ayuda``)."""

AYUDA_GENERAL = """\
Comandos del cliente (no necesitan ';'):
  ayuda [tema]      (\\h)  Muestra esta ayuda o la de un tema, p. ej.: ayuda SELECCIONAR
  salir             (\\q)  Sale del cliente.
  estado            (\\s)  Información de la conexión.
  fuente <archivo>  (\\.)  Ejecuta un archivo .sql.
  traducir <sql>    (\\t)  Muestra cómo se escribe <sql> en MariaDB (inglés), sin ejecutarlo.
  \\ingles                 Activa/desactiva mostrar el equivalente MariaDB de cada sentencia.
  \\c                      Descarta la sentencia que estás escribiendo.
  \\G                      Termina una sentencia y muestra el resultado en vertical.

Temas de ayuda: BASES, TABLAS, TIPOS, INSERTAR, SELECCIONAR, ACTUALIZAR, ELIMINAR,
UNIR, AGRUPAR, FUNCIONES, RESTRICCIONES, INDICES, VISTAS, TRANSACCIONES, ALTERAR,
OPERADORES, DICCIONARIO

Para aprender paso a paso, abre la wiki: wiki/Inicio.md
"""

TEMAS = {
    "BASES": """\
Bases de datos
  CREAR BASE DE DATOS [SI NO EXISTE] nombre;     CREATE DATABASE [IF NOT EXISTS] name;
  BORRAR BASE DE DATOS [SI EXISTE] nombre;       DROP DATABASE [IF EXISTS] name;
  USAR nombre;                                   USE name;
  MOSTRAR BASES DE DATOS;                        SHOW DATABASES;
  SELECCIONAR BASE_DATOS();                      SELECT DATABASE();""",
    "TABLAS": """\
Tablas
  CREAR TABLA [SI NO EXISTE] t (                 CREATE TABLE [IF NOT EXISTS] t (
    id ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,      id INT AUTO_INCREMENT PRIMARY KEY,
    nombre CADENA(100) NO NULO                     name VARCHAR(100) NOT NULL
  );                                             );
  MOSTRAR TABLAS;                                SHOW TABLES;
  DESCRIBIR t;                                   DESCRIBE t;
  MOSTRAR CREAR TABLA t;                         SHOW CREATE TABLE t;
  RENOMBRAR TABLA t A t2;                        RENAME TABLE t TO t2;
  VACIAR TABLA t;                                TRUNCATE TABLE t;
  BORRAR TABLA [SI EXISTE] t;                    DROP TABLE [IF EXISTS] t;""",
    "TIPOS": """\
Tipos de datos (AstroDB -> MariaDB)
  ENTERO -> INT           ENTERO_GRANDE -> BIGINT   DECIMAL(p,s) -> DECIMAL(p,s)
  FLOTANTE -> FLOAT       DOBLE -> DOUBLE           CADENA(n) -> VARCHAR(n)
  TEXTO -> TEXT           BOOLEANO -> BOOLEAN       FECHA -> DATE
  FECHA_HORA -> DATETIME  HORA -> TIME              ENUMERADO('a','b') -> ENUM('a','b')""",
    "INSERTAR": """\
Insertar filas
  INSERTAR EN t (a, b) VALORES (1, 'x'), (2, 'y');      INSERT INTO t (a, b) VALUES (1,'x'), (2,'y');
  INSERTAR EN t SELECCIONAR ... ;                       INSERT INTO t SELECT ... ;
  INSERTAR IGNORAR EN t ...;  (omite duplicados)        INSERT IGNORE INTO t ...;
  SELECCIONAR ULTIMO_ID_INSERTADO();                    SELECT LAST_INSERT_ID();""",
    "SELECCIONAR": """\
Consultas
  SELECCIONAR [DISTINTO] columnas            SELECT [DISTINCT] columns
  DE tabla [COMO alias]                      FROM table [AS alias]
  [UNIR otra SOBRE condición]                [JOIN other ON condition]
  [DONDE condición]                          [WHERE condition]
  [AGRUPAR POR columnas]                     [GROUP BY columns]
  [TENIENDO condición]                       [HAVING condition]
  [ORDENAR POR columna [ASC|DESC]]           [ORDER BY column [ASC|DESC]]
  [LIMITE n [DESPLAZAR m]];                  [LIMIT n [OFFSET m]];
  Unir resultados: consulta1 UNION [TODO] consulta2   (UNION [ALL])""",
    "ACTUALIZAR": """\
Modificar filas
  ACTUALIZAR t ESTABLECER a = 1, b = b + 1 DONDE id = 5;    UPDATE t SET a = 1, b = b + 1 WHERE id = 5;
  ¡Cuidado! Sin DONDE se modifican TODAS las filas.""",
    "ELIMINAR": """\
Eliminar filas
  ELIMINAR DE t DONDE id = 5;        DELETE FROM t WHERE id = 5;
  ELIMINAR (filas) no es lo mismo que BORRAR (la tabla entera): DELETE vs DROP.""",
    "UNIR": """\
Uniones (JOIN)
  ... DE a UNIR b SOBRE a.id = b.a_id               ... FROM a JOIN b ON a.id = b.a_id
  ... DE a UNIR INTERNA b SOBRE ...                 ... FROM a INNER JOIN b ON ...
  ... DE a UNIR IZQUIERDA b SOBRE ...               ... FROM a LEFT JOIN b ON ...
  ... DE a UNIR DERECHA b SOBRE ...                 ... FROM a RIGHT JOIN b ON ...
  ... DE a UNIR CRUZADA b                           ... FROM a CROSS JOIN b""",
    "AGRUPAR": """\
Agrupar y agregar
  SELECCIONAR ciudad, CONTAR(*) DE clientes AGRUPAR POR ciudad TENIENDO CONTAR(*) > 1;
  SELECT city, COUNT(*) FROM clients GROUP BY city HAVING COUNT(*) > 1;
  CONTAR->COUNT  SUMAR->SUM  PROMEDIO->AVG  MINIMO->MIN  MAXIMO->MAX
  GRUPO_CONCATENAR(x SEPARADOR ', ') -> GROUP_CONCAT(x SEPARATOR ', ')""",
    "FUNCIONES": """\
Funciones (AstroDB -> MariaDB)
  Textos:  MAYUSCULAS->UPPER  MINUSCULAS->LOWER  LONGITUD->CHAR_LENGTH  CONCATENAR->CONCAT
           CONCATENAR_SEP->CONCAT_WS  SUBCADENA->SUBSTRING  IZQUIERDA->LEFT  DERECHA->RIGHT
           RECORTAR->TRIM  REEMPLAZAR->REPLACE  INVERTIR->REVERSE  REPETIR->REPEAT
           POSICION->LOCATE  RELLENAR_IZQ->LPAD  RELLENAR_DER->RPAD
  Números: ABSOLUTO->ABS  REDONDEAR->ROUND  TRUNCAR->TRUNCATE  TECHO->CEIL  PISO->FLOOR
           POTENCIA->POW  RAIZ->SQRT  MODULO->MOD  ALEATORIO->RAND  PI->PI  SIGNO->SIGN
  Fechas:  AHORA->NOW  FECHA_ACTUAL->CURDATE  HORA_ACTUAL->CURTIME  FECHA->DATE  AÑO->YEAR
           MES->MONTH  DIA->DAY  HORA->HOUR  MINUTO->MINUTE  SEGUNDO->SECOND
           NOMBRE_DIA->DAYNAME  NOMBRE_MES->MONTHNAME  DIA_SEMANA->DAYOFWEEK
           DIFERENCIA_DIAS->DATEDIFF  SUMAR_DIAS->ADDDATE  FORMATO_FECHA->DATE_FORMAT
  Control: SI->IF  SI_NULO->IFNULL  COALESCER->COALESCE  NULO_SI->NULLIF
           CASO CUANDO ... ENTONCES ... SINO ... FIN -> CASE WHEN ... THEN ... ELSE ... END
           CONVERTIR(x COMO ENTERO) -> CAST(x AS SIGNED)
  Info:    BASE_DATOS->DATABASE  VERSION->VERSION  ULTIMO_ID_INSERTADO->LAST_INSERT_ID""",
    "RESTRICCIONES": """\
Restricciones
  CLAVE PRIMARIA -> PRIMARY KEY     UNICO -> UNIQUE     NO NULO -> NOT NULL
  POR DEFECTO -> DEFAULT            AUTO_INCREMENTO -> AUTO_INCREMENT
  VERIFICAR (precio > 0) -> CHECK (price > 0)
  RESTRICCION fk CLAVE FORANEA (cliente_id) REFERENCIA clientes (id) AL ELIMINAR CASCADA
  CONSTRAINT fk FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
  Acciones: RESTRINGIR (RESTRICT), CASCADA (CASCADE), ESTABLECER NULO (SET NULL)""",
    "INDICES": """\
Índices
  CREAR INDICE idx SOBRE t (col);          CREATE INDEX idx ON t (col);
  CREAR INDICE UNICO idx SOBRE t (col);    CREATE UNIQUE INDEX idx ON t (col);
  BORRAR INDICE idx SOBRE t;               DROP INDEX idx ON t;
  MOSTRAR INDICES DE t;                    SHOW INDEX FROM t;""",
    "VISTAS": """\
Vistas
  CREAR [O REEMPLAZAR] VISTA v COMO SELECCIONAR ...;   CREATE [OR REPLACE] VIEW v AS SELECT ...;
  BORRAR VISTA [SI EXISTE] v;                          DROP VIEW [IF EXISTS] v;
  MOSTRAR CREAR VISTA v;                               SHOW CREATE VIEW v;""",
    "TRANSACCIONES": """\
Transacciones
  INICIAR TRANSACCION;    START TRANSACTION;  (o BEGIN)
  CONFIRMAR;              COMMIT;
  REVERTIR;               ROLLBACK;
  Las sentencias CREAR/BORRAR/ALTERAR confirman automáticamente la transacción en curso.""",
    "ALTERAR": """\
Modificar la estructura de una tabla
  ALTERAR TABLA t AGREGAR COLUMNA c ENTERO [PRIMERO | DESPUES otra];   ALTER TABLE t ADD COLUMN c INT [FIRST | AFTER other];
  ALTERAR TABLA t BORRAR COLUMNA c;                                    ALTER TABLE t DROP COLUMN c;
  ALTERAR TABLA t MODIFICAR COLUMNA c CADENA(200) NO NULO;             ALTER TABLE t MODIFY COLUMN c VARCHAR(200) NOT NULL;
  ALTERAR TABLA t CAMBIAR COLUMNA viejo nuevo ENTERO;                  ALTER TABLE t CHANGE COLUMN old new INT;
  ALTERAR TABLA t RENOMBRAR COLUMNA a A b;                             ALTER TABLE t RENAME COLUMN a TO b;
  ALTERAR TABLA t RENOMBRAR A t2;                                      ALTER TABLE t RENAME TO t2;
  ALTERAR TABLA t AGREGAR UNICO (c);                                   ALTER TABLE t ADD UNIQUE (c);""",
    "OPERADORES": """\
Operadores
  Y -> AND    O -> OR    NO -> NOT
  ES NULO -> IS NULL    NO ES NULO -> IS NOT NULL
  EN (1,2) -> IN (1,2)    NO EN -> NOT IN
  ENTRE 1 Y 5 -> BETWEEN 1 AND 5
  PARECE 'A%' -> LIKE 'A%'   (% = cualquier texto, _ = un carácter)
  EXISTE (subconsulta) -> EXISTS (subquery)
  VERDADERO -> TRUE   FALSO -> FALSE   NULO -> NULL
  =  <>  !=  <  >  <=  >=  +  -  *  /  DIV  %  (iguales en los dos)""",
}
TEMAS["DICCIONARIO"] = "\n\n".join(TEMAS[k] for k in ("OPERADORES", "TIPOS", "FUNCIONES"))
_ALIAS = {"SELECT": "SELECCIONAR", "CONSULTAS": "SELECCIONAR", "JOIN": "UNIR", "UNIONES": "UNIR",
          "BASE": "BASES", "TABLA": "TABLAS", "INSERT": "INSERTAR", "UPDATE": "ACTUALIZAR",
          "DELETE": "ELIMINAR", "GROUP": "AGRUPAR", "INDICE": "INDICES", "VISTA": "VISTAS",
          "TRANSACCION": "TRANSACCIONES", "ALTER": "ALTERAR", "FUNCION": "FUNCIONES",
          "TIPO": "TIPOS", "RESTRICCION": "RESTRICCIONES", "CLAVES": "RESTRICCIONES"}


def ayuda(tema=None):
    if not tema:
        return AYUDA_GENERAL
    from .lexico import normalizar
    k = normalizar(tema.strip().rstrip(";"))
    k = _ALIAS.get(k, k)
    if k in TEMAS:
        return TEMAS[k]
    return f"No hay ayuda sobre '{tema}'.\n\n" + AYUDA_GENERAL
