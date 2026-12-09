# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : lectura_pdf.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Leer texto, tablas y regiones escaneadas por página.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.0
#
# TAREA          : DEV-005
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
#
# ENTRADAS       : PDF en memoria y configuración de lectura.
# SALIDAS        : Texto y tablas con página y cajas en puntos desde la esquina superior izquierda.
# DEPENDENCIAS   : pdfplumber, pypdfium2, Pillow y adaptador OCR.
# RESTRICCIONES  : Render local acotado y deduplicación espacial frente a palabras nativas.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Primera iteración ejecutable de E1.
# =============================================================================
"""Combina evidencia nativa con OCR por página sin sustituir la transcripción nativa."""

import io
import math

from duda_razonable.lectura_base import Lectura


def caja(objeto: dict) -> tuple:
    """Obtiene el rectángulo en coordenadas superiores de pdfplumber."""
    return tuple(objeto[k] for k in ("x0", "top", "x1", "bottom"))


def centro_dentro(rectangulo: list, region: tuple) -> bool:
    """Comprueba si el centro de una palabra pertenece a la región dada."""
    x = (rectangulo[0] + rectangulo[2]) / 2
    y = (rectangulo[1] + rectangulo[3]) / 2
    return region[0] <= x <= region[2] and region[1] <= y <= region[3]


def pagina_pdf(pagina, lectura: Lectura) -> None:
    """Preserva texto y tablas; usa un solo raster para todas las imágenes de una página."""
    lugar = {"pagina": pagina.page_number}
    with lectura.medir("pdf_nativo"):
        texto = pagina.extract_text()
        if texto:
            lectura.bloque("pdf_nativo", lugar | {"caja_pt": pagina.bbox}, texto=texto)
        nativas = [caja(p) for p in pagina.extract_words()] if texto else []
        imagenes = [caja(i) for i in pagina.images]
    with lectura.medir("pdf_tabla"):
        try:
            for n, tabla in enumerate(pagina.find_tables(), 1):
                lectura.bloque("pdf_tabla", lugar | {"tabla": n, "caja_pt": tabla.bbox},
                               filas=tabla.extract())
        except Exception:
            lectura.incidencia("tabla_ilegible", lugar)
    escasa = not texto.strip() or len(texto.strip()) < lectura.opciones.min_caracteres
    if not escasa and not imagenes:
        return
    for objeto in pagina.images:
        ancho, alto = objeto["srcsize"]
        if ancho * alto > lectura.opciones.max_pixeles:
            lectura.incidencia("limite_pixeles", lugar)
            return
    # PDFium rasteriza a 144 dpi, dos píxeles por punto; validar antes de reservar.
    for x0, y0, x1, y1 in (pagina.mediabox, pagina.cropbox):
        if math.ceil(abs(x1-x0)*2) * math.ceil(abs(y1-y0)*2) > lectura.opciones.max_pixeles:
            lectura.incidencia("limite_pixeles", lugar)
            return
    with lectura.medir("pdf_render"):
        vista = pagina.to_image(resolution=144)
    x0, y0, x1, y1 = vista.bbox
    with vista.original as imagen:
        sx, sy = (x1-x0)/imagen.width, (y1-y0)/imagen.height
        for palabra in lectura.reconocer(imagen, lugar):
            a, b, c, d = palabra["caja"]
            rect = [x0+a*sx, y0+b*sy, x0+c*sx, y0+d*sy]
            if any(centro_dentro(rect, n) for n in nativas):
                continue
            if escasa or any(centro_dentro(rect, region) for region in imagenes):
                lectura.bloque("ocr", lugar | {"caja_pt": rect},
                               **{k: v for k, v in palabra.items() if k != "caja"})


def leer_pdf(datos: bytes, lectura: Lectura) -> str | None:
    """Abre solo los bytes suministrados; registra protección y fallos locales por página."""
    import pdfplumber
    from pdfminer.pdfdocument import PDFPasswordIncorrect

    try:
        documento = pdfplumber.open(io.BytesIO(datos), pages=range(1, lectura.opciones.max_paginas + 2))
    except PDFPasswordIncorrect:
        lectura.incidencia("requiere_clave", {})
        return "protegido"
    except Exception as error:
        # Algunas versiones envuelven la excepción de pdfminer al abrir el PDF.
        if isinstance(error.__cause__ or error.__context__, PDFPasswordIncorrect):
            lectura.incidencia("requiere_clave", {})
            return "protegido"
        raise
    with documento:
        for pagina in documento.pages:
            if pagina.page_number > lectura.opciones.max_paginas:
                lectura.incidencia("limite_paginas", {"pagina": pagina.page_number})
                break
            try:
                pagina_pdf(pagina, lectura)
            except Exception:
                lectura.incidencia("pagina_ilegible", {"pagina": pagina.page_number})
            finally:
                pagina.close()
    return None
