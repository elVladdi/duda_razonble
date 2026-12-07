# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_paquete.py
# COMPONENTE     : Prueba de instalación
# OBJETIVO       : Comprobar la importación del paquete y su versión inicial.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.1
#
# TAREA          : DEV-001
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Distribución instalada en el entorno de pruebas.
# SALIDAS        : Aserción de igualdad de las tres versiones.
# DEPENDENCIAS   : pytest, importlib.metadata y duda_razonable.
# RESTRICCIONES  : La expectativa corresponde a la publicación 0.1.0.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Creación de la prueba de importación y versión.
# 2026-12-07  0.1.1     CODEX     Delimitación del alcance y anotación del retorno de la prueba.
# =============================================================================
"""Comprueba que la instalación expone la versión pública del paquete."""

from importlib.metadata import version

import duda_razonable


def test_importacion_y_version() -> None:
    """Comprueba la versión pública y la instalada, sin evaluar funciones de negocio."""
    assert duda_razonable.__version__ == version("duda-razonable") == "0.1.0"
