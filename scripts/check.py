# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : check.py
# COMPONENTE     : Control local de calidad
# OBJETIVO       : Ejecutar en orden los controles de lint, pruebas y documentación.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.2.0
#
# TAREA          : DEV-001
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Clon actual y entorno de desarrollo sincronizado.
# SALIDAS        : Salida de los controles y código del primero que falle, o cero.
# DEPENDENCIAS   : Python 3.11, Ruff, pytest y scripts/check_documentation.py.
# RESTRICCIONES  : Ejecutar desde la raíz del clon con el intérprete del entorno.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Creación del comando que ejecuta Ruff y pytest.
# 2026-12-07  0.2.0     CODEX     Incorporación del control documental después de las pruebas.
# =============================================================================
"""Ejecutar desde la raíz del clon con «uv run --locked python scripts/check.py».

Con el entorno sincronizado, lanza Ruff, pytest y el control documental, en
ese orden. Los procesos heredan el directorio y las salidas de la terminal.
Ruff y pytest pueden crear cachés locales. El control documental solo lee.
"""

import subprocess
import sys


def main() -> int:
    """Devuelve el primer código de fallo o cero si pasan los tres controles."""
    comandos = (
        ["-m", "ruff", "check", "."],
        ["-m", "pytest", "-q"],
        ["scripts/check_documentation.py"],
    )
    for comando in comandos:
        resultado = subprocess.run([sys.executable, *comando])
        if resultado.returncode:
            return resultado.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
