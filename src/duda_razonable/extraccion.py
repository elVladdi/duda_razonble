# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : extraccion.py
# COMPONENTE     : Extracción por reglas
# OBJETIVO       : Extraer campos explícitos y localizar evidencia.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.2.0
# TAREA          : MVP-02
# REQUERIMIENTOS : RF-12–13,47 (parcial)
# EXPERIMENTO    : E3
# ENTRADAS       : Lectura E1, segmentos E2 y catálogo provisional.
# SALIDAS        : Campos por segmento con original, estado y evidencia.
# DEPENDENCIAS   : Biblioteca estándar Python y módulos existentes del MVP.
# RESTRICCIONES  : Offline, sin inferencias de negocio ni datos privados en consola.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CHATGPT   Primera alternativa experimental basada en reglas.
# 2026-12-12  0.2.0     CHATGPT   AUDMVP02-03: evidencia tipada y ambigüedad de parejas contiguas.
# =============================================================================
"""Extrae pares etiqueta/valor explícitos; ausencia de coincidencia no significa ausencia del dato."""

import re

from duda_razonable.clasificacion import lineas, normalizar

CAMPOS = {
    "fecha": ["fecha", "date", "invoice date", "fecha de emision"],
    "monto": ["monto", "amount", "total", "importe", "total amount"],
    "moneda": ["moneda", "currency"],
    "incoterm": ["incoterm", "incoterms"],
    "mercancia": ["mercancia", "descripcion", "description", "goods"],
    "cantidad": ["cantidad", "quantity", "qty"],
    "unidad": ["unidad", "unit", "uom"],
    "referencia": ["referencia", "reference", "invoice no", "invoice number", "numero de factura"],
    "cuenta": ["cuenta", "account", "account number", "iban"],
    "beneficiario": ["beneficiario", "beneficiary", "payee"],
    "proveedor": ["proveedor", "supplier", "seller"],
    "comprador": ["comprador", "buyer", "customer"],
}


def etiqueta_reconocida(texto: str) -> bool:
    """Identifica etiquetas del catálogo de campos, incluso fuera del tipo actual."""
    limpio = normalizar(texto).rstrip(" :=")
    return any(limpio in nombres for nombres in CAMPOS.values())


def relacion_acreditada(campo: str, etiqueta: str, valor: str) -> bool:
    """Acepta evidencia explícita o forma inequívoca mínima de valor, no solo vecindad."""
    if etiqueta_reconocida(valor):
        return False
    if etiqueta.rstrip().endswith((":", "=")):
        return True
    # Regla provisional de evidencia formal, no validación comercial.
    if campo in ("monto", "cantidad"):
        return bool(re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", valor))
    if campo == "moneda":
        return bool(re.fullmatch(r"[A-Z]{3}", valor))
    if campo == "fecha":
        return bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", valor))
    return False


def extraer(lectura: dict, clasificacion: dict, catalogo: dict) -> dict:
    """Extrae candidatos con localizadores; no elige entre valores distintos."""
    if (lectura["archivo"], lectura["sha256"]) != (clasificacion["archivo"], clasificacion["sha256"]):
        raise ValueError("E1/E2 incompatibles")
    registros = []
    segmentos = clasificacion["segmentos"]
    if not segmentos:
        segmentos = [{"segmento": None, "tipo": None, "estado_tipo": "no_clasificado",
                      "bloques": [], "unidad": {}, "limite": "sin_unidad_observada"}]
    for segmento in segmentos:
        tipo = segmento["tipo"]
        campos = catalogo[tipo]["campos"] if tipo in catalogo else list(CAMPOS)
        candidatos = {campo: [] for campo in campos}
        fuentes = lineas(lectura, segmento["bloques"])
        for linea in fuentes:
            contigua = linea.get("relacion") == "adyacencia"
            if contigua:
                etiqueta_original, valor = linea["original"]
                etiqueta = normalizar(etiqueta_original).rstrip(" :=")
                valor = valor.strip()
            else:
                m = re.match(r"^\s*([^:=]{1,80})\s*[:=]\s*(.*?)\s*$", linea["texto"])
                if not m:
                    continue
                etiqueta, valor = normalizar(m[1]), m[2]
            for campo in campos:
                if etiqueta in CAMPOS[campo]:
                    acreditada = not contigua or relacion_acreditada(campo, etiqueta_original, valor)
                    estado = ("ambiguo" if not acreditada else
                              "ausente" if normalizar(valor) in ("no aplica", "n/a", "not applicable")
                              else "ilegible" if normalizar(valor) in ("[ilegible]", "[illegible]")
                              else "no_extraido" if not valor else "presente")
                    candidatos[campo].append({"original": valor, "estado": estado,
                                              "evidencias": linea["evidencias"],
                                              "texto_fuente": linea.get("original", linea["texto"]),
                                              "relacion": "adyacencia" if contigua else "explicita",
                                              "relacion_acreditada": acreditada})
        resultado = {}
        for campo, evidencias in candidatos.items():
            distintos = {(v["estado"], v["original"]) for v in evidencias}
            if len(distintos) > 1:
                estado, original = "ambiguo", None
            elif evidencias:
                estado, original = evidencias[0]["estado"], evidencias[0]["original"]
                if estado == "ambiguo":
                    original = None
            else:
                estado = "ilegible" if not fuentes and lectura["estado"] in ("ilegible", "protegido") else "no_extraido"
                original = None
            resultado[campo] = {"estado": estado, "original": original,
                                "normalizado": original if estado == "presente" else None,
                                "candidatos": evidencias}
        registros.append({"segmento": segmento["segmento"], "unidad": segmento["unidad"],
                          "tipo": tipo, "estado_tipo": segmento["estado_tipo"],
                          "limite": segmento["limite"], "campos": resultado})
    return {"archivo": lectura["archivo"], "sha256": lectura["sha256"],
            "estado_e1": lectura["estado"], "incidencias_e1": lectura["incidencias"],
            "registros": registros, "revision": "pendiente"}


def markdown(resultado: dict) -> str:
    """Presenta campos legibles en texto inerte, sin interpretar enlaces o HTML."""
    import json

    partes = ["# Extracción experimental", ""]
    for registro in resultado["registros"]:
        contenido = json.dumps({"archivo": resultado["archivo"], **registro}, ensure_ascii=False, indent=2)
        cerca = chr(96) * max(3, 1 + max((len(m) for m in re.findall(r"`+", contenido)), default=0))
        partes.extend([cerca, contenido, cerca, ""])
    return "\n".join(partes)
