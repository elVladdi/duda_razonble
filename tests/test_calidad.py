# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_calidad.py
# COMPONENTE     : Pruebas del control local de calidad
# OBJETIVO       : Verificar el control documental y la propagación de fallos entre procesos.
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
# ENTRADAS       : Archivos temporales sintéticos, plantilla oficial y códigos de retorno simulados.
# SALIDAS        : Aserciones de contenido, diagnóstico, orden, retorno y ausencia de escrituras.
# DEPENDENCIAS   : pytest y biblioteca estándar de Python 3.11.
# RESTRICCIONES  : Los controles de flujo usan dobles. La ejecución real se comprueba aparte.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Creación de las pruebas de documentación, orden y cortocircuito.
# 2026-12-07  0.2.0     CODEX     Casos de campos multilínea y asignaciones sintéticas por tarea.
# =============================================================================
"""Pruebas del verificador con fuentes temporales y del comando de calidad con dobles."""

import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

RAIZ = Path(__file__).resolve().parents[1]
VERIFICADOR = RAIZ / "scripts" / "check_documentation.py"


def ejemplo(nombre: str) -> str:
    """Rellena la plantilla oficial con metadatos sintéticos para el archivo indicado."""
    texto = (RAIZ / "templates" / "header_python.txt").read_text(encoding="utf-8")
    datos = {
        "<nombre del archivo>": nombre,
        "<componente>": "Pruebas",
        "<objetivo>": "Probar el verificador.",
        "<ID>": "DEV-001",
        "<RF o No aplica>": "No aplica",
        "<E o No aplica>": "No aplica",
        "<entradas>": "Texto de prueba.",
        "<salidas>": "Una constante.",
        "<dependencias>": "Python 3.11.",
        "<restricciones>": "Muestra temporal.",
        "AAAA-MM-DD": "2026-01-01",
    }
    for marcador, valor in datos.items():
        texto = texto.replace(marcador, valor)
    return texto


def test_control_acepta_fuentes_y_respeta_exclusiones(tmp_path: Path) -> None:
    """Un clon sintético con script, TOML y datos excluidos pasa sin escribir archivos."""
    for carpeta in ("src", "scripts", "tests"):
        (tmp_path / carpeta).mkdir()
    (tmp_path / "pyproject.toml").write_text(
        ejemplo("pyproject.toml"), encoding="utf-8"
    )
    ruta = tmp_path / "scripts" / "ejemplo.py"
    ruta.write_text(
        "#!/usr/bin/env python\n# coding: utf-8\n"
        + ejemplo(ruta.name)
        + '\n"""Módulo de prueba."""\nclass Ejemplo:\n    """Una clase."""\n'
        + '    async def metodo(self):\n        """Un método."""\n',
        encoding="utf-8",
    )
    for carpeta in (
        "fixtures/no_ejecutables",
        "third_party",
        "generated",
        "venv",
        "entorno_personal",
    ):
        excluida = tmp_path / "tests" / carpeta
        excluida.mkdir(parents=True)
        (excluida / "muestra.py").write_text("texto inválido", encoding="utf-8")
    (tmp_path / "tests" / "entorno_personal" / "pyvenv.cfg").touch()
    (tmp_path / "tests" / "fixtures" / "conftest.py").write_text(
        ejemplo("conftest.py") + '\n"""Fixtures ejecutables."""\n', encoding="utf-8"
    )

    def instantanea() -> dict[Path, bytes]:
        """Devuelve los nombres y bytes de todos los archivos bajo el clon temporal."""
        return {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    antes = instantanea()
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", VERIFICADOR],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
    )
    assert resultado.returncode == 0, resultado.stderr
    assert "3 archivos" in resultado.stdout
    assert instantanea() == antes


@pytest.mark.parametrize(
    ("original", "reemplazo", "diagnostico"),
    [
        ("# OBJETIVO       : Probar el verificador.", "#", "OBJETIVO"),
        ("muestra.py", "otro.py", "ARCHIVO"),
        ("Vladmir Molleapasa", "Otro autor", "AUTOR"),
        ("DESARROLLO     : CODEX", "DESARROLLO     : Otro", "DESARROLLO"),
        ("Texto de prueba.", "<entradas>", "marcador de plantilla"),
        ("FECHA CREACIÓN : 2026-01-01", "FECHA CREACIÓN : 2026-02-30", "fecha ISO"),
        ("# HISTORIAL DE MODIFICACIONES", "#", "falta el historial"),
        ("0.1.0     Codex", "0.2.0     Codex", "última versión"),
        (
            "# 2026-01-01  0.1.0     Codex     Creación inicial del componente.",
            "# 2026-01-01",
            "fila incompleta",
        ),
        (
            "# 2026-01-01  0.1.0     Codex",
            "# 2026-01-02  0.1.0     CODEX     Edición.\n# 2026-01-01  0.1.0     Codex",
            "orden cronológico",
        ),
        ("REQUERIMIENTOS : No aplica", "REQUERIMIENTOS : RF-01", "REQUERIMIENTOS"),
    ],
)
def test_rechaza_encabezado_malformado(
    tmp_path: Path, original: str, reemplazo: str, diagnostico: str
) -> None:
    """Aplica una alteración al encabezado y exige el diagnóstico correspondiente."""
    ruta = tmp_path / "muestra.py"
    valido = ejemplo(ruta.name)
    assert original in valido
    ruta.write_text(
        valido.replace(original, reemplazo) + '\n"""Muestra."""\n', encoding="utf-8"
    )
    revisar_archivo = runpy.run_path(str(VERIFICADOR))["revisar_archivo"]
    errores = revisar_archivo(ruta)
    assert any(diagnostico in error for error in errores)


@pytest.mark.parametrize(
    "campo", ["OBJETIVO", "ENTRADAS", "SALIDAS", "DEPENDENCIAS", "RESTRICCIONES"]
)
def test_acepta_continuaciones_descriptivas(campo: str) -> None:
    """Comprueba el encabezado completo y la unión de fragmentos del campo indicado."""
    control = runpy.run_path(str(VERIFICADOR))
    texto = ejemplo("muestra.py")
    linea = next(
        fila for fila in texto.splitlines() if fila.startswith("# " + campo + " ")
    )
    fragmentos = [
        linea + "  ",
        "#                  Continuación indentada del campo anterior.  ",
        "#  PDF y texto.",
    ]
    cabecera = texto.replace(linea, "\n".join(fragmentos))
    assert control["revisar_encabezado"](cabecera, "muestra.py") == []
    valor = linea.partition(":")[2].strip()
    campos, errores = control["leer_campos"](fragmentos)
    assert errores == []
    assert campos == {
        campo: f"{valor} Continuación indentada del campo anterior. PDF y texto."
    }


@pytest.mark.parametrize(
    ("despues_de", "linea", "diagnostico"),
    [
        ("Texto de prueba.", "#\n#  Sin campo previo.", "huérfana"),
        ("Texto de prueba.", "# Faltó la sangría.", "malformado"),
        ("Texto de prueba.", "#  \tTexto con sangría ambigua.", "ambigua"),
        ("Texto de prueba.", "#   ENTRADAS: Repetido.", "repetido"),
        ("Texto de prueba.", "#   CAMPO_NUEVO: Inválido.", "desconocido"),
        ("Texto de prueba.", "#   SALIDAS sin separador", "ambigua"),
        ("Texto de prueba.", "#   CAMPO_NUEVO = valor", "ambigua"),
        ("Texto de prueba.", "#   HISTORIAL DE MODIFICACIONES", "ambigua"),
        ("Texto de prueba.", "#   ====================", "ambigua"),
        ("Texto de prueba.", "#   2026-01-01  0.1.0  Codex  Fila.", "ambigua"),
        ("Texto de prueba.", "#   Incluir <entradas>.", "marcador de plantilla"),
        (
            "Texto de prueba.",
            "#   Incluir <parte del\n#   marcador>.",
            "marcador de plantilla",
        ),
        ("Vladmir Molleapasa", "#  Segundo nombre.", "huérfana"),
        ("DESARROLLO     : CODEX", "#  Otro identificador.", "huérfana"),
        ("FECHA CREACIÓN : 2026-01-01", "#  Otra fecha.", "huérfana"),
        ("VERSIÓN        : 0.1.0", "#  Otra versión.", "huérfana"),
        ("TAREA          : DEV-001", "#  Otra tarea.", "huérfana"),
    ],
)
def test_rechaza_continuaciones_invalidas(
    despues_de: str, linea: str, diagnostico: str
) -> None:
    """Inserta una línea en el encabezado y comprueba el motivo de su rechazo."""
    texto = ejemplo("muestra.py")
    assert despues_de in texto
    cabecera = texto.replace(despues_de, despues_de + "\n" + linea, 1)
    revisar = runpy.run_path(str(VERIFICADOR))["revisar_encabezado"]
    assert any(diagnostico in error for error in revisar(cabecera, "muestra.py"))


@pytest.mark.parametrize(
    ("tarea", "desarrollo", "historial", "autor", "diagnostico"),
    [
        ("ENSAYO-001", "AGENTE_PRUEBA", "AGENTE_PRUEBA", "Vladmir Molleapasa", ""),
        ("ENSAYO-001", "OTRO", "OTRO", "Vladmir Molleapasa", "no autorizado"),
        ("ENSAYO-001", "", "AGENTE_PRUEBA", "Vladmir Molleapasa", "no autorizado"),
        (
            "ENSAYO-001",
            "AGENTE_PRUEBA",
            "CODEX",
            "Vladmir Molleapasa",
            "responsable del historial",
        ),
        (
            "ENSAYO-001",
            "AGENTE_PRUEBA",
            "AGENTE_PRUEBA",
            "Autor sintético",
            "AUTOR debe indicar",
        ),
        (
            "ENSAYO-002",
            "AGENTE_PRUEBA",
            "AGENTE_PRUEBA",
            "Vladmir Molleapasa",
            "no autorizado",
        ),
    ],
)
def test_politica_inyectada_por_tarea(
    tarea: str,
    desarrollo: str,
    historial: str,
    autor: str,
    diagnostico: str,
) -> None:
    """Ensaya la asignación sintética, su alcance, el autor fijo y la última fila."""
    cabecera = (
        ejemplo("muestra.py")
        .replace("DEV-001", tarea)
        .replace("CODEX", desarrollo)
        .replace("Codex", historial)
        .replace("Vladmir Molleapasa", autor)
    )
    revisar = runpy.run_path(str(VERIFICADOR))["revisar_encabezado"]
    errores = revisar(
        cabecera, "muestra.py", politica={"ENSAYO-001": frozenset({"AGENTE_PRUEBA"})}
    )
    if diagnostico:
        assert any(diagnostico in error for error in errores)
    else:
        assert errores == []
        assert any(
            "no autorizado" in error for error in revisar(cabecera, "muestra.py")
        )


def test_dev_001_rechaza_otro_desarrollador_aunque_coincida_el_historial() -> None:
    """Comprueba con el registro operativo que el historial por sí solo no autoriza."""
    cabecera = (
        ejemplo("muestra.py")
        .replace("CODEX", "AGENTE_PRUEBA")
        .replace("Codex", "AGENTE_PRUEBA")
    )
    revisar = runpy.run_path(str(VERIFICADOR))["revisar_encabezado"]
    assert revisar(cabecera, "muestra.py") == [
        "DESARROLLO no autorizado para la tarea DEV-001"
    ]


def test_control_informa_omisiones_sin_editar(tmp_path: Path) -> None:
    """La CLI informa ruta, encabezado y docstrings ausentes sin ejecutar la muestra."""
    for carpeta in ("src", "scripts", "tests"):
        (tmp_path / carpeta).mkdir()
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    ruta = tmp_path / "src" / "muestra.py"
    fuente = (
        "class Ejemplo:\n    def metodo(self):\n        pass\n"
        "async def tarea():\n    pass\nraise RuntimeError('No ejecutar')\n"
    )
    ruta.write_text(fuente, encoding="utf-8")
    antes = ruta.read_bytes()
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", VERIFICADOR],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
    )
    assert resultado.returncode == 1
    assert "pyproject.toml: falta el encabezado" in resultado.stderr
    assert "src/muestra.py: falta el encabezado" in resultado.stderr
    for nombre in ("módulo", "Ejemplo", "metodo", "tarea"):
        assert f"falta docstring de {nombre}" in resultado.stderr
    assert ruta.read_bytes() == antes


@pytest.mark.parametrize(
    ("codigos", "esperado"),
    [
        ([7], 7),
        ([0, 5], 5),
        ([0, 0, 9], 9),
        ([0, 0, 0], 0),
    ],
)
def test_orden_y_codigo_del_control(codigos: list[int], esperado: int) -> None:
    """Comprueba con dobles qué procesos se lanzan y qué código recibe el usuario."""
    comandos = [
        [sys.executable, "-m", "ruff", "check", "."],
        [sys.executable, "-m", "pytest", "-q"],
        [sys.executable, "scripts/check_documentation.py"],
    ]
    respuestas = [subprocess.CompletedProcess([], codigo) for codigo in codigos]
    with patch("subprocess.run", side_effect=respuestas) as ejecutar:
        with pytest.raises(SystemExit) as salida:
            runpy.run_path(str(RAIZ / "scripts" / "check.py"), run_name="__main__")
    assert salida.value.code == esperado
    assert [llamada.args[0] for llamada in ejecutar.call_args_list] == comandos[
        : len(codigos)
    ]
