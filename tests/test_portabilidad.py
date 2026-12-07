# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_portabilidad.py
# COMPONENTE     : Pruebas de portabilidad
# OBJETIVO       : Verificar límites de publicación, asignación documental y rechazo previo a instalar.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.0
#
# TAREA          : DEV-001A
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Archivos y manifiestos ficticios creados en directorios temporales.
# SALIDAS        : Aserciones sobre campos públicos, hashes, diagnósticos y ausencia de instalación.
# DEPENDENCIAS   : pytest, biblioteca estándar y Windows PowerShell para el instalador.
# RESTRICCIONES  : Pruebas sin red. La restauración completa se ejecuta además con artefactos oficiales.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Casos de privacidad, integridad, asignación y selección de wheels.
# =============================================================================
"""Casos pequeños de DEV-001A; no descargan distribuciones ni requieren equipos físicos."""

import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_asignacion_documental() -> None:
    """La política operativa registra la tarea nueva y conserva la anterior."""
    politica = runpy.run_path(str(SCRIPTS / "check_documentation.py"))[
        "DESARROLLADORES_POR_TAREA"
    ]
    for tarea in ("DEV-001", "DEV-001A"):
        assert politica[tarea] == {"CODEX"}


def test_separacion_diagnostico(tmp_path: Path) -> None:
    """Una capacidad desconocida y las declaraciones del operador quedan en privado."""
    modulo = runpy.run_path(str(SCRIPTS / "diagnostico.py"))
    raiz = tmp_path / "ubicacion-privada"
    raiz.mkdir()
    with patch.dict(
        modulo["informes"].__globals__, hardware=lambda: {"gpu": "desconocido"}
    ):
        minimo, detalle = modulo["informes"](raiz, "restringida", "desconocido")
    assert set(minimo) == {"sistema", "arquitectura", "python"}
    assert detalle["raiz"] == str(raiz) and detalle["hardware"]["gpu"] == "desconocido"
    assert detalle["red_declarada"] == "restringida"
    assert list(raiz.iterdir()) == []


def test_rueda_incompatible() -> None:
    """Una distribución sin wheel para la plataforma detiene la preparación."""
    ruedas = runpy.run_path(str(SCRIPTS / "preparar_bundle.py"))["ruedas_fijadas"]
    with pytest.raises(ValueError, match="Falta wheel compatible"):
        ruedas({"package": [dict(name="ejemplo", source={}, wheels=[])]})


@pytest.mark.skipif(
    sys.platform != "win32", reason="El instalador inicial requiere Windows"
)
@pytest.mark.parametrize(
    ("alteracion", "mensaje"),
    [
        ("falta", "Falta el artefacto"),
        ("corrupcion", "SHA-256 incorrecto"),
        ("manifiesto", "SHA-256 incorrecto"),
        ("extra", "ajenos al manifiesto"),
    ],
)
def test_instalador_rechaza_antes_de_extraer(
    tmp_path: Path, alteracion: str, mensaje: str
) -> None:
    """Invoca el instalador real y exige que el destino aún no exista tras el fallo."""
    bundle = tmp_path / "bundle"
    destino = tmp_path / "instalacion"
    bundle.mkdir()
    codigo = bundle / "codigo.zip"
    contenido = b"contenido de prueba"
    item = dict(archivo=codigo.name, sha256=hashlib.sha256(contenido).hexdigest())
    manifiesto = bundle / "manifiesto.json"
    manifiesto.write_text(
        json.dumps(
            dict(formato=1, plataforma="win_amd64", abi="cp311", artefactos=[item])
        ),
        encoding="utf-8",
    )
    huella = hashlib.sha256(manifiesto.read_bytes()).hexdigest()
    if alteracion != "falta":
        codigo.write_bytes(b"alterado" if alteracion == "corrupcion" else contenido)
    if alteracion == "manifiesto":
        manifiesto.write_bytes(b"{}")
    if alteracion == "extra":
        (bundle / "ajeno.whl").touch()
    p = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-File",
            SCRIPTS / "entorno.ps1",
            "-Modo",
            "Offline",
            "-Bundle",
            bundle,
            "-Destino",
            destino,
            "-HashManifiesto",
            huella,
        ],
        capture_output=True,
    )
    assert p.returncode != 0 and mensaje.encode("ascii") in p.stderr
    assert not destino.exists()
