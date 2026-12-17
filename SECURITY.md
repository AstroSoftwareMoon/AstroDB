# Seguridad

AstroDB es una base de datos **educativa**: no tiene usuarios ni contraseñas y no está pensada
para guardar datos reales ni para estar expuesta a internet. Por eso `astrodb-servidor` escucha
por defecto solo en `127.0.0.1`.

Si encuentras un fallo de seguridad (por ejemplo, una forma de saltarse los parámetros `?` y
hacer inyección SQL, o de leer archivos fuera del directorio de datos), avisa en privado desde la
pestaña **Security → Report a vulnerability** de este repositorio, no en una incidencia pública.
