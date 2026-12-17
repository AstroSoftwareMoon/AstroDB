# Cómo contribuir a AstroDB

¡Gracias por querer ayudar! AstroDB existe para que más gente pueda aprender bases de datos
en español, y cada mejora cuenta: una errata corregida, un ejercicio nuevo o una función más.

## Formas de ayudar

- **Probarlo y contar qué falla.** Abre una incidencia con las sentencias que lo reproducen.
- **Mejorar la wiki.** Explicaciones más claras, ejemplos, ejercicios, erratas...
- **Añadir funciones.** Por ejemplo, alguna función de MariaDB que todavía no tenga equivalente
  en español.
- **Mejorar el motor.** Hay ideas en [Cómo funciona por dentro](wiki/20-Como-funciona-por-dentro.md#ideas-para-seguir-aprendiendo).

## Preparar el entorno

```bash
git clone https://github.com/AstroSoftwareMoon/AstroDB.git
cd AstroDB
pip install -e . pytest
python -m pytest
```

AstroDB no tiene dependencias: solo Python 3.8 o superior.

## Normas del proyecto

1. **Todo en español**: palabras clave, mensajes, comentarios y documentación. Los nombres en
   inglés solo aparecen para mostrar el equivalente en MariaDB.
2. **Fiel a MariaDB**: si algo existe en MariaDB, debe comportarse igual (resultados, códigos de
   error, casos con `NULO`). Si AstroDB se aparta a propósito, hay que explicarlo en la wiki.
3. **Cada palabra nueva va en el diccionario**: añádela a `astrodb/vocabulario.py`, al
   traductor (`astrodb/traductor.py`) y a la página
   [Diccionario español ↔ inglés](wiki/18-Diccionario-espanol-ingles.md).
4. **Con pruebas**: cada cambio del motor lleva su prueba en `tests/`.
5. **La wiki se comprueba sola**: los bloques ` ```sql ` deben ser AstroSQL válido (lo comprueba
   `tests/test_wiki.py`), los de MariaDB van en bloques ` ```mariadb ` y las salidas en
   ` ```text `. Copia las salidas de una ejecución real, no las escribas a mano.

## Imágenes

Las imágenes de `docs/img` se generan con salidas reales del motor:

```bash
python docs/img/fuentes/generar.py
```

Para generarlas necesitas Pillow y Chromium o Chrome.

## Enviar el cambio

1. Haz un *fork* y crea una rama.
2. Asegúrate de que `python -m pytest` pasa.
3. Abre un *pull request* explicando qué cambia y por qué.

Al participar aceptas el [código de conducta](CODE_OF_CONDUCT.md).
