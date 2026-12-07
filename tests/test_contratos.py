# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_contratos.py
# COMPONENTE     : Contratos documentales
# OBJETIVO       : Verificar tipos y consistencia del esquema.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.0
# TAREA          : DEV-002
# REQUERIMIENTOS : RF-01,12–16,21–26,33,47 (contratos)
# EXPERIMENTO    : No aplica
# ENTRADAS       : Objetos mínimos ficticios.
# SALIDAS        : Aserciones de estructura y referencias.
# DEPENDENCIAS   : Biblioteca estándar Python 3.11; pytest para pruebas.
# RESTRICCIONES  : Sin datos reales ni inferencias de negocio.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CHATGPT   Implementación inicial.
# =============================================================================
"""Pruebas unitarias de contratos sin expedientes reales."""

import json
from pathlib import Path
from typing import get_type_hints

import pytest

from duda_razonable import contratos


def test_esquema_publicado() -> None:
    """Comprueba igualdad del esquema publicado, tipos y claves requeridas."""
    ruta = Path(__file__).resolve().parents[1] / "schemas/expediente-1.0.0.json"
    assert json.loads(ruta.read_text(encoding="utf-8")) == contratos.ESQUEMA
    for nombre, esquema in contratos.ESQUEMA["$defs"].items():
        assert set(get_type_hints(getattr(contratos, nombre))) == set(esquema["required"])


def vacio() -> dict:
    """Construye una estructura mínima para una prueba de serialización."""
    return dict(schema_version="1.0.0", expediente_id="EXP-001", dam=None,
                documentos=[], duplicados=[], campos=[], hallazgos=[], pagos=[])


def test_roundtrip() -> None:
    """Permite DAM nula o provisional, sin requerir datos institucionales."""
    exp = vacio()
    assert contratos.validar_expediente(json.loads(json.dumps(exp))) == exp
    exp["dam"] = {"referencia": None}
    assert contratos.validar_expediente(exp) == exp


@pytest.mark.parametrize("clave,valor", [
    ("schema_version", "2"), ("expediente_id", "../x"), ("dam", {}),
    ("documentos", [None]), ("duplicados", [{"sha256": "x", "documentos": ["x"]}]),
])
def test_invalido(clave: str, valor: object) -> None:
    """Rechaza versión, rutas, tipos y referencias incoherentes."""
    exp = vacio()
    exp[clave] = valor
    with pytest.raises(ValueError):
        contratos.validar_expediente(exp)
