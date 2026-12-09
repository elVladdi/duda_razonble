# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_contratos.py
# COMPONENTE     : Contratos documentales
# OBJETIVO       : Verificar tipos y consistencia del esquema.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.3.0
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
# 2026-12-07  0.2.0     CHATGPT   Regresiones de restricciones locales del contrato.
# 2026-12-07  0.2.1     CHATGPT   Acreditación explícita de invariantes relacionales y estados de documento.
# 2026-12-07  0.3.0     CHATGPT   FUNC004-01: dominio de ID, versión y compatibilidad histórica.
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


def forma_base(esquema: dict) -> dict:
    """Retira restricciones de dominio conservando la forma y tipos JSON."""
    base = {k: v for k, v in esquema.items()
            if k not in ("pattern", "minLength", "minItems", "uniqueItems")}
    if base.get("type") == "integer":
        base["minimum"] = 0
    if "anyOf" in base:
        base["anyOf"] = [forma_base(x) for x in base["anyOf"]]
    if "items" in base:
        base["items"] = forma_base(base["items"])
    return base


def test_esquema_publicado() -> None:
    """Comprueba igualdad del esquema publicado, tipos y claves requeridas."""
    ruta = Path(__file__).resolve().parents[1] / "schemas/expediente-2.1.0.json"
    assert json.loads(ruta.read_text(encoding="utf-8")) == contratos.ESQUEMA
    for nombre, esquema in contratos.ESQUEMA["$defs"].items():
        anotaciones = get_type_hints(getattr(contratos, nombre))
        assert set(anotaciones) == set(esquema["required"])
        assert {k: regla(v) for k, v in anotaciones.items()} == {
            k: forma_base(v) for k, v in esquema["properties"].items()
        }


def vacio() -> dict:
    """Construye una estructura mínima para una prueba de serialización."""
    return dict(schema_version="2.1.0", expediente_id="EXP-001", dam=None,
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
    campo["fuentes"] = [dict(documento_id="a" * 64, version_id="b" * 64,
                            pagina=None, fragmento=None)]
    with pytest.raises(ValueError):
        contratos.validar_expediente(exp)


@pytest.mark.parametrize("tipo,clave,valor,acepta", [
    ("Localizador", "pagina", 0, False),
    ("Localizador", "pagina", 1, True),
    ("Localizador", "pagina", None, True),
    ("Localizador", "documento_id", "x", False),
    ("Localizador", "version_id", "a" * 64, True),
    ("Localizador", "version_id", "A" * 64, False),
    ("Documento", "sha256", "a" * 64 + "\n", False),
    ("Documento", "motivo", "", False),
    ("Documento", "ruta", "sub/../a.txt", False),
    ("Documento", "ruta", "sub//a.txt", False),
    ("Documento", "ruta", "sub/a.txt", True),
    ("Documento", "ruta", "sub/./a.txt", False),
    ("Expediente", "expediente_id", "EXP-005", True),
    ("Expediente", "expediente_id", "EXP-004", True),
    ("Pago", "importe", "1e3", False),
    ("Pago", "importe", "-1.25", True),
    ("Pago", "importe", None, True),
])
def test_restricciones_locales(tipo: str, clave: str, valor: object, acepta: bool) -> None:
    """Ejercita la misma regla publicada y ejecutada para cada propiedad."""
    regla = contratos.ESQUEMA["$defs"][tipo]["properties"][clave]
    if acepta:
        contratos.validar_estructura(valor, regla)
    else:
        with pytest.raises(ValueError):
            contratos.validar_estructura(valor, regla)


@pytest.mark.parametrize("estado,importe,fuentes,acepta", [
    ("presente", "1.25", True, True),
    ("presente", None, True, False),
    ("presente", "1.25", False, False),
    ("ausente", "1.25", True, False),
    ("no_evaluado", None, False, True),
])
def test_condiciones_pago(estado: str, importe: str | None, fuentes: bool, acepta: bool) -> None:
    """Comprueba condiciones locales independientemente de referencias relacionales."""
    fuente = dict(documento_id="a" * 64, version_id="b" * 64, pagina=1, fragmento=None)
    pago = dict(id="p", estado=estado, importe=importe, moneda=None,
                fuentes=[fuente] if fuentes else [])
    regla = contratos.ESQUEMA["$defs"]["Pago"]
    if acepta:
        contratos.validar_estructura(pago, regla)
    else:
        with pytest.raises(ValueError):
            contratos.validar_estructura(pago, regla)


def test_documento_y_pago_integridad() -> None:
    """Acepta evidencia presente referenciada y rechaza versión o estado incoherente."""
    exp = vacio()
    h = "a" * 64
    doc = dict(id=contratos.identificador("EXP-001", "a.txt"),
               archivo_id=contratos.identificador_archivo("EXP-001", "a.txt"),
               ruta="a.txt", version_id=h, sha256=h, tamano=1, extension=".txt",
               tipo="txt", estado="inventariado", motivo="prueba", fecha_modificacion_ns=None)
    fuente = dict(documento_id=doc["id"], version_id=h, pagina=1, fragmento=None)
    pago = dict(id="p", estado="presente", importe="1.25", moneda=None, fuentes=[fuente])
    exp["documentos"] = [doc]
    exp["pagos"] = [pago]
    assert contratos.validar_expediente(exp) == exp
    fuente["pagina"] = 0
    with pytest.raises(ValueError):
        contratos.validar_expediente(exp)
    fuente["pagina"] = 1
    fuente["version_id"] = "b" * 64
    with pytest.raises(ValueError):
        contratos.validar_expediente(exp)
    fuente["version_id"] = h
    doc["estado"] = "limite"
    with pytest.raises(ValueError):
        contratos.validar_estructura(doc, contratos.ESQUEMA["$defs"]["Documento"])
    doc["estado"] = "inventariado"
    doc["sha256"] = None
    with pytest.raises(ValueError):
        contratos.validar_estructura(doc, contratos.ESQUEMA["$defs"]["Documento"])


@pytest.mark.parametrize("id_exp,acepta", [
    ("CASO-005", True), ("REF_000-2030-000001", True), ("a" * 128, True),
    ("", False), ("a" * 129, False), ("../x", False), ("a/b", False),
    ("a\\b", False), ("a:b", False), ("a\0b", False), ("a\nb", False),
    ("a\n", False), ("a ", False), ("a.", False), ("a~1", False),
    ("CON", False), ("nul", False), ("cOm1", False), ("LPT9", False),
    ("COM10", True), ("CON-A", True),
])
def test_id_generico(id_exp: str, acepta: bool) -> None:
    """El esquema, validador completo y regla CLI comparten dominio de ID."""
    exp = vacio()
    exp["expediente_id"] = id_exp
    regla_id = contratos.ESQUEMA["$defs"]["Expediente"]["properties"]["expediente_id"]
    if acepta:
        contratos.validar_estructura(id_exp, regla_id)
        contratos.validar_id_expediente(id_exp)
        assert contratos.validar_expediente(exp) == exp
    else:
        with pytest.raises(ValueError):
            contratos.validar_estructura(id_exp, regla_id)
        with pytest.raises(ValueError):
            contratos.validar_id_expediente(id_exp)
        with pytest.raises(ValueError):
            contratos.validar_expediente(exp)


def test_compatibilidad_esquema_historico() -> None:
    """Prueba que el único delta contractual es la versión y dominio del ID."""
    import copy

    raiz = Path(__file__).resolve().parents[1] / "schemas"
    viejo = json.loads((raiz / "expediente-2.0.0.json").read_text(encoding="utf-8"))
    nuevo = copy.deepcopy(contratos.ESQUEMA)
    nuevo["$id"] = viejo["$id"]
    prop = nuevo["$defs"]["Expediente"]["properties"]
    prop["schema_version"] = viejo["$defs"]["Expediente"]["properties"]["schema_version"]
    prop["expediente_id"] = viejo["$defs"]["Expediente"]["properties"]["expediente_id"]
    assert nuevo == viejo
    exp = vacio()
    exp["schema_version"] = "2.0.0"
    proyectado = contratos.validar_expediente_anterior(exp, "2.0.0")
    assert proyectado["schema_version"] == contratos.VERSION
    assert exp["schema_version"] == "2.0.0"
    exp["expediente_id"] = "CASO-005"
    with pytest.raises(ValueError):
        contratos.validar_expediente_anterior(exp, "2.0.0")
    with pytest.raises(ValueError):
        contratos.validar_expediente_anterior(exp, "2.1.0")
