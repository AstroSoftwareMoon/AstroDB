#!/usr/bin/env python3
"""Genera las imágenes de ``docs/img`` a partir de salidas REALES de AstroDB.

Las capturas de la consola no están dibujadas a mano: el script ejecuta las sentencias en
un AstroDB de verdad (con ``ejemplos/tienda.sql``), recoge lo que imprime el cliente y lo
pinta en HTML. Después lo fotografía con Chromium y monta el GIF con Pillow.

Necesita:
  * Pillow (``pip install pillow``)
  * Chromium o Google Chrome. Se busca en la variable ``CHROMIUM`` y en el PATH.

Uso:
    python docs/img/fuentes/generar.py            # todas las imágenes
    python docs/img/fuentes/generar.py banner     # solo algunas
"""

import builtins
import html
import io
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, RAIZ)

from PIL import Image, ImageDraw  # noqa: E402

import astrodb  # noqa: E402
from astrodb import traductor, vocabulario  # noqa: E402
from astrodb.cliente import Cliente  # noqa: E402
from astrodb.tipos import TIPOS  # noqa: E402

IMG = os.path.join(RAIZ, "docs", "img")
LOGO = "file://" + os.path.join(IMG, "logo.svg")
TMP = tempfile.mkdtemp(prefix="astrodb-img-")

# ---------------------------------------------------------------------------
# Chromium
# ---------------------------------------------------------------------------


def _chromium():
    candidatos = [os.environ.get("CHROMIUM"), "chromium", "chromium-browser", "google-chrome",
                  "chrome", "/opt/pw-browsers/chromium"]
    for c in candidatos:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    sys.exit("No encuentro Chromium/Chrome: indica su ruta en la variable CHROMIUM")


CHROMIUM = None


def foto(html_texto, ancho, alto, escala=2, nombre="pagina"):
    """Renderiza un HTML y devuelve una imagen de Pillow."""
    global CHROMIUM
    CHROMIUM = CHROMIUM or _chromium()
    entrada = os.path.join(TMP, nombre + ".html")
    salida = os.path.join(TMP, nombre + ".png")
    with open(entrada, "w", encoding="utf-8") as f:
        f.write(html_texto)
    subprocess.run([CHROMIUM, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--disable-component-update", "--no-first-run", "--disable-extensions",
                    f"--force-device-scale-factor={escala}", f"--window-size={ancho},{alto}",
                    f"--screenshot={salida}", "file://" + entrada],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return Image.open(salida).convert("RGB")


def esquinas_redondas(im, radio):
    mascara = Image.new("L", im.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), radio, fill=255)
    im = im.convert("RGBA")
    im.putalpha(mascara)
    return im


def guardar_png(im, nombre):
    ruta = os.path.join(IMG, nombre)
    im.save(ruta, optimize=True)
    print(f"  {nombre}: {im.size[0]}x{im.size[1]}, {os.path.getsize(ruta) // 1024} KB")


# ---------------------------------------------------------------------------
# Sesiones reales con el cliente de AstroDB
# ---------------------------------------------------------------------------


class Sesion:
    """Un cliente de AstroDB de verdad cuya salida se recoge en un texto."""

    def __init__(self):
        self.salida = io.StringIO()
        con = astrodb.Motor(tempfile.mkdtemp(dir=TMP)).sesion()   # lo mismo que usa el cliente
        with open(os.path.join(RAIZ, "ejemplos", "tienda.sql"), encoding="utf-8") as f:
            con.ejecutar(f.read())
        con.ejecutar("USAR tienda")
        self.cliente = Cliente(con, "local, datos en ~/.astrodb/datos", salida=self.salida,
                               errores_a=self.salida, forzar=True)

    def _recoger(self):
        texto = self.salida.getvalue()
        self.salida.seek(0)
        self.salida.truncate()
        # los tiempos cambian en cada ejecución: los fijamos para que las imágenes no cambien
        texto = re.sub(r"\(\d+,\d+ seg\)", "(0,001 seg)", texto)
        return (texto[:-1] if texto.endswith("\n") else texto).split("\n")

    def bienvenida(self):
        def sin_entrada(*_):
            raise EOFError
        original = builtins.input
        builtins.input = sin_entrada
        try:
            self.cliente.interactivo()
        finally:
            builtins.input = original
        lineas = self._recoger()
        fin = max(i for i, l in enumerate(lineas) if "\\ingles" in l)
        return lineas[:fin + 1]

    def ejecutar(self, entrada):
        self.cliente.ejecutar_guion(entrada + "\n")
        return self._recoger()


# ---------------------------------------------------------------------------
# Coloreado
# ---------------------------------------------------------------------------

PALABRAS_ES = set(vocabulario.RESERVADAS) | {"POR", "TABLA", "TABLAS", "BASE", "DATOS", "CLAVE",
                                             "PRIMARIA", "FORANEA", "REFERENCIA", "INDICE", "VISTA"}
PALABRAS_ES |= {w for k in traductor._EN for w in k.split()} | set(TIPOS)
FUNCIONES_ES = set(vocabulario.FUNCIONES)
PALABRAS_EN = {w for v in traductor._EN.values() for w in v.split()} | {"JOIN", "INNER"}
FUNCIONES_EN = set(vocabulario.FUNCIONES.values())

_TOKEN = re.compile(r"'(?:[^'\\]|\\.)*'?|\"(?:[^\"\\]|\\.)*\"?|\d+(?:\.\d+)?|[^\W\d]\w*|\s+|.", re.U)


def colorear_sql(texto, ingles=False):
    palabras = PALABRAS_EN if ingles else PALABRAS_ES
    funciones = FUNCIONES_EN if ingles else FUNCIONES_ES
    segmentos = []
    toks = _TOKEN.findall(texto)
    for i, t in enumerate(toks):
        sig = toks[i + 1] if i + 1 < len(toks) else ""
        if t[:1] in "'\"":
            clase = "str"
        elif t[:1].isdigit():
            clase = "num"
        elif t.upper() in funciones and sig == "(":
            clase = "fn"
        elif t.upper() in palabras or (t.upper() == "BY" and ingles):
            clase = "kw"
        else:
            clase = "en" if ingles else ""
        segmentos.append((t, clase))
    return segmentos


def colorear_salida(lineas):
    """Convierte las líneas de salida del cliente en líneas de segmentos (texto, clase)."""
    resultado = []
    bordes = 0  # bordes "+---+" vistos en la tabla actual: la cabecera va tras el primero
    for l in lineas:
        if not l.startswith(("+", "|")):
            bordes = 0
        if l.startswith("-- MariaDB: "):
            resultado.append([("-- MariaDB: ", "com")] + colorear_sql(l[12:], ingles=True))
        elif l.startswith("ERROR"):
            m = re.match(r"(ERROR \d+ \(\w+\):)(.*?)(\s*\(Pista:.*\))?$", l)
            segs = [(m.group(1), "err"), (m.group(2), "errmsg")]
            if m.group(3):
                segs.append((m.group(3), "pista"))
            resultado.append(segs)
        elif l.startswith("+"):
            resultado.append([(l, "borde")])
            bordes += 1
        elif l.startswith("|"):
            partes = l.split("|")
            segs = []
            es_cab = bordes == 1
            for j, p in enumerate(partes):
                if j:
                    segs.append(("|", "borde"))
                if j in (0, len(partes) - 1):
                    continue
                v = p.strip()
                if es_cab:
                    clase = "cab"
                elif v == "NULL":
                    clase = "nulo"
                elif re.fullmatch(r"-?\d+(\.\d+)?", v):
                    clase = "num"
                else:
                    clase = ""
                segs.append((p, clase))
            resultado.append(segs)
        elif re.match(r"(\d+ filas? en el conjunto|Conjunto vacío|Consulta OK)", l):
            resultado.append([(l, "ok")])
        elif l.startswith("Equivalente MariaDB"):
            resultado.append([(l, "aviso")])
        elif l.startswith(("Bienvenido", "Versión", "AstroDB es", "Escribe")):
            resultado.append([(l, "suave")])
        else:
            resultado.append([(l, "")])
    return resultado


PROMPT = "AstroDB [tienda]> "
CONTINUAR = "    -> "


def lineas_entrada(texto, cursor=False):
    lineas = []
    for i, parte in enumerate(texto.split("\n")):
        prompt = [(PROMPT, "prompt")] if i == 0 else [(CONTINUAR, "cont")]
        lineas.append(prompt + colorear_sql(parte))
    if cursor:
        lineas[-1].append((" ", "cursor"))
    return lineas


def partir(lineas, columnas):
    """Parte las líneas largas en varias, como hace un terminal."""
    resultado = []
    for segs in lineas:
        actual, ancho = [], 0
        for texto, clase in segs:
            while texto:
                cabe = columnas - ancho
                trozo, texto = texto[:cabe], texto[cabe:]
                actual.append((trozo, clase))
                ancho += len(trozo)
                if ancho >= columnas and texto:
                    resultado.append(actual)
                    actual, ancho = [], 0
        resultado.append(actual)
    return resultado


# ---------------------------------------------------------------------------
# HTML del terminal
# ---------------------------------------------------------------------------

COLUMNAS = 96
LINEA = 22          # px por línea
CARACTER = 9.03     # px por carácter con DejaVu Sans Mono a 15 px

CSS_TERMINAL = """
* { box-sizing: border-box; }
body { margin: 0; font-family: 'DejaVu Sans Mono', monospace; }
.fondo { padding: 40px; min-height: 100vh;
         background: linear-gradient(135deg, #5b21b6 0%, #1e3a8a 52%, #0e7490 100%); }
.fondo.plano { padding: 0; background: #0d1117; }
.ventana { background: #0d1117; border-radius: 12px; overflow: hidden;
           box-shadow: 0 24px 60px rgba(0,0,0,.45), 0 0 0 1px rgba(255,255,255,.08); }
.plano .ventana { border-radius: 0; box-shadow: none; }
.barra { height: 40px; background: #161b22; display: flex; align-items: center; padding: 0 16px;
         position: relative; border-bottom: 1px solid #21262d; }
.barra i { width: 12px; height: 12px; border-radius: 50%; margin-right: 8px; display: inline-block; }
.barra .t { position: absolute; left: 0; right: 0; text-align: center; color: #8b949e;
            font: 500 13px Inter, sans-serif; pointer-events: none; }
pre { margin: 0; padding: 18px 20px; font: 15px/22px 'DejaVu Sans Mono', monospace; color: #c9d1d9;
      white-space: pre; overflow: hidden; }
.prompt { color: #a78bfa; font-weight: bold; } .cont { color: #6e7681; }
.kw { color: #ff7b72; } .fn { color: #d2a8ff; } .str { color: #a5d6ff; } .num { color: #79c0ff; }
.en { color: #8b949e; } .com { color: #6e7681; font-style: italic; }
.borde { color: #484f58; } .cab { color: #f0f6fc; font-weight: bold; } .nulo { color: #6e7681; font-style: italic; }
.ok { color: #7ee787; } .err { color: #ff7b72; font-weight: bold; } .errmsg { color: #ffa198; }
.pista { color: #e3b341; font-weight: bold; } .aviso { color: #e3b341; } .suave { color: #8b949e; }
.shell { color: #7ee787; font-weight: bold; }
.cursor { background: #a78bfa; }
"""


def html_terminal(lineas, titulo="astrodb — tienda", filas=None, plano=False):
    lineas = partir(lineas, COLUMNAS)
    if filas:
        lineas = lineas[-filas:]
        lineas += [[]] * (filas - len(lineas))
    cuerpo = "\n".join("".join(
        f'<span class="{c}">{html.escape(t)}</span>' if c else html.escape(t) for t, c in segs)
        for segs in lineas)
    puntos = "".join(f'<i style="background:{c}"></i>' for c in ("#ff5f57", "#febc2e", "#28c840"))
    pagina = (f"<!doctype html><meta charset='utf-8'><style>{CSS_TERMINAL}</style>"
              f"<div class='fondo{' plano' if plano else ''}'><div class='ventana'>"
              f"<div class='barra'>{puntos}<span class='t'>{html.escape(titulo)}</span></div>"
              f"<pre>{cuerpo}</pre></div></div>")
    margen = 0 if plano else 80
    ancho = round(COLUMNAS * CARACTER + 40 + margen)
    alto = 40 + 1 + 36 + LINEA * len(lineas) + margen
    return pagina, ancho, alto


def captura_terminal(lineas, nombre, titulo="astrodb — tienda"):
    pagina, ancho, alto = html_terminal(lineas, titulo)
    guardar_png(foto(pagina, ancho, alto, 2, nombre), nombre)


def transcripcion(sesion, entradas, cursor_final=True):
    lineas = []
    for e in entradas:
        lineas += lineas_entrada(e)
        lineas += colorear_salida(sesion.ejecutar(e))
    if cursor_final:
        lineas += lineas_entrada("", cursor=True)
    return lineas


# ---------------------------------------------------------------------------
# Imágenes
# ---------------------------------------------------------------------------


def img_consola():
    s = Sesion()
    lineas = transcripcion(s, [
        "SELECCIONAR ciudad, CONTAR(*) COMO clientes\nDE clientes AGRUPAR POR ciudad;",
        "\\ingles",
        "SELECCIONAR nombre, precio DE productos\nDONDE precio > 50 ORDENAR POR precio DESC;",
    ])
    captura_terminal(lineas, "consola.png")


def img_pista():
    s = Sesion()
    lineas = transcripcion(s, [
        "SELECT * FROM clientes;",
        "SELECCIONAR nombre DE cliente;",
        "INSERTAR EN categorias (nombre) VALORES ('Libros');",
    ])
    captura_terminal(lineas, "pista.png")


def img_demo():
    """GIF animado: se teclean sentencias y aparece la respuesta real."""
    s = Sesion()
    filas = 24
    fotogramas = []  # (imagen, milisegundos)

    def fotograma(lineas, ms):
        pagina, ancho, alto = html_terminal(lineas, filas=filas, plano=True)
        fotogramas.append((foto(pagina, ancho, alto, 1, "demo"), ms))

    # el primer fotograma es el que se ve antes de que arranque la animación: que tenga contenido
    pantalla = [[("$ ", "shell"), ("astrodb tienda", "")]] + colorear_salida(s.bienvenida()) + [[]]
    fotograma(pantalla + lineas_entrada("", cursor=True), 2200)

    escenas = [
        ("SELECCIONAR ciudad, CONTAR(*) COMO clientes\nDE clientes AGRUPAR POR ciudad;", 3000),
        ("\\ingles", 1300),
        ("SELECCIONAR nombre, precio DE productos\nDONDE precio > 50 ORDENAR POR precio DESC;", 3800),
        ("SELECT * FROM clientes;", 4500),
    ]
    for entrada, pausa in escenas:
        for i in range(0, len(entrada) + 3, 3):
            fotograma(pantalla + lineas_entrada(entrada[:i], cursor=True), 45)
        fotograma(pantalla + lineas_entrada(entrada, cursor=True), 350)
        pantalla = pantalla + lineas_entrada(entrada) + colorear_salida(s.ejecutar(entrada))
        fotograma(pantalla + lineas_entrada("", cursor=True), pausa)

    # paleta común para que los colores no "bailen" entre fotogramas
    ancho, alto = fotogramas[0][0].size
    elegidos = [im for im, ms in fotogramas if ms > 1000]   # las pantallas "terminadas"
    muestra = Image.new("RGB", (ancho, alto * len(elegidos)))
    for k, im in enumerate(elegidos):
        muestra.paste(im, (0, alto * k))
    paleta = muestra.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE)
    imagenes = [im.quantize(palette=paleta, dither=Image.Dither.NONE) for im, _ in fotogramas]
    ruta = os.path.join(IMG, "demo.gif")
    imagenes[0].save(ruta, save_all=True, append_images=imagenes[1:], loop=0,
                     duration=[ms for _, ms in fotogramas], optimize=True, disposal=1)
    print(f"  demo.gif: {len(imagenes)} fotogramas, {os.path.getsize(ruta) // 1024} KB")


def _estrellas(ancho, alto, n, semilla):
    rnd = random.Random(semilla)
    puntos = []
    for _ in range(n):
        x, y = rnd.uniform(0, ancho), rnd.uniform(0, alto)
        r = rnd.choice([1, 1, 1, 1.5, 2])
        op = rnd.uniform(.25, .9)
        puntos.append(f"<i style='left:{x:.0f}px;top:{y:.0f}px;width:{r}px;height:{r}px;opacity:{op:.2f}'></i>")
    return "".join(puntos)


CSS_MARCA = """
* { box-sizing: border-box; margin: 0; }
body { font-family: Inter, sans-serif; color: #e2e8f0; }
.lienzo { position: relative; overflow: hidden;
  background: radial-gradient(ellipse 60% 80% at 12% 15%, rgba(124,58,237,.55), transparent 60%),
              radial-gradient(ellipse 50% 70% at 95% 100%, rgba(8,145,178,.55), transparent 60%),
              linear-gradient(160deg, #0b1023, #0a0f1f 60%, #071a24); }
.lienzo > i { position: absolute; background: #fff; border-radius: 50%; }
.titulo { font-weight: 800; letter-spacing: -2px; line-height: 1;
  background: linear-gradient(90deg, #ffffff, #c4b5fd 55%, #67e8f9);
  -webkit-background-clip: text; background-clip: text; color: transparent; }
.lema { color: #f1f5f9; font-weight: 600; }
.sub { color: #94a3b8; }
.tarjeta { background: rgba(13,17,23,.82); border: 1px solid rgba(255,255,255,.12);
  border-radius: 14px; box-shadow: 0 18px 40px rgba(0,0,0,.4); }
.etiqueta { font: 700 13px Inter, sans-serif; letter-spacing: 1.5px; text-transform: uppercase; }
.es { color: #c4b5fd; } .en2 { color: #67e8f9; }
code { font-family: 'DejaVu Sans Mono', monospace; white-space: pre; color: #c9d1d9; }
.kw { color: #ff7b72; } .fn { color: #d2a8ff; } .str { color: #a5d6ff; } .num { color: #79c0ff; } .en { color: #c9d1d9; }
.flecha { color: #64748b; font: 600 15px Inter, sans-serif; }
"""


def _codigo(texto, ingles=False):
    return "".join(f'<span class="{c}">{html.escape(t)}</span>' if c else html.escape(t)
                   for t, c in colorear_sql(texto, ingles))


ES = "SELECCIONAR nombre DE clientes\nDONDE ciudad = 'Madrid';"
EN = "SELECT nombre FROM clientes\nWHERE ciudad = 'Madrid';"


def img_banner():
    ancho, alto = 1280, 400
    pagina = f"""<!doctype html><meta charset='utf-8'><style>{CSS_MARCA}</style>
<div class='lienzo' style='width:{ancho}px;height:{alto}px'>{_estrellas(ancho, alto, 140, 7)}
 <div style='position:absolute;left:72px;top:72px'>
  <div style='display:flex;align-items:center;gap:22px'>
   <img src='{LOGO}' width='112' height='112'>
   <div class='titulo' style='font-size:96px'>AstroDB</div>
  </div>
  <div class='lema' style='font-size:30px;margin-top:30px'>La base de datos que habla español</div>
  <div class='sub' style='font-size:19px;margin-top:14px'>SQL en español&nbsp; · &nbsp;al estilo de MariaDB&nbsp; · &nbsp;con wiki para aprender</div>
 </div>
 <div style='position:absolute;right:64px;top:58px;width:470px'>
  <div class='tarjeta' style='padding:18px 22px'>
   <div class='etiqueta es'>AstroSQL · español</div>
   <code style='display:block;font-size:19px;line-height:29px;margin-top:10px'>{_codigo(ES)}</code>
  </div>
  <div class='flecha' style='text-align:center;margin:10px 0'>↓ &nbsp;se traduce a&nbsp; ↓</div>
  <div class='tarjeta' style='padding:18px 22px'>
   <div class='etiqueta en2'>MariaDB · inglés</div>
   <code style='display:block;font-size:19px;line-height:29px;margin-top:10px'>{_codigo(EN, True)}</code>
  </div>
 </div>
</div>"""
    guardar_png(esquinas_redondas(foto(pagina, ancho, alto, 2, "banner"), 36), "banner.png")


def img_social():
    ancho, alto = 1280, 640
    pagina = f"""<!doctype html><meta charset='utf-8'><style>{CSS_MARCA}</style>
<div class='lienzo' style='width:{ancho}px;height:{alto}px'>{_estrellas(ancho, alto, 200, 11)}
 <div style='position:absolute;left:0;right:0;top:70px;text-align:center'>
  <div style='display:inline-flex;align-items:center;gap:26px'>
   <img src='{LOGO}' width='136' height='136'>
   <div class='titulo' style='font-size:118px'>AstroDB</div>
  </div>
  <div class='lema' style='font-size:38px;margin-top:26px'>La base de datos que habla español</div>
 </div>
 <div style='position:absolute;left:110px;right:110px;top:370px;display:flex;gap:28px;align-items:center'>
  <div class='tarjeta' style='flex:1;padding:20px 24px'>
   <div class='etiqueta es'>AstroSQL · español</div>
   <code style='display:block;font-size:20px;line-height:30px;margin-top:10px'>{_codigo(ES)}</code>
  </div>
  <div class='flecha' style='font-size:34px'>→</div>
  <div class='tarjeta' style='flex:1;padding:20px 24px'>
   <div class='etiqueta en2'>MariaDB · inglés</div>
   <code style='display:block;font-size:20px;line-height:30px;margin-top:10px'>{_codigo(EN, True)}</code>
  </div>
 </div>
 <div class='sub' style='position:absolute;left:0;right:0;bottom:34px;text-align:center;font-size:20px'>
  Aprende bases de datos en tu idioma&nbsp; · &nbsp;github.com/AstroSoftwareMoon/AstroDB</div>
</div>"""
    guardar_png(foto(pagina, ancho, alto, 1, "social"), "social-preview.png")


IMAGENES = {"banner": img_banner, "social": img_social, "consola": img_consola,
            "pista": img_pista, "demo": img_demo}

if __name__ == "__main__":
    elegidas = sys.argv[1:] or list(IMAGENES)
    for nombre in elegidas:
        print(f"Generando {nombre}...")
        IMAGENES[nombre]()
    shutil.rmtree(TMP, ignore_errors=True)
