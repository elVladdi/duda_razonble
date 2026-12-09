# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : validacion.py
# COMPONENTE     : Validación documental
# OBJETIVO       : Normalizar sin alterar originales y señalar revisión.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.0
# TAREA          : MVP-02
# REQUERIMIENTOS : RF-14–16 (parcial)
# EXPERIMENTO    : E4
# ENTRADAS       : Registros de E3.
# SALIDAS        : Campos validados, observaciones y coincidencias candidatas.
# DEPENDENCIAS   : Biblioteca estándar Python y módulos existentes del MVP.
# RESTRICCIONES  : Offline, sin inferencias de negocio ni datos privados en consola.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CHATGPT   Primera alternativa experimental basada en reglas.
# =============================================================================
"""Valida formatos observables, no confirma valores comerciales ni concilia pagos."""

import copy
import re
from datetime import date
from difflib import SequenceMatcher

from duda_razonable.clasificacion import normalizar

UNIDADES = {"kg": "kg", "kilogramo": "kg", "kilogramos": "kg", "g": "g",
            "gramo": "g", "gramos": "g", "unidad": "unidad", "unidades": "unidad",
            "unit": "unidad", "units": "unidad", "pcs": "unidad", "m": "m", "cm": "cm"}
ENTIDADES = ("beneficiario", "proveedor", "comprador")
INCOTERMS = set("EXW FCA CPT CIP DAP DPU DDP FAS FOB CFR CIF".split())


def validar(extraccion: dict) -> dict:
    """Normaliza solo formatos inequívocos; toda incidencia conserva el campo fuente."""
    resultado = copy.deepcopy(extraccion)
    for registro in resultado["registros"]:
        observaciones = []
        for nombre, campo in registro["campos"].items():
            if campo["estado"] != "presente":
                if campo["estado"] in ("ambiguo", "ilegible", "no_extraido"):
                    observaciones.append({"campo": nombre, "causa": campo["estado"]})
                continue
            valor = campo["original"]
            limpio = valor.strip()
            nuevo = None
            if nombre == "fecha":
                try:
                    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", limpio):
                        nuevo = date.fromisoformat(limpio).isoformat()
                except ValueError:
                    observaciones.append({"campo": nombre, "causa": "fecha_invalida"})
            elif nombre in ("monto", "cantidad"):
                # Tres cifras tras separador pueden representar miles; no se decide.
                if re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]{1,2})?", limpio):
                    nuevo = limpio.replace(",", ".")
            elif nombre == "moneda":
                if re.fullmatch(r"[A-Za-z]{3}", limpio):
                    nuevo = limpio.upper()
            elif nombre == "incoterm":
                if limpio.upper() in INCOTERMS:
                    nuevo = limpio.upper()
            elif nombre == "unidad":
                nuevo = UNIDADES.get(normalizar(limpio))
            elif nombre in ENTIDADES:
                nuevo = " ".join(limpio.casefold().split())
            else:
                nuevo = limpio
            campo["normalizado"] = nuevo
            if nuevo is None:
                observaciones.append({"campo": nombre, "causa": "formato_no_normalizado"})
        campos = registro["campos"]
        for valor, unidad in (("monto", "moneda"), ("cantidad", "unidad")):
            if valor in campos and unidad in campos and campos[valor]["estado"] == "presente" and campos[unidad]["estado"] != "presente":
                observaciones.append({"campo": valor, "relacion": unidad, "causa": "contexto_no_acreditado"})
        registro["observaciones"] = observaciones
        registro["estado_validacion"] = "parcial" if observaciones or registro["estado_tipo"] != "propuesto" or resultado["estado_e1"] != "leido" else "pendiente_revision"
    return resultado


def coincidencias(documentos: list[dict]) -> list[dict]:
    """Compara entidades de igual rol: exactitud o similitud, nunca fusión ni umbral."""
    grupos = {}
    for documento in documentos:
        for registro in documento["registros"]:
            for rol in ENTIDADES:
                campo = registro["campos"].get(rol)
                if campo and campo["normalizado"]:
                    grupos.setdefault(rol, []).append({"archivo": documento["archivo"], "sha256": documento["sha256"],
                        "segmento": registro["segmento"], "campo": rol, "original": campo["original"],
                        "normalizado": campo["normalizado"], "evidencia": campo["candidatos"]})
    candidatos = []
    for registros in grupos.values():
        # Comparar vecinos en orden de nombre limita el volumen; no es búsqueda exhaustiva.
        registros.sort(key=lambda r: r["normalizado"])
        for a, b in zip(registros, registros[1:]):
            x, y = a["normalizado"], b["normalizado"]
            candidatos.append({"a": a, "b": b, "similitud": SequenceMatcher(None, x, y).ratio(),
                               "tipo": "exacta_textual" if x == y else "posible",
                               "revision": "pendiente", "fusion": False})
    return candidatos
