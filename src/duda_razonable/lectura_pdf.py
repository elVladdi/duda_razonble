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
# VERSIÓN        : 0.3.0
#
# TAREA          : DEV-005 / MVP-02
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
#
# ENTRADAS       : PDF en memoria y configuración de lectura.
# SALIDAS        : Texto y tablas con página y cajas en puntos desde la esquina superior izquierda.
# DEPENDENCIAS   : pdfplumber, pypdfium2, Pillow y adaptador OCR.
# RESTRICCIONES  : Render acotado; cobertura no verificada y conflictos explícitos.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Primera iteración ejecutable de E1.
# 2026-12-12  0.2.0     CHATGPT   OCR regional, exclusiones explícitas y DPI acotado.
# 2026-12-12  0.3.0     CHATGPT   AUDMVP02-01/02: cobertura y equivalencia conservadora.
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


def registrar_region(lectura: Lectura, region: dict, causa: str, cobertura: str) -> None:
    """Registra geometría original y revisión por exclusión o falta de examen."""
    datos = {k: v for k, v in region.items() if k not in ("visible", "regla")}
    datos.update(regla=region["regla"], causa_region=causa, cobertura=cobertura)
    lectura.eventos_pdf.append(datos | {"evento": "region_omitida", "causa": causa})
    if cobertura == "no_verificada":
        lectura.incidencia("cobertura_pdf_no_verificada", datos)


def regiones_pdf(pagina, lectura: Lectura, nativas: list, escasa: bool,
                 lugar: dict, visible: tuple) -> list:
    """Selecciona regiones y conserva exclusiones no comprobadas como incidencias."""
    o = lectura.opciones
    regiones = []
    for n, objeto in enumerate(pagina.images, 1):
        original = caja(objeto)
        r = interseccion(original, visible)
        fuente = objeto.get("srcsize")
        region = lugar | {"region": n, "caja_pt": original, "caja_visible_pt": r,
                          "dimensiones_fuente_px": fuente, "visible": r, "regla": "imagen"}
        if r is None:
            registrar_region(lectura, region, "fuera_pagina", "fuera_visible")
            continue
        if not escasa and o.modo_ocr_pdf == "optimizado":
            if any((i := interseccion(r, w["caja_pt"])) is not None and area(i) >= .95 * area(r)
                   for w in nativas):
                region["regla"] = "cobertura_nativa"
                registrar_region(lectura, region, "cobertura_nativa", "no_verificada")
                continue
            if (fuente and max(r[2]-r[0], r[3]-r[1]) <= o.adorno_pt
                    and max(fuente) <= o.adorno_px):
                region["regla"] = "adorno_pequeno_heuristico"
                registrar_region(lectura, region, "adorno_pequeno_heuristico", "no_verificada")
                continue
        regiones.append(region)
    if escasa:
        regiones.insert(0, lugar | {"region": 0, "caja_pt": visible, "caja_visible_pt": visible,
                                    "dimensiones_fuente_px": None, "visible": visible,
                                    "regla": "texto_nativo_escaso"})
    return regiones


def equivalentes(a: dict, b: dict) -> bool:
    """Solo texto exactamente igual y solapamiento de al menos 80% de ambas cajas."""
    i = interseccion(a["caja_pt"], b["caja_pt"])
    return (i is not None and bool(a["texto"]) and a["texto"] == b["texto"]
            and area(i) >= .8 * max(area(a["caja_pt"]), area(b["caja_pt"])))


def conservar_palabra(lectura: Lectura, palabra: dict, punto: dict, rect: tuple,
                      nativas: list, reconocidas: dict) -> None:
    """No oculta contradicciones: conserva OCR y localiza las dos lecturas."""
    actual = {"texto": palabra["texto"], "caja_pt": rect}
    solapadas = [w for w in nativas if interseccion(rect, w["caja_pt"]) is not None]
    conflictos = [w for w in solapadas if not equivalentes(actual, w)]
    if conflictos:
        lectura.incidencia("conflicto_ocr_nativo", punto | {"caja_pt": rect,
                          "ocr": actual, "nativas": conflictos})
    elif any(equivalentes(actual, w) for w in solapadas):
        return
    # No suprimir un conflicto nativo por otra observación OCR equivalente:
    # la primera observación ya conserva el texto y las cajas en el artefacto.
    previas = reconocidas.setdefault(palabra["texto"], [])
    if any(equivalentes(actual, w) for w in previas):
        return
    previas.append(actual)
    lectura.bloque("ocr", punto | {"caja_pt": list(rect)},
                   **{k: v for k, v in palabra.items() if k != "caja"})


def pagina_pdf(pagina, lectura: Lectura) -> None:
    """Lee texto/tablas y OCR; solo acredita examen de regiones realmente cubiertas."""
    lugar = {"pagina": pagina.page_number}
    o = lectura.opciones
    with lectura.medir("pdf_nativo"):
        texto = pagina.extract_text() or ""
        nativas = []
        if texto:
            lectura.bloque("pdf_nativo", lugar | {"caja_pt": pagina.bbox},
                           texto=texto, palabras=nativas)
            try:
                nativas.extend({"texto": w.get("text"), "caja_pt": caja(w)}
                               for w in pagina.extract_words())
            except MemoryError:
                raise
            except Exception:
                lectura.incidencia("palabras_nativas_ilegibles", lugar)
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
    visible = interseccion(tuple(pagina.bbox), tuple(pagina.cropbox))
    if visible is None:
        lectura.incidencia("pagina_visible_invalida", lugar | {"caja_pt": pagina.bbox})
        return
    regiones = regiones_pdf(pagina, lectura, nativas, escasa, lugar, visible)
    if not regiones:
        lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "sin_region_elegible"})
        return
    examinadas = {}
    raster = None
    pendientes = {r["region"]: "examen_no_finalizado" for r in regiones}
    try:
        # PDFium puede decodificar la imagen fuente completa incluso a DPI bajo.
        for objeto in pagina.images:
            fuente = objeto.get("srcsize")
            if not fuente or fuente[0] * fuente[1] > o.max_pixeles:
                lectura.incidencia("limite_pixeles", lugar | {"limite_pixeles": o.max_pixeles})
                lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "imagen_fuente_excesiva"})
                pendientes = dict.fromkeys(pendientes, "imagen_fuente_excesiva")
                return
        dpi = elegir_dpi(pagina, lectura)
        if dpi is None:
            lectura.incidencia("limite_pixeles", lugar | {"limite_pixeles": o.max_pixeles,
                                                           "dpi_min_pdf": o.dpi_min_pdf})
            lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "raster_excesivo"})
            pendientes = dict.fromkeys(pendientes, "raster_excesivo")
            return
        if dpi < o.dpi_pdf:
            lectura.incidencia("dpi_reducido", lugar | {"dpi": dpi, "dpi_solicitado": o.dpi_pdf})
        with lectura.medir("pdf_render"):
            vista = pagina.to_image(resolution=dpi)
        x0, y0, x1, y1 = vista.bbox
        raster = tuple(vista.bbox)
        with vista.original as imagen:
            if imagen.width * imagen.height > o.max_pixeles:
                lectura.incidencia("limite_pixeles", lugar | {"limite_pixeles": o.max_pixeles})
                pendientes = dict.fromkeys(pendientes, "raster_excesivo")
                lectura.eventos_pdf.append(lugar | {"evento": "pagina_omitida", "causa": "raster_excesivo"})
                return
            sx, sy = (x1-x0)/imagen.width, (y1-y0)/imagen.height
            lectura.eventos_pdf.append(lugar | {"evento": "pagina_ocr", "dpi": dpi,
                                               "pixeles": [imagen.width, imagen.height]})
            completa = o.modo_ocr_pdf == "original" or escasa
            tareas = [(0, raster)] if completa else [(r["region"], r["visible"]) for r in regiones]
            reconocidas = {}
            vistas = set()
            for n, r in tareas:
                if not completa and r in vistas:
                    # El duplicado se resuelve al final según examen efectivo.
                    continue
                vistas.add(r)
                recortada = interseccion(r, raster)
                if recortada is None:
                    pendientes[n] = "fuera_raster"
                    continue
                a = max(0, math.floor((recortada[0]-x0)/sx))
                b = max(0, math.floor((recortada[1]-y0)/sy))
                c = min(imagen.width, math.ceil((recortada[2]-x0)/sx))
                d = min(imagen.height, math.ceil((recortada[3]-y0)/sy))
                if not (a < c and b < d):
                    pendientes[n] = "fuera_raster"
                    continue
                punto = lugar | {"region": n, "dpi": dpi}
                lectura.eventos_pdf.append(punto | {"evento": "region_ocr"})
                antes = len(lectura.incidencias)
                if completa:
                    palabras = lectura.reconocer(imagen, punto)
                else:
                    with lectura.medir("pdf_render"):
                        recorte = imagen.crop((a, b, c, d))
                    with recorte:
                        palabras = lectura.reconocer(recorte, punto)
                # Examen efectivo no significa fidelidad certificada. Un OCR
                # fallido o sin texto no acredita el duplicado ni la cobertura.
                reconocido = bool(palabras) and len(lectura.incidencias) == antes
                if not reconocido:
                    if completa:
                        pendientes = dict.fromkeys(pendientes, "ocr_sin_examen_acreditado")
                    else:
                        pendientes[n] = "ocr_sin_examen_acreditado"
                for palabra in palabras:
                    i, j, k, l = palabra["caja"]
                    rect = (x0+(a+i)*sx, y0+(b+j)*sy, x0+(a+k)*sx, y0+(b+l)*sy)
                    if interseccion(rect, visible) is not None:
                        conservar_palabra(lectura, palabra, punto, rect, nativas, reconocidas)
                if reconocido:
                    examinadas[r] = (n, recortada)
    finally:
        for region in regiones:
            n, r = region["region"], region["visible"]
            # Un raster completo examinado puede cubrir varias imágenes;
            # un recorte regional solo acredita geometría idéntica.
            examen = examinadas.get(raster) if o.modo_ocr_pdf == "original" or escasa else examinadas.get(r)
            if examen and interseccion(r, examen[1]) == r:
                if n != examen[0] and not (o.modo_ocr_pdf == "original" or escasa):
                    registrar_region(lectura, region | {"region_examinada": examen[0], "regla": "geometria_duplicada"},
                                     "region_repetida", "examinada_equivalente_geometrica")
                else:
                    lectura.eventos_pdf.append({k: v for k, v in region.items() if k != "visible"}
                                               | {"evento": "region_examinada", "cobertura": "examinada"})
                continue
            causa = pendientes[n]
            if examen:
                causa = "recorte_incompleto" if interseccion(r, examen[1]) else "fuera_raster"
            elif causa == "examen_no_finalizado" and any(
                    otra["region"] < n and otra["visible"] == r for otra in regiones):
                causa = "duplicado_no_examinado"
            if causa == "duplicado_no_examinado":
                region = region | {"regla": "geometria_duplicada"}
            elif causa in ("fuera_raster", "recorte_incompleto"):
                region = region | {"regla": "recorte_raster"}
            elif causa in ("imagen_fuente_excesiva", "raster_excesivo"):
                region = region | {"regla": "limite_render"}
            registrar_region(lectura, region, causa, "no_verificada")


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
