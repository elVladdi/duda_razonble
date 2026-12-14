# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : check_documentation.py
# COMPONENTE     : Control de documentación
# OBJETIVO       : Detectar incumplimientos estructurales de encabezados y docstrings.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-14
# VERSIÓN        : 0.2.6
#
# TAREA          : VLM-004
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
# 2026-12-07  0.2.0     CODEX     Continuaciones descriptivas y responsables autorizados por tarea.
# 2026-12-07  0.2.1     CODEX     Registro de la asignación autorizada para DEV-001A.
# 2026-12-07  0.2.2     CHATGPT   Registro de asignaciones DEV-002/003/004.
# 2026-12-09  0.2.3     CODEX     Registrar la reasignación de FUNC004-02 a CODEX.
# 2026-12-14  0.2.4     CHATGPT   Registro de asignación autorizada VLM-003.
# 2026-12-14  0.2.5     CHATGPT   Registro de asignación autorizada VLM-003A.
# 2026-12-14  0.2.6     CHATGPT   Registro de asignación autorizada VLM-004.
# =============================================================================
"""Revisar desde la raíz con «python scripts/check_documentation.py».

Lee archivos UTF-8 sin importar ni ejecutar los módulos inspeccionados.
Escribe el total de archivos conformes o los diagnósticos y devuelve 0 o 1.
Para extender el alcance, actualizar RAICES, EXCLUIDOS o MUESTRAS y sus pruebas.
Si cambia la plantilla, actualizar CAMPOS y la validación correspondiente.

Un campo de CAMPOS_MULTILINEA admite comentarios consecutivos con dos o más
espacios ASCII tras «#» y texto sin clave. Se quitan los espacios exteriores
y se unen los fragmentos con un espacio. «#» termina el campo. Los dos puntos
se reservan para declarar campos; pueden usarse en el valor de la primera línea.
Se reservan también las etiquetas en mayúsculas, los bordes y las filas del historial.

Coordinación registra cada asignación en DESARROLLADORES_POR_TAREA mediante un
cambio versionado y revisado. Una tarea sin registro carece de autorizados.
El identificador de DESARROLLO es exacto y sin espacios. La revisión manual
contrasta la identidad declarada con la asignación y los cambios realizados.
"""

import ast
import re
import sys
from collections.abc import Iterator, Mapping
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
CAMPOS_MULTILINEA = {"OBJETIVO", "ENTRADAS", "SALIDAS", "DEPENDENCIAS", "RESTRICCIONES"}
DESARROLLADORES_POR_TAREA = {
    "DEV-001": frozenset({"CODEX"}),
    "DEV-001A": frozenset({"CODEX"}),
    "DEV-002": frozenset({"CHATGPT"}),
    "DEV-003": frozenset({"CHATGPT"}),
    "DEV-004": frozenset({"CHATGPT", "CODEX"}),
    "VLM-003": frozenset({"CHATGPT"}),
    "VLM-003A": frozenset({"CHATGPT"}),
    "VLM-004": frozenset({"CHATGPT"}),
}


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


def es_texto_de_continuacion(fragmento: str) -> bool:
    """Distingue la prosa de una etiqueta, un separador o una fila de historial."""
    if not fragmento or fragmento[0].isspace() or fragmento.isupper():
        return False
    if any(re.match(rf"{campo}\b", fragmento) for campo in CAMPOS):
        return False
    return not re.match(
        r"[=#]|-{2,}|\d{4}-\d{2}-\d{2}\b|HISTORIAL\b|Fecha\s+Versión\b|"
        r"[A-ZÁÉÍÓÚÜÑ_0-9 ]+\s*=|[A-ZÁÉÍÓÚÜÑ0-9]+_[A-ZÁÉÍÓÚÜÑ_0-9]+\b",
        fragmento,
    )


def leer_campos(lineas: list[str]) -> tuple[dict[str, str], list[str]]:
    """Devuelve los campos anteriores al historial y sus errores de estructura."""
    campos = {}
    errores = []
    campo_anterior = ""
    for linea in lineas:
        if linea == "#":
            campo_anterior = ""
            continue
        contenido = linea.removeprefix("# ")
        clave, separador, valor = contenido.partition(":")
        clave = clave.strip()
        if (
            separador
            and linea.startswith("# ")
            and clave in CAMPOS
            and clave not in campos
        ):
            campos[clave] = valor.strip()
            campo_anterior = clave
            continue

        if not separador and linea.startswith("#  "):
            fragmento = contenido.lstrip(" ").rstrip()
            if campo_anterior in CAMPOS_MULTILINEA and es_texto_de_continuacion(
                fragmento
            ):
                campos[campo_anterior] = (
                    campos[campo_anterior] + " " + fragmento
                ).strip()
                continue
            errores.append(f"continuación huérfana o ambigua: {linea}")
        else:
            errores.append(f"campo desconocido, repetido o malformado: {linea}")
        campo_anterior = ""
    return campos, errores


def revisar_encabezado(
    texto: str,
    nombre: str,
    *,
    politica: Mapping[str, frozenset[str]] = DESARROLLADORES_POR_TAREA,
) -> list[str]:
    """Devuelve los defectos del encabezado de nombre usando la política por tarea.

    La CLI usa el registro del módulo. Las pruebas pueden proporcionar una
    asignación sintética para comprobar la relación entre tarea y responsable.
    """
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
    inicio = bloque.index(HISTORIAL)
    campos, errores = leer_campos(bloque[:inicio])
    # El historial se revisa en crudo; un marcador descriptivo puede ocupar dos líneas.
    contenido = "\n".join([*bloque, *campos.values()])
    if re.search(r"<[^<>\n]+>|AAAA-MM-DD|\b(?:TBD|TODO|FIXME)\b", contenido):
        errores.append("marcador de plantilla en el encabezado")

    for campo in CAMPOS:
        if not campos.get(campo):
            errores.append(f"campo obligatorio vacío o ausente: {campo}")
    esperados = {
        "PROYECTO": "Evaluación Documental en Duda Razonable",
        "ARCHIVO": nombre,
        "AUTOR": "Vladmir Molleapasa",
    }
    tarea = campos.get("TAREA", "")
    if campos.get("DESARROLLO") not in politica.get(tarea, frozenset()):
        errores.append(f"DESARROLLO no autorizado para la tarea {tarea}")
    if tarea == "DEV-001":
        esperados.update(REQUERIMIENTOS="No aplica", EXPERIMENTO="No aplica")
    for clave, esperado in esperados.items():
        if campos.get(clave) != esperado:
            errores.append(f"{clave} debe indicar {esperado}")
    for clave in ("FECHA CREACIÓN", "ÚLTIMA REVISIÓN"):
        if not fecha_valida(campos.get(clave, "")):
            errores.append(f"{clave} debe ser una fecha ISO válida")
    if not re.fullmatch(r"[A-Z]+-[0-9]+[A-Z]?", tarea):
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
