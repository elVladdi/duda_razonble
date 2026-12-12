# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : lectura_pdf.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Leer texto, tablas y regiones escaneadas por página.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX / CHATGPT
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.2.0
#
# TAREA          : DEV-005 / MVP-02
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
# 2026-12-12  0.2.0     CHATGPT   OCR regional, exclusiones explícitas y DPI acotado.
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


def interseccion(a: tuple, b: tuple) -> tuple | None:
    """Recorta rectángulos a su área común en puntos."""
    r = (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
    return r if r[0] < r[2] and r[1] < r[3] else None


def area(r: tuple) -> float:
    """Calcula área de un rectángulo ya validado."""
    return (r[2] - r[0]) * (r[3] - r[1])


def elegir_dpi(pagina, lectura: Lectura) -> int | None:
    """Calcula un DPI seguro antes de renderizar tanto mediabox como cropbox."""
    o = lectura.opciones
    # PDFium puede rasterizar la mediabox antes de recortar; ambas deben caber.
    for dpi in range(o.dpi_pdf, o.dpi_min_pdf - 1, -1):
        if all(math.ceil(abs(r[2] - r[0]) * dpi / 72) *
               math.ceil(abs(r[3] - r[1]) * dpi / 72) <= o.max_pixeles
               for r in (pagina.mediabox, pagina.cropbox, pagina.bbox)):
            return dpi
    return None


def regiones_pdf(pagina, lectura: Lectura, nativas: list, escasa: bool, lugar: dict) -> list:
    """Selecciona regiones sin descartar sellos solo por tener área reducida."""
    o = lectura.opciones
    if escasa:
        return [(0, tuple(pagina.bbox))]
    regiones = []
    for n, objeto in enumerate(pagina.images, 1):
        r = interseccion(caja(objeto), tuple(pagina.bbox))
        causa = None
        if r is None:
            causa = "fuera_pagina"
        elif o.modo_ocr_pdf == "optimizado":
            ancho, alto = objeto["srcsize"]
            if r in [v for _, v in regiones]:
                causa = "region_repetida"
            # Una sola caja nativa cubre casi toda la imagen: no sumar áreas
            # de palabras solapadas, ni asumir cobertura por mera intersección.
            elif any((i := interseccion(r, w)) is not None and area(i) >= .95 * area(r)
                     for w in nativas):
                causa = "cobertura_nativa"
            elif (max(r[2]-r[0], r[3]-r[1]) <= o.adorno_pt and
                  max(ancho, alto) <= o.adorno_px):
                causa = "adorno_pequeno_heuristico"
        if causa:
            lectura.eventos_pdf.append(lugar | {"region": n, "evento": "region_omitida", "causa": causa})
        else:
            regiones.append((n, r))
    return regiones


def pagina_pdf(pagina, lectura: Lectura) -> None:
    """Lee texto/tablas siempre y OCR completo o regional con límites y localizadores."""
    lugar = {"pagina": pagina.page_number}
    o = lectura.opciones
    with lectura.medir("pdf_nativo"):
        texto = pagina.extract_text() or ""
        if texto:
            lectura.bloque("pdf_nativo", lugar | {"caja_pt": pagina.bbox}, texto=texto)
        nativas = [caja(p) for p in pagina.extract_words()] if texto else []
    with lectura.medir("pdf_tabla"):
        try:
            for n, tabla in enumerate(pagina.find_tables(), 1):
                lectura.bloque("pdf_tabla", lugar | {"tabla": n, "caja_pt": tabla.bbox},
                               filas=tabla.extract())
        except MemoryError:
            raise
        except Exception:
            lectura.incidencia("tabla_ilegible", lugar)
    escasa = not texto.strip() or len(texto.strip()) < o.min_caracteres
    regiones = regiones_pdf(pagina, lectura, nativas, escasa, lugar)
    if not regiones:
        lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "sin_region_elegible"})
        return
    # Aun con DPI reducido, PDFium puede decodificar imágenes fuente completas.
    # No renderizar si una de ellas excede el presupuesto.
    for objeto in pagina.images:
        ancho, alto = objeto["srcsize"]
        if ancho * alto > o.max_pixeles:
            lectura.incidencia("limite_pixeles", lugar | {"limite_pixeles": o.max_pixeles})
            lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "imagen_fuente_excesiva"})
            return
    dpi = elegir_dpi(pagina, lectura)
    if dpi is None:
        lectura.incidencia("limite_pixeles", lugar | {"limite_pixeles": o.max_pixeles,
                                                       "dpi_min_pdf": o.dpi_min_pdf})
        lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "raster_excesivo"})
        return
    if dpi < o.dpi_pdf:
        # Menor resolución puede perder caracteres: queda como lectura parcial.
        lectura.incidencia("dpi_reducido", lugar | {"dpi": dpi, "dpi_solicitado": o.dpi_pdf})
    with lectura.medir("pdf_render"):
        vista = pagina.to_image(resolution=dpi)
    x0, y0, x1, y1 = vista.bbox
    with vista.original as imagen:
        if imagen.width * imagen.height > o.max_pixeles:
            lectura.incidencia("limite_pixeles", lugar | {"limite_pixeles": o.max_pixeles})
            lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "raster_excesivo"})
            return
        sx, sy = (x1-x0)/imagen.width, (y1-y0)/imagen.height
        lectura.eventos_pdf.append(lugar | {"evento": "pagina_ocr", "dpi": dpi,
                                           "pixeles": [imagen.width, imagen.height]})
        if o.modo_ocr_pdf == "original" or escasa:
            tareas = [(0, (0, 0, imagen.width, imagen.height))]
        else:
            tareas = []
            for n, r in regiones:
                # Redondear hacia afuera y acotar al raster real. Mantener origen
                # del recorte para transformar cada palabra a puntos de página.
                a = max(0, math.floor((r[0]-x0)/sx))
                b = max(0, math.floor((r[1]-y0)/sy))
                c = min(imagen.width, math.ceil((r[2]-x0)/sx))
                d = min(imagen.height, math.ceil((r[3]-y0)/sy))
                if a < c and b < d:
                    tareas.append((n, (a, b, c, d)))
                else:
                    lectura.eventos_pdf.append(lugar | {"region": n, "evento": "region_omitida",
                                                        "causa": "fuera_raster"})
        reconocidas = {}
        for n, (a, b, c, d) in tareas:
            punto = lugar | {"region": n}
            lectura.eventos_pdf.append(punto | {"evento": "region_ocr", "dpi": dpi})
            if n == 0:
                palabras = lectura.reconocer(imagen, punto)
            else:
                with lectura.medir("pdf_render"):
                    recorte = imagen.crop((a, b, c, d))
                with recorte:
                    palabras = lectura.reconocer(recorte, punto)
            for palabra in palabras:
                i, j, k, l = palabra["caja"]
                rect = [x0+(a+i)*sx, y0+(b+j)*sy, x0+(a+k)*sx, y0+(b+l)*sy]
                if any(centro_dentro(rect, w) for w in nativas):
                    continue
                if not escasa and not any(centro_dentro(rect, r) for _, r in regiones):
                    continue
                # Regiones solapadas pueden devolver la misma palabra. No
                # eliminar lecturas distintas que se contradigan.
                if any((i := interseccion(tuple(rect), w)) is not None
                       and area(i) >= .8 * min(area(tuple(rect)), area(w)) for w in reconocidas.get(palabra["texto"], [])):
                    continue
                reconocidas.setdefault(palabra["texto"], []).append(tuple(rect))
                lectura.bloque("ocr", punto | {"caja_pt": rect, "dpi": dpi},
                               **{k: v for k, v in palabra.items() if k != "caja"})
    if not tareas:
        lectura.incidencia("regiones_fuera_raster", lugar)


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
                lectura.incidencia("limite_paginas", {"pagina": pagina.page_number,
                                                     "limite_paginas": lectura.opciones.max_paginas})
                break
            try:
                pagina_pdf(pagina, lectura)
            except MemoryError:
                lectura.incidencia("limite_memoria", {"pagina": pagina.page_number,
                                                    "max_memoria_mb": lectura.opciones.max_memoria_mb})
                return "parcial" if lectura.bloques else "limite"
            except Exception:
                lectura.incidencia("pagina_ilegible", {"pagina": pagina.page_number})
            finally:
                pagina.close()
    return None
