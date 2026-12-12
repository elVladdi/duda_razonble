# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : lectura_base.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Compartir límites, evidencia y adaptador OCR local.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX / CHATGPT
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.3.0
#
# TAREA          : DEV-005 / MVP-02
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
#
# ENTRADAS       : Bytes y localizadores de un solo archivo, recursos locales opcionales.
# SALIDAS        : Bloques ordenados, incidencias localizadas y tiempos por método.
# DEPENDENCIAS   : Python 3.11, Pillow y Tesseract TSV local para OCR.
# RESTRICCIONES  : Sin red. Los recursos y el ejecutable son seleccionados por el operador.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Primera iteración ejecutable de E1.
# 2026-12-09  0.1.1     CODEX     AUD005-01: cuota configurable del job por archivo.
# 2026-12-12  0.2.0     CHATGPT   Opciones experimentales y medición exclusiva por método.
# 2026-12-12  0.3.0     CHATGPT   Relaciones OCR privadas y opción de fondo.
# =============================================================================
"""Tipos internos de la iteración E1 y lectura de imágenes en coordenadas de píxel."""

import csv
import io
import math
import re
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Protocol

from duda_razonable import ingesta


@dataclass(frozen=True)
class Opciones:
    """Límites por archivo y configuración explícita de texto y OCR."""
    max_bytes: int = 32 * 1024**2
    max_descomprimido: int = 64 * 1024**2
    max_paginas: int = 200
    max_pixeles: int = 16_000_000
    segundos: float = 120
    min_caracteres: int = 24
    codificacion: str = "auto"
    tesseract: Path | None = None
    tessdata: Path | None = None
    idiomas: str | None = None
    max_memoria_mb: int = 1024
    modo_ocr_pdf: str = "optimizado"
    dpi_pdf: int = 144
    dpi_min_pdf: int = 72
    adorno_pt: int = 12
    adorno_px: int = 48
    fondo_pdf: str = "examinar"


class Incidencia(ValueError):
    """Causa controlada que se puede registrar sin detalles del sistema."""


class OCR(Protocol):
    """Un adaptador devuelve palabras ordenadas con cajas en píxeles de la imagen."""
    def palabras(self, imagen, opciones: Opciones) -> list[dict]:
        """Obtiene texto, orden, idioma y confianza observados en una imagen."""
        ...


class Tesseract:
    """Ejecuta únicamente el binario local autorizado sobre un PNG por stdin."""

    def palabras(self, imagen, opciones: Opciones) -> list[dict]:
        """Lee TSV conservando orden del motor, caja y confianza en escala 0–100."""
        exe, datos = opciones.tesseract, opciones.tessdata
        if not exe or not datos or not exe.is_file() or not datos.is_dir():
            raise Incidencia("recursos_ocr_ausentes")
        idiomas = (opciones.idiomas or "eng+spa").split("+")
        disponibles = []
        for idioma in idiomas:
            modelo = ingesta.comprobar_ruta(datos / (idioma + ".traineddata"), nueva=True)
            if modelo.is_file() and modelo.lstat().st_nlink == 1:
                disponibles.append(idioma)
        if not disponibles or (opciones.idiomas and disponibles != idiomas):
            raise Incidencia("idioma_ocr_ausente")
        idioma = "+".join(disponibles)
        memoria = io.BytesIO()
        imagen.convert("RGB").save(memoria, format="PNG")
        try:
            proc = subprocess.run(
                [str(exe), "stdin", "stdout", "--tessdata-dir", str(datos),
                 "-l", idioma, "-c", "tessedit_create_tsv=1"],
                input=memoria.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=opciones.segundos, check=True, shell=False,
            )
        except subprocess.TimeoutExpired:
            raise Incidencia("tiempo_ocr") from None
        except (OSError, subprocess.CalledProcessError):
            raise Incidencia("fallo_ocr") from None
        palabras = []
        for r in csv.DictReader(io.StringIO(proc.stdout.decode("utf-8")), delimiter="\t",
                                quoting=csv.QUOTE_NONE):
            if r["level"] != "5" or not r["text"]:
                continue
            x, y, ancho, alto = (int(r[k]) for k in ("left", "top", "width", "height"))
            conf = float(r["conf"])
            palabras.append(dict(texto=r["text"], caja=[x, y, x + ancho, y + alto],
                                 orden=[int(r[k]) for k in ("block_num", "par_num", "line_num", "word_num")],
                                 confianza=conf if math.isfinite(conf) and 0 <= conf <= 100 else None,
                                 idioma=idioma))
        return palabras


class Lectura:
    """Acumula bloques privados en orden e incidencias sin propagar datos a consola."""

    def __init__(self, opciones: Opciones, ocr: OCR | None = None) -> None:
        """Crea un contexto independiente por documento."""
        self.opciones = opciones
        self.plazo = time.monotonic() + opciones.segundos
        self.ocr = Tesseract() if ocr is None else ocr
        self.formato = "desconocido"
        self.bloques: list[dict] = []
        self.incidencias: list[dict] = []
        self.tiempos: dict[str, float] = {}
        self._mediciones: list[list[float]] = []
        self.eventos_pdf: list[dict] = []
        self.relaciones_ocr: list[dict] = []

    @contextmanager
    def medir(self, metodo: str):
        """Mide tiempo exclusivo, descontando métodos anidados (p. ej. OCR en DOCX)."""
        marco = [time.monotonic(), 0.0]
        self._mediciones.append(marco)
        try:
            yield
        finally:
            total = time.monotonic() - marco[0]
            self._mediciones.pop()
            self.tiempos[metodo] = self.tiempos.get(metodo, 0.0) + max(0.0, total - marco[1])
            if self._mediciones:
                self._mediciones[-1][1] += total

    def incidencia(self, causa: str, lugar: dict) -> None:
        """Anota una causa acotada en el localizador donde se observó."""
        self.incidencias.append(dict(causa=causa, localizador=lugar))

    def bloque(self, metodo: str, lugar: dict, **contenido) -> None:
        """Agrega una unidad de evidencia con su localizador real."""
        self.bloques.append(dict(metodo=metodo, localizador=lugar, **contenido))

    def reconocer(self, imagen, lugar: dict) -> list[dict]:
        """Invoca el adaptador con tiempo medido y conserva diagnósticos de recursos."""
        with self.medir("ocr"):
            try:
                restante = self.plazo - time.monotonic()
                if restante <= 0:
                    raise Incidencia("tiempo_ocr")
                palabras = self.ocr.palabras(imagen, replace(self.opciones, segundos=restante))
            except Incidencia as error:
                self.incidencia(str(error), lugar)
                return []
            if not palabras:
                self.incidencia("ocr_sin_texto", lugar)
            return palabras

    def resultado(self, estado: str | None = None) -> dict:
        """Expresa resultados parciales o archivos sin texto sin fabricar evidencia."""
        if estado is None:
            if self.incidencias:
                estado = "parcial" if self.bloques else (
                    "limite" if any(i["causa"].startswith("limite") or i["causa"] == "tiempo_ocr"
                                    for i in self.incidencias) else "ilegible")
            else:
                estado = "leido" if self.bloques else "sin_texto"
        return dict(formato=self.formato, estado=estado, bloques=self.bloques,
                    incidencias=self.incidencias, segundos_por_metodo=self.tiempos,
                    eventos_pdf=self.eventos_pdf, relaciones_ocr=self.relaciones_ocr)


def leer_imagen(datos: bytes, lectura: Lectura, lugar: dict) -> None:
    """Lee JPEG, PNG y TIFF por cuadro; comprueba dimensiones antes de decodificar."""
    from PIL import Image

    with Image.open(io.BytesIO(datos), formats=("JPEG", "PNG", "TIFF")) as imagen:
        for indice in range(lectura.opciones.max_paginas + 1):
            try:
                imagen.seek(indice)
            except EOFError:
                break
            punto = lugar | {"cuadro": indice + 1}
            if indice == lectura.opciones.max_paginas:
                lectura.incidencia("limite_paginas", punto | {"limite_paginas": lectura.opciones.max_paginas})
                break
            if imagen.width * imagen.height > lectura.opciones.max_pixeles:
                lectura.incidencia("limite_pixeles", punto | {"limite_pixeles": lectura.opciones.max_pixeles})
                continue
            for palabra in lectura.reconocer(imagen, punto):
                caja = palabra["caja"]
                lectura.bloque("ocr", punto | {"caja_px": caja},
                               **{k: v for k, v in palabra.items() if k != "caja"})


def idiomas_validos(valor: str) -> bool:
    """Acepta códigos de idioma simples y evita interpretarlos como rutas u opciones."""
    return bool(re.fullmatch(r"[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*", valor))


def validar_opciones(opciones: Opciones) -> None:
    """Rechaza modos, límites y DPI incoherentes antes de abrir documentos."""
    import codecs

    if opciones.fondo_pdf not in ("examinar", "advertir_omitir"):
        raise ValueError("modo fondo inválido")
    if opciones.modo_ocr_pdf not in ("optimizado", "original"):
        raise ValueError("modo PDF inválido")
    if (type(opciones.dpi_min_pdf) is not int or type(opciones.dpi_pdf) is not int
            or not 36 <= opciones.dpi_min_pdf <= opciones.dpi_pdf <= 300):
        raise ValueError("DPI inválido")
    for clave in ("max_bytes", "max_descomprimido", "max_paginas", "max_pixeles",
                  "max_memoria_mb", "segundos", "min_caracteres", "adorno_pt", "adorno_px"):
        valor = getattr(opciones, clave)
        if (type(valor) not in ((int, float) if clave == "segundos" else (int,))
                or not math.isfinite(valor) or valor < (
                0 if clave in ("min_caracteres", "adorno_pt", "adorno_px") else 1)):
            raise ValueError("límite inválido")
    if opciones.codificacion != "auto":
        codecs.lookup(opciones.codificacion)
    if opciones.idiomas and not idiomas_validos(opciones.idiomas):
        raise ValueError("idiomas inválidos")
