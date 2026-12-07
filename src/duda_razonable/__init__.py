# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : __init__.py
# COMPONENTE     : Paquete base
# OBJETIVO       : Exponer la versión de la distribución instalada.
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
# ENTRADAS       : Metadatos instalados de duda-razonable.
# SALIDAS        : Atributo público __version__.
# DEPENDENCIAS   : Biblioteca estándar de Python 3.11.
# RESTRICCIONES  : La distribución debe estar instalada en el entorno activo.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Publicación de la versión del paquete desde sus metadatos.
# 2026-12-07  0.1.1     CODEX     Documentación del requisito de instalación y de la excepción.
# =============================================================================
"""Expone la versión de la distribución instalada de duda-razonable.

La importación consulta sus metadatos en el entorno activo. Si faltan,
importlib.metadata.version propaga PackageNotFoundError.
"""

from importlib.metadata import version

__version__ = version("duda-razonable")
