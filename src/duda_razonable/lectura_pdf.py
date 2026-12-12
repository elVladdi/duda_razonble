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
# VERSIÓN        : 0.4.0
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
# 2026-12-12  0.4.0     CHATGPT   Correspondencia local y fondo candidato explícito.
# =============================================================================
"""Combina evidencia nativa con OCR por página sin sustituir la transcripción nativa."""

import io
import math
import unicodedata
from difflib import SequenceMatcher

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
            # No se conoce la naturaleza del fondo por geometría. Solo una
            # opción explícita permite omitirlo, siempre con revisión pendiente.
            if (o.fondo_pdf == "advertir_omitir" and area(r) >= .8 * area(visible)
                    and sum(interseccion(r, w["caja_pt"]) is not None for w in nativas) >= 8):
                region["regla"] = "fondo_candidato"
                registrar_region(lectura, region, "fondo_candidato", "no_verificada")
                continue
        regiones.append(region)
    if escasa:
        regiones.insert(0, lugar | {"region": 0, "caja_pt": visible, "caja_visible_pt": visible,
                                    "dimensiones_fuente_px": None, "visible": visible,
                                    "regla": "texto_nativo_escaso"})
    return regiones


def centro(r: tuple) -> tuple:
    """Centro y altura en puntos de página."""
    return ((r[0]+r[2])/2, (r[1]+r[3])/2, r[3]-r[1])


def afinidad(a: tuple, b: tuple) -> float:
    """Solapamiento relativo a caja menor, acotado por proximidad en la línea."""
    i = interseccion(a, b)
    if i is None or min(area(a), area(b)) <= 0:
        return 0.0
    x, y, h = centro(a)
    u, v, k = centro(b)
    if abs(y-v) > .5*max(h, k) or abs(x-u) > .5*max(a[2]-a[0], b[2]-b[0]):
        return 0.0
    return area(i)/min(area(a), area(b))


def equivalentes(a: dict, b: dict) -> bool:
    """Equivalencia exacta, con contención o intersección suficiente de caja menor."""
    return bool(a["texto"]) and a["texto"] == b["texto"] and afinidad(a["caja_pt"], b["caja_pt"]) >= .8


def misma_linea(a: tuple, b: tuple) -> bool:
    """Proximidad vertical relativa a la altura, sin inferir columnas."""
    _, y, h = centro(a)
    _, v, k = centro(b)
    return abs(y-v) <= .6*max(h, k)


def letras(texto: str | None) -> str:
    """Normalización auxiliar solo alfabética; nunca acredita igualdad de cifras."""
    if not texto or not texto.isalpha():
        return ""
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold())
                   if not unicodedata.combining(c))


def union(a: tuple, b: tuple) -> tuple:
    """Rectángulo que contiene dos palabras vecinas."""
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def segmentacion(actual: dict, nativas: list, vecinos: list) -> list:
    """Detecta solo parejas alfabéticas adyacentes; conserva ambas segmentaciones."""
    t = actual["texto"]
    r = actual["caja_pt"]
    if not t or not t.isalpha():
        return []
    candidatos = sorted((w for w in nativas if misma_linea(r, w["caja_pt"])
                         and w["texto"] and w["texto"].isalpha()), key=lambda w: w["caja_pt"][0])
    for a, b in zip(candidatos, candidatos[1:]):
        x, y = a["caja_pt"], b["caja_pt"]
        if (a["texto"]+b["texto"] == t and y[0]-x[2] <= max(x[3]-x[1], y[3]-y[1])
                and afinidad(r, union(x, y)) >= .8):
            return [a, b]
    for v in vecinos:
        if not v["texto"] or not v["texto"].isalpha() or not misma_linea(r, v["caja_pt"]):
            continue
        a, b = sorted((actual, v), key=lambda w: w["caja_pt"][0])
        combinado = a["texto"]+b["texto"]
        caja_combinada = union(a["caja_pt"], b["caja_pt"])
        if b["caja_pt"][0]-a["caja_pt"][2] > max(r[3]-r[1], v["caja_pt"][3]-v["caja_pt"][1]):
            continue
        encontrados = [w for w in candidatos if w["texto"] == combinado
                       and afinidad(caja_combinada, w["caja_pt"]) >= .8]
        if len(encontrados) == 1:
            return encontrados
    return []


def conservar_palabra(lectura: Lectura, palabra: dict, punto: dict, rect: tuple,
                      nativas: list, reconocidas: dict, vecinos: list = ()) -> None:
    """Asocia localmente, sin convertir reconocimiento parecido en igualdad."""
    actual = {"texto": palabra["texto"], "caja_pt": rect,
              "confianza": palabra.get("confianza"), "orden": palabra.get("orden")}
    solapadas = [w for w in nativas if interseccion(rect, w["caja_pt"]) is not None]
    cercanas = sorted(((afinidad(rect, w["caja_pt"]), w) for w in solapadas),
                      key=lambda par: par[0], reverse=True)
    iguales = [w for s, w in cercanas if s >= .8 and equivalentes(actual, w)]
    # Un vecino apenas solapado no contradice una correspondencia exacta;
    # otra caja con apoyo geométrico comparable impide deduplicar.
    competidoras = [w for s, w in cercanas if s >= .8 and w not in iguales]
    relacion, candidatas = None, []
    if len(iguales) == 1 and not competidoras:
        relacion, candidatas = "equivalencia_textual", iguales
        lectura.relaciones_ocr.append(punto | {"categoria": relacion, "ocr": actual, "nativas": candidatas})
        return
    partes = segmentacion(actual, solapadas, vecinos) if solapadas else []
    if partes:
        relacion, candidatas = "segmentacion", partes
    elif cercanas and cercanas[0][0] >= .65 and (len(cercanas) == 1 or cercanas[0][0]-cercanas[1][0] >= .2):
        w = cercanas[0][1]
        t, u = letras(actual["texto"]), letras(w["texto"])
        candidatas = [w]
        if actual["texto"] == w["texto"]:
            relacion = "geometria_ambigua"
        elif t and u and t == u:
            relacion = "tipografica"
        elif t and u and min(len(t), len(u)) >= 4 and SequenceMatcher(None, t, u, autojunk=False).ratio() >= .8:
            relacion = "reconocimiento_probable"
        else:
            relacion = "material"
    elif solapadas:
        relacion, candidatas = "correspondencia_ambigua", solapadas
    else:
        # Desplazamiento de línea: solo indicio con secuencia vecina corroborada,
        # nunca deduplicación por texto fuera de la caja.
        x, y, h = centro(rect)
        proximas = [w for w in nativas if w["texto"] == actual["texto"]
                    and abs(centro(w["caja_pt"])[1]-y) <= 2*h
                    and abs(centro(w["caja_pt"])[0]-x) <= 2*h]
        if len(proximas) == 1:
            w = proximas[0]
            u, v, _ = centro(w["caja_pt"])
            for vecino in vecinos:
                vx, vy, vh = centro(vecino["caja_pt"])
                if not misma_linea(rect, vecino["caja_pt"]):
                    continue
                if any(n["texto"] == vecino["texto"] and n != w
                       and abs(centro(n["caja_pt"])[0]-(vx+u-x)) <= h
                       and abs(centro(n["caja_pt"])[1]-(vy+v-y)) <= h for n in nativas):
                    relacion, candidatas = "linea_desplazada", proximas
                    break
    if relacion:
        evidencia = punto | {"caja_pt": rect, "ocr": actual, "nativas": candidatas,
                             "categoria_discrepancia": relacion}
        # Mantener incidencias, incluso si son probables diferencias tipográficas.
        lectura.incidencia("conflicto_ocr_nativo" if relacion == "material" else "revision_ocr_nativo", evidencia)
    previas = reconocidas.setdefault(palabra["texto"], [])
    # Para OCR/OCR mantener el criterio anterior más estricto.
    duplicado = next((w for w in previas if (i := interseccion(rect, w["caja_pt"])) is not None
                     and area(i) >= .8 * max(area(rect), area(w["caja_pt"]))), None)
    if duplicado is not None:
        lectura.relaciones_ocr.append(punto | {"categoria": "equivalencia_ocr",
                                               "ocr": actual, "ocr_previo": duplicado})
        return
    previas.append(actual | {"localizador": punto})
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
                observadas = []
                for palabra in palabras:
                    i, j, k, l = palabra["caja"]
                    rect = (x0+(a+i)*sx, y0+(b+j)*sy, x0+(a+k)*sx, y0+(b+l)*sy)
                    if interseccion(rect, visible) is not None:
                        observadas.append((palabra, rect))
                for indice, (palabra, rect) in enumerate(observadas):
                    vecinos = [{"texto": v["texto"], "caja_pt": r, "confianza": v.get("confianza")}
                               for j, (v, r) in enumerate(observadas[max(0, indice-1):indice+2], max(0, indice-1))
                               if j != indice and v.get("orden", [])[:3] == palabra.get("orden", [])[:3]]
                    conservar_palabra(lectura, palabra, punto, rect, nativas, reconocidas, vecinos)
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
