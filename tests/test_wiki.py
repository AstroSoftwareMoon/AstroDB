"""Comprueba la wiki: todos los bloques ```sql deben ser AstroSQL válido, y los enlaces e
imágenes de la wiki y del README deben apuntar a archivos (y apartados) que existen."""

import os
import re
import unicodedata

import pytest

from astrodb.analizador import analizar
from astrodb.lexico import dividir_sentencias

from conftest import RAIZ

WIKI = os.path.join(RAIZ, "wiki")
PAGINAS = sorted(f for f in os.listdir(WIKI) if f.endswith(".md"))

# Comandos propios de la consola, que no son AstroSQL
COMANDOS_CLIENTE = ("fuente", "traducir", "ayuda", "salir", "estado", "\\")


def _bloques(nombre, lenguaje):
    with open(os.path.join(WIKI, nombre), encoding="utf-8") as f:
        texto = f.read()
    return re.findall(r"```" + lenguaje + r"\n(.*?)```", texto, flags=re.S)


def _sentencias_sql():
    for pagina in PAGINAS:
        for i, bloque in enumerate(_bloques(pagina, "sql")):
            for s in dividir_sentencias(bloque):
                s = s.strip()
                if s and not s.lower().startswith(COMANDOS_CLIENTE):
                    yield pytest.param(s, id=f"{pagina}#{i}")


@pytest.mark.parametrize("sentencia", list(_sentencias_sql()))
def test_bloques_sql_de_la_wiki_son_validos(sentencia):
    assert analizar(sentencia)


def test_la_wiki_tiene_ejemplos():
    assert len(list(_sentencias_sql())) > 100


def _ancla(titulo):
    """Ancla de un título al estilo de GitHub."""
    t = titulo.strip().lower()
    t = "".join(c for c in t if c.isalnum() or c in " -_" or unicodedata.category(c) == "Mn")
    return t.replace(" ", "-")


def _anclas(ruta):
    with open(ruta, encoding="utf-8") as f:
        texto = re.sub(r"```.*?```", "", f.read(), flags=re.S)
    return {_ancla(m) for m in re.findall(r"^#+ (.+)$", texto, flags=re.M)}


DOCUMENTOS = [os.path.join(WIKI, p) for p in PAGINAS] + [
    os.path.join(RAIZ, p) for p in ("README.md", "CONTRIBUTING.md", "CHANGELOG.md")]


def _enlaces():
    for doc in DOCUMENTOS:
        with open(doc, encoding="utf-8") as f:
            texto = f.read()
        destinos = re.findall(r"\]\(([^)\s]+)\)", texto) + re.findall(r'<img src="([^"]+)"', texto)
        nombre = os.path.relpath(doc, RAIZ)
        for destino in destinos:
            if "://" in destino:
                continue
            yield pytest.param(doc, destino, id=f"{nombre}->{destino}")


@pytest.mark.parametrize("doc,destino", list(_enlaces()))
def test_enlaces_internos(doc, destino):
    archivo, _, ancla = destino.partition("#")
    ruta = os.path.normpath(os.path.join(os.path.dirname(doc), archivo)) if archivo else doc
    assert os.path.exists(ruta), f"{doc}: el enlace {destino} apunta a un archivo que no existe"
    if ancla:
        assert ancla in _anclas(ruta), f"{doc}: no existe el apartado #{ancla}"
