# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_contratos.py
# COMPONENTE     : Contratos documentales
# OBJETIVO       : Verificar tipos y consistencia del esquema.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.1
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
# 2026-12-07  0.1.1     CHATGPT   Consistencia de tipos y referencias.
# =============================================================================
"""Pruebas unitarias de contratos sin expedientes reales."""

import json
from pathlib import Path
from types import UnionType
from typing import Literal, get_args, get_origin, get_type_hints

import pytest

from duda_razonable import contratos


def regla(tipo: object) -> dict:
    """Proyecta cada tipo anotado al subconjunto JSON Schema utilizado."""
    origen = get_origin(tipo)
    args = get_args(tipo)
    if origen is UnionType:
        return {"anyOf": [regla(x) for x in args]}
    if origen is Literal:
        return {"enum": list(args)}
    if origen is list:
        return {"type": "array", "items": regla(args[0])}
    if tipo is str:
        return {"type": "string"}
    if tipo is int:
        return {"type": "integer", "minimum": 0}
    if tipo is type(None):
        return {"type": "null"}
    return {"$ref": "#/$defs/" + tipo.__name__}


def test_esquema_publicado() -> None:
    """Comprueba igualdad del esquema publicado, tipos y claves requeridas."""
    ruta = Path(__file__).resolve().parents[1] / "schemas/expediente-1.0.0.json"
    assert json.loads(ruta.read_text(encoding="utf-8")) == contratos.ESQUEMA
    for nombre, esquema in contratos.ESQUEMA["$defs"].items():
        anotaciones = get_type_hints(getattr(contratos, nombre))
        assert set(anotaciones) == set(esquema["required"])
        assert {k: regla(v) for k, v in anotaciones.items()} == esquema["properties"]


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


def test_referencia_y_estado() -> None:
    """Rechaza fuente inexistente y valores afirmados sin evaluación."""
    exp = vacio()
    campo = dict(id="c", nombre="prueba", estado="no_evaluado", valor=None,
                 unidad=None, moneda=None, fuentes=[])
    exp["campos"] = [campo]
    assert contratos.validar_expediente(exp) == exp
    campo["valor"] = "x"
    with pytest.raises(ValueError):
        contratos.validar_expediente(exp)
    campo["estado"] = "presente"
    campo["fuentes"] = [dict(documento_id="inexistente", version_id="x",
                            pagina=None, fragmento=None)]
    with pytest.raises(ValueError):
        contratos.validar_expediente(exp)
