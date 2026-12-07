# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : check_documentation.py
# COMPONENTE     : Control de documentación
# OBJETIVO       : Detectar incumplimientos estructurales de encabezados y docstrings.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.0
#
# TAREA          : DEV-001
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Fuentes Python propias y pyproject.toml de la raíz del clon.
# SALIDAS        : Diagnósticos por archivo y código 0 o 1.
# DEPENDENCIAS   : Biblioteca estándar de Python 3.11.
# RESTRICCIONES  : Inspección de solo lectura. La suficiencia del contenido requiere revisión manual.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Creación del verificador de encabezados e inspección mediante AST.
# =============================================================================
"""Revisar desde la raíz con «python scripts/check_documentation.py».

Lee archivos UTF-8 sin importar ni ejecutar los módulos inspeccionados.
Escribe el total de archivos conformes o los diagnósticos y devuelve 0 o 1.
Para extender el alcance, actualizar RAICES, EXCLUIDOS o MUESTRAS y sus pruebas.
Si cambia la plantilla, actualizar CAMPOS y la validación correspondiente.
"""

import ast
import re
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

RAICES = ("src", "scripts", "tests")
# Solo esta carpeta se reserva para muestras Python leídas como datos.
# Los módulos ejecutables de tests/fixtures/ también quedan bajo control.
MUESTRAS = Path("tests/fixtures/no_ejecutables")
EXCLUIDOS = {
    "__pycache__",
    ".venv",
    "venv",
    ".tox",
    ".nox",
    "site-packages",
    "vendor",
    "_vendor",
    "third_party",
    "generated",
    "_generated",
    "build",
    "dist",
}
CAMPOS = (
    "PROYECTO",
    "ARCHIVO",
    "COMPONENTE",
    "OBJETIVO",
    "AUTOR",
    "DESARROLLO",
    "FECHA CREACIÓN",
    "ÚLTIMA REVISIÓN",
    "VERSIÓN",
    "TAREA",
    "REQUERIMIENTOS",
    "EXPERIMENTO",
    "ENTRADAS",
    "SALIDAS",
    "DEPENDENCIAS",
    "RESTRICCIONES",
)
BORDE = "# " + "=" * 77
HISTORIAL = "# HISTORIAL DE MODIFICACIONES"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"


def fecha_valida(valor: str) -> bool:
    """Indica si valor es una fecha de calendario con formato AAAA-MM-DD."""
    try:
        return date.fromisoformat(valor).isoformat() == valor
    except ValueError:
        return False


def revisar_historial(filas: list[str], campos: dict[str, str]) -> list[str]:
    """Contrasta las filas del historial con las fechas y la versión declaradas."""
    if (
        len(filas) < 3
        or filas[0] != "# " + "-" * 77
        or filas[1].split() != ["#", "Fecha", "Versión", "Autor", "Descripción"]
    ):
        return ["falta la tabla del historial o su primera modificación"]

    fechas = []
    versiones = []
    for fila in filas[2:]:
        partes = fila.removeprefix("#").split(maxsplit=3)
        if not fila.startswith("# ") or len(partes) != 4:
            return [f"fila incompleta de historial: {fila}"]
        fecha, version, autor, _descripcion = partes
        if not fecha_valida(fecha) or not re.fullmatch(VERSION, version):
            return [f"fecha o versión inválida en historial: {fecha} {version}"]
        fechas.append(fecha)
        versiones.append(tuple(map(int, version.split("."))))

    errores = []
    if fechas != sorted(fechas) or versiones != sorted(versiones):
        errores.append("historial fuera de orden cronológico o de versión")
    if fechas[0] != campos.get("FECHA CREACIÓN") or fechas[-1] != campos.get(
        "ÚLTIMA REVISIÓN"
    ):
        errores.append("las fechas extremas del historial difieren de las declaradas")
    if (
        version != campos.get("VERSIÓN")
        or autor.casefold() != campos.get("DESARROLLO", "").casefold()
    ):
        errores.append(
            "la última versión o el responsable del historial difieren del encabezado"
        )
    return errores


def revisar_encabezado(texto: str, nombre: str) -> list[str]:
    """Devuelve las infracciones del encabezado inicial para el nombre de archivo dado."""
    lineas = texto.splitlines()
    if nombre.endswith(".py"):
        # Python admite una línea de intérprete y una declaración de codificación.
        if lineas and lineas[0].startswith("#!"):
            lineas = lineas[1:]
        if lineas and re.match(r"^#.*?coding[:=]\s*[-\w.]+", lineas[0]):
            lineas = lineas[1:]
    if not lineas or lineas[0] != BORDE or BORDE not in lineas[1:]:
        return ["falta el encabezado oficial delimitado al inicio"]
    bloque = lineas[1 : lineas.index(BORDE, 1)]
    if HISTORIAL not in bloque:
        return ["falta el historial de modificaciones"]
    errores = []
    if re.search(r"<[^<>\n]+>|AAAA-MM-DD|\b(?:TBD|TODO|FIXME)\b", "\n".join(bloque)):
        errores.append("marcador de plantilla en el encabezado")

    campos = {}
    inicio = bloque.index(HISTORIAL)
    for linea in bloque[:inicio]:
        if linea == "#":
            continue
        clave, separador, valor = linea.removeprefix("# ").partition(":")
        clave = clave.strip()
        if (
            not linea.startswith("# ")
            or not separador
            or clave not in CAMPOS
            or clave in campos
        ):
            errores.append(f"campo desconocido, repetido o malformado: {linea}")
        campos[clave] = valor.strip()

    for campo in CAMPOS:
        if not campos.get(campo):
            errores.append(f"campo obligatorio vacío o ausente: {campo}")
    esperados = {
        "PROYECTO": "Evaluación Documental en Duda Razonable",
        "ARCHIVO": nombre,
        "AUTOR": "Vladmir Molleapasa",
        "DESARROLLO": "CODEX",
    }
    if campos.get("TAREA") == "DEV-001":
        esperados.update(REQUERIMIENTOS="No aplica", EXPERIMENTO="No aplica")
    for clave, esperado in esperados.items():
        if campos.get(clave) != esperado:
            errores.append(f"{clave} debe indicar {esperado}")
    for clave in ("FECHA CREACIÓN", "ÚLTIMA REVISIÓN"):
        if not fecha_valida(campos.get(clave, "")):
            errores.append(f"{clave} debe ser una fecha ISO válida")
    if not re.fullmatch(r"[A-Z]+-[0-9]+[A-Z]?", campos.get("TAREA", "")):
        errores.append("TAREA debe identificar una tarea del proyecto")
    if not re.fullmatch(VERSION, campos.get("VERSIÓN", "")):
        errores.append("VERSIÓN debe tener tres componentes numéricos")
    return errores + revisar_historial(bloque[inicio + 1 :], campos)


def revisar_archivo(ruta: Path) -> list[str]:
    """Lee la ruta y devuelve defectos de lectura, encabezado, sintaxis Python o docstrings."""
    try:
        texto = ruta.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        return [f"lectura fallida: {error}"]
    errores = revisar_encabezado(texto, ruta.name)
    if ruta.suffix != ".py":
        return errores
    try:
        arbol = ast.parse(texto)
    except SyntaxError as error:
        return [*errores, f"línea {error.lineno}: sintaxis inválida ({error.msg})"]
    for nodo in ast.walk(arbol):
        if isinstance(
            nodo, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            if not (ast.get_docstring(nodo) or "").strip():
                errores.append(
                    f"línea {getattr(nodo, 'lineno', 1)}: falta docstring de "
                    f"{getattr(nodo, 'name', 'módulo')}"
                )
    return errores


def archivos_python(carpeta: Path) -> Iterator[Path]:
    """Enumera fuentes propias bajo carpeta; propaga OSError si no puede recorrerla."""
    for ruta in sorted(carpeta.iterdir()):
        if ruta.is_symlink():
            continue
        if ruta.is_dir():
            if (
                ruta != MUESTRAS
                and ruta.name not in EXCLUIDOS
                and not (ruta / "pyvenv.cfg").is_file()
            ):
                yield from archivos_python(ruta)
        elif ruta.suffix == ".py":
            yield ruta


def main() -> int:
    """Revisa el clon actual y devuelve 1 si falla el inventario o algún archivo."""
    archivos = [Path("pyproject.toml")]
    try:
        for carpeta in RAICES:
            archivos.extend(archivos_python(Path(carpeta)))
    except OSError as error:
        print(f"No se pudo enumerar el código: {error}", file=sys.stderr)
        return 1

    conforme = True
    for ruta in archivos:
        for error in revisar_archivo(ruta):
            print(f"{ruta.as_posix()}: {error}", file=sys.stderr)
            conforme = False
    if conforme:
        print(f"Documentación verificada en {len(archivos)} archivos.")
    return 0 if conforme else 1


if __name__ == "__main__":
    sys.exit(main())
