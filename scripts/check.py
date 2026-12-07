"""Ejecuta desde la raíz del clon con el Python del entorno de desarrollo."""

import subprocess
import sys

if __name__ == "__main__":
    for command in (["ruff", "check", "."], ["pytest", "-q"]):
        result = subprocess.run([sys.executable, "-m", *command])
        if result.returncode:
            sys.exit(result.returncode)
