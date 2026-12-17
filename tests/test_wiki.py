"""Comprueba la wiki: todos los bloques ```sql deben ser AstroSQL válido y los enlaces
internos deben apuntar a páginas (y apartados) que existen."""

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


def _anclas(pagina):
    with open(os.path.join(WIKI, pagina), encoding="utf-8") as f:
        texto = re.sub(r"```.*?```", "", f.read(), flags=re.S)
    return {_ancla(m) for m in re.findall(r"^#+ (.+)$", texto, flags=re.M)}


def _enlaces():
    for pagina in PAGINAS:
        with open(os.path.join(WIKI, pagina), encoding="utf-8") as f:
            texto = f.read()
        for destino in re.findall(r"\]\(([^)\s]+)\)", texto):
            if "://" in destino:
                continue
            yield pytest.param(pagina, destino, id=f"{pagina}->{destino}")


@pytest.mark.parametrize("pagina,destino", list(_enlaces()))
def test_enlaces_internos(pagina, destino):
    archivo, _, ancla = destino.partition("#")
    objetivo = pagina if not archivo else archivo
    ruta = os.path.normpath(os.path.join(WIKI, objetivo))
    assert os.path.exists(ruta), f"{pagina}: el enlace {destino} apunta a un archivo que no existe"
    if ancla:
        assert ancla in _anclas(os.path.basename(ruta)), f"{pagina}: no existe el apartado #{ancla}"
