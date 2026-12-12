# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : clasificacion.py
# COMPONENTE     : Segmentación y clasificación
# OBJETIVO       : Proponer tipos documentales a partir de E1.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.2.0
# TAREA          : MVP-02
# REQUERIMIENTOS : RF-07–08 (parcial)
# EXPERIMENTO    : E2
# ENTRADAS       : JSON E1 y catálogo local de reglas.
# SALIDAS        : Segmentos con índices y evidencia de tipo.
# DEPENDENCIAS   : Biblioteca estándar Python y módulos existentes del MVP.
# RESTRICCIONES  : Offline, sin inferencias de negocio ni datos privados en consola.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CHATGPT   Primera alternativa experimental basada en reglas.
# 2026-12-12  0.2.0     CHATGPT   AUDMVP02-03: relación contigua identificada, no etiqueta explícita.
# =============================================================================
"""Clasifica por unidad observada de E1; no decide límites documentales definitivos."""

import re
import unicodedata


def normalizar(texto: str) -> str:
    """Normaliza solo para comparar texto, sin sustituir la evidencia original."""
    return " ".join("".join(c for c in unicodedata.normalize("NFD", texto.casefold())
                           if not unicodedata.combining(c)).split())


def lineas(lectura: dict, indices: list[int]) -> list[dict]:
    """Recupera líneas y evidencia E1; agrupa palabras OCR por línea observada."""
    salida = []
    ocr = {}
    for indice in indices:
        bloque = lectura["bloques"][indice]
        lugar = bloque["localizador"]
        evidencia = {"bloque": indice, "localizador": lugar}
        if bloque["metodo"] == "xlsx_celda" and "formula" in bloque:
            continue
        texto = bloque.get("texto")
        orden = bloque.get("orden")
        if bloque["metodo"] == "ocr" and isinstance(orden, list) and len(orden) >= 3:
            base = tuple((k, str(lugar[k])) for k in ("pagina", "hoja", "cuadro", "parte", "parrafo", "tabla", "fila", "celda", "celda_fisica", "imagen", "region") if k in lugar)
            clave = (base, tuple(orden[:3]))
            grupo = ocr.setdefault(clave, [])
            grupo.append((orden, texto or "", evidencia))
        elif isinstance(texto, str):
            for n, linea in enumerate(texto.splitlines(), 1):
                if linea.strip():
                    salida.append({"texto": linea, "evidencias": [evidencia | {"linea": n}]})
        for n, fila in enumerate(bloque.get("filas", []), 1):
            if isinstance(fila, list):
                valores = [str(v) if v is not None else "" for v in fila]
                if len(valores) >= 2:
                    # La cadena es candidata, no separador observado en el original.
                    for j in range(0, len(valores) - 1, 2):
                        if valores[j].strip() and valores[j + 1].strip():
                            salida.append({"texto": valores[j] + ": " + valores[j + 1],
                                           "evidencias": [evidencia | {"fila_tabla": n, "columnas": [j + 1, j + 2]}],
                                           "original": valores[j:j + 2], "relacion": "adyacencia"})
    # Las celdas Excel se asocian únicamente a la celda inmediatamente a la derecha;
    # no se interpretan fórmulas ni números de índice de cadenas compartidas.
    celdas = {}
    for indice in indices:
        bloque = lectura["bloques"][indice]
        lugar = bloque["localizador"]
        if bloque["metodo"] == "xlsx_celda" and "formula" not in bloque:
            valor = bloque.get("texto")
            if valor is None and bloque.get("tipo_celda") in ("n", "str"):
                valor = bloque.get("valor_xml")
            if isinstance(valor, str) and valor.strip():
                celdas[lugar.get("celda")] = (valor, {"bloque": indice, "localizador": lugar})
    for direccion, (valor, evidencia) in celdas.items():
        m = re.fullmatch(r"([A-Z]{1,3})([0-9]+)", direccion or "")
        if m:
            columna = 0
            for letra in m[1]:
                columna = columna * 26 + ord(letra) - 64
            columna += 1
            letras = ""
            while columna:
                columna, resto = divmod(columna - 1, 26)
                letras = chr(65 + resto) + letras
            siguiente = celdas.get(letras + m[2])
            if siguiente:
                salida.append({"texto": valor + ": " + siguiente[0],
                               "evidencias": [evidencia, siguiente[1]], "original": [valor, siguiente[0]],
                               "relacion": "adyacencia"})
    for grupo in ocr.values():
        grupo.sort(key=lambda x: x[0])
        salida.append({"texto": " ".join(x[1] for x in grupo),
                       "evidencias": [x[2] for x in grupo]})
    return salida


def clasificar(lectura: dict, catalogo: dict) -> dict:
    """Agrupa páginas, hojas, cuadros o bloques; marca tipo y límites inciertos."""
    grupos = {}
    for i, bloque in enumerate(lectura["bloques"]):
        lugar = bloque["localizador"]
        unidad = next(((k, lugar[k]) for k in ("pagina", "hoja", "cuadro", "parte") if k in lugar),
                      ("bloque", i))
        grupos.setdefault(unidad, []).append(i)
    segmentos = []
    for numero, (unidad, indices) in enumerate(grupos.items(), 1):
        evidencia = []
        for linea in lineas(lectura, indices):
            texto = normalizar(linea["texto"])
            for tipo, regla in catalogo.items():
                for termino in regla["indicadores"]:
                    if re.search(r"(?<!\w)" + re.escape(normalizar(termino)) + r"(?!\w)", texto):
                        evidencia.append({"tipo": tipo, "indicador": termino, "evidencias": linea["evidencias"]})
        candidatos = sorted({e["tipo"] for e in evidencia})
        segmentos.append({"segmento": numero, "unidad": dict([unidad]), "bloques": indices,
                          "tipo": candidatos[0] if len(candidatos) == 1 else None,
                          "estado_tipo": "propuesto" if len(candidatos) == 1 else
                          "ambiguo" if candidatos else "no_clasificado",
                          "limite": "unidad_tecnica_no_confirmada", "candidatos": candidatos,
                          "evidencias": evidencia})
    return {"archivo": lectura["archivo"], "sha256": lectura["sha256"],
            "estado_e1": lectura["estado"], "segmentos": segmentos,
            "incidencias_e1": lectura["incidencias"], "revision": "pendiente"}
