# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_mvp02.py
# COMPONENTE     : Pruebas focalizadas MVP
# OBJETIVO       : Verificar reglas, evidencia y flujo de E2–E4.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.0
# TAREA          : MVP-02
# REQUERIMIENTOS : RF-07–08,12–16,47 (parcial)
# EXPERIMENTO    : E2–E4
# ENTRADAS       : Fixtures unitarios mínimos sin documentos reales.
# SALIDAS        : Aserciones de estados, localizadores y seguridad.
# DEPENDENCIAS   : Biblioteca estándar Python y módulos existentes del MVP.
# RESTRICCIONES  : Offline, sin inferencias de negocio ni datos privados en consola.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CHATGPT   Primera alternativa experimental basada en reglas.
# =============================================================================
"""Pruebas focalizadas del bloque 02; no repiten E1 ni procesan expedientes reales."""

import hashlib
import json
import runpy
import tempfile
import unittest
from pathlib import Path

from duda_razonable import clasificacion, extraccion, validacion

CATALOGO = {"factura": {"indicadores": ["factura comercial"],
                        "campos": ["fecha", "monto", "moneda", "proveedor", "incoterm", "cantidad", "unidad"]},
            "pago": {"indicadores": ["comprobante de pago"], "campos": ["monto", "beneficiario"]}}


def lectura_minima(texto: str, estado: str = "leido") -> dict:
    """Devuelve un bloque mínimo con localizador y datos ficticios."""
    return {"archivo": "a.txt", "sha256": "a" * 64, "estado": estado, "incidencias": [],
            "bloques": [{"metodo": "txt", "localizador": {"byte_inicio": 0}, "texto": texto}]}


def comprobar_reglas_y_estados() -> None:
    """Verifica clasificación, evidencia, ambigüedad y ausencia explícita."""
    e1 = lectura_minima("Factura comercial\nMonto: 12,50\nMonto: 13\nFecha: 2030-02-30\nMoneda: usd\nIncoterm: N/A\nProveedor: Ejemplo")
    e2 = clasificacion.clasificar(e1, CATALOGO)
    assert e2["segmentos"][0]["tipo"] == "factura"
    e3 = extraccion.extraer(e1, e2, CATALOGO)
    campos = e3["registros"][0]["campos"]
    assert campos["monto"]["estado"] == "ambiguo"
    assert len(campos["monto"]["candidatos"]) == 2
    assert campos["incoterm"]["estado"] == "ausente"
    assert campos["cantidad"]["estado"] == "no_extraido"
    assert campos["fecha"]["candidatos"][0]["evidencias"][0]["localizador"] == {"byte_inicio": 0}
    e4 = validacion.validar(e3)
    assert e4["registros"][0]["campos"]["moneda"]["normalizado"] == "USD"
    assert e4["registros"][0]["campos"]["fecha"]["normalizado"] is None
    assert e3["registros"][0]["campos"]["moneda"]["normalizado"] == "usd"


def comprobar_segmentos_y_ocr() -> None:
    """Separa páginas y reúne palabras de una línea OCR con sus cajas."""
    e1 = lectura_minima("")
    e1["bloques"] = [
        {"metodo": "pdf_nativo", "localizador": {"pagina": 1}, "texto": "Factura comercial"},
        *[{"metodo": "ocr", "localizador": {"pagina": 1, "caja_pt": [i, 0, i + 1, 1]},
           "orden": [1, 1, 1, i], "texto": palabra} for i, palabra in enumerate(["Monto:", "12,50"], 1)],
        {"metodo": "pdf_nativo", "localizador": {"pagina": 2}, "texto": "Comprobante de pago\nFactura comercial"},
    ]
    e2 = clasificacion.clasificar(e1, CATALOGO)
    assert [s["estado_tipo"] for s in e2["segmentos"]] == ["propuesto", "ambiguo"]
    e3 = extraccion.extraer(e1, e2, CATALOGO)
    campo = e3["registros"][0]["campos"]["monto"]
    assert campo["original"] == "12,50" and len(campo["candidatos"][0]["evidencias"]) == 2
    assert validacion.validar(e3)["registros"][0]["campos"]["monto"]["normalizado"] == "12.50"


def comprobar_ilegible_y_unidades() -> None:
    """No inventa valores sin texto y normaliza únicamente unidades conocidas."""
    e1 = lectura_minima("", "ilegible")
    e1["bloques"] = []
    e3 = extraccion.extraer(e1, clasificacion.clasificar(e1, CATALOGO), CATALOGO)
    assert e3["registros"][0]["campos"]["fecha"]["estado"] == "ilegible"
    e1 = lectura_minima("Factura comercial\nCantidad: 3\nUnidad: kilogramos\nMonto: 1.234")
    e4 = validacion.validar(extraccion.extraer(e1, clasificacion.clasificar(e1, CATALOGO), CATALOGO))
    campos = e4["registros"][0]["campos"]
    assert campos["unidad"]["normalizado"] == "kg"
    assert campos["monto"]["normalizado"] is None


def comprobar_tabla_y_celdas() -> None:
    """Conserva localizadores de pares tabulares y evita usar fórmulas."""
    e1 = lectura_minima("")
    e1["bloques"] = [
        {"metodo": "xlsx_celda", "localizador": {"hoja": "A", "celda": "A1"}, "texto": "Monto"},
        {"metodo": "xlsx_celda", "localizador": {"hoja": "A", "celda": "B1"}, "tipo_celda": "n", "valor_xml": "20"},
        {"metodo": "xlsx_celda", "localizador": {"hoja": "A", "celda": "A2"}, "texto": "Monto: 99", "formula": "1"},
        {"metodo": "pdf_tabla", "localizador": {"pagina": 1, "tabla": 1}, "filas": [["Moneda", "USD"]]},
    ]
    e3 = extraccion.extraer(e1, clasificacion.clasificar(e1, CATALOGO), CATALOGO)
    monto = e3["registros"][0]["campos"]["monto"]
    assert monto["original"] == "20"
    assert len(monto["candidatos"][0]["evidencias"]) == 2
    assert e3["registros"][1]["campos"]["moneda"]["original"] == "USD"


def comprobar_coincidencias_no_fusion() -> None:
    """Propone comparaciones textuales sin unificar entidades ni alterar originales."""
    documentos = []
    for nombre in ("Ejemplo Uno", "ejemplo uno", "Ejemplo Dos"):
        e1 = lectura_minima("Factura comercial\nProveedor: " + nombre)
        documentos.append(validacion.validar(extraccion.extraer(e1, clasificacion.clasificar(e1, CATALOGO), CATALOGO)))
    candidatos = validacion.coincidencias(documentos)
    assert len(candidatos) == 2
    assert any(c["tipo"] == "exacta_textual" for c in candidatos)
    assert all(not c["fusion"] and c["revision"] == "pendiente" for c in candidatos)


def comprobar_flujo(tmp_path: Path) -> None:
    """Conecta JSON E1 mínimo con E2/E3/E4 y rechaza alteración y solapamiento."""
    ejecutar = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experimento.py"))["ejecutar"]
    e1 = tmp_path / "e1"
    e1.mkdir()
    (e1 / "000001.json").write_text(json.dumps(lectura_minima("Factura comercial\nMonto: 2")), encoding="utf-8")
    (e1 / "000001.md").write_text("fixture", encoding="utf-8")
    (e1 / "resumen.json").write_text(json.dumps({"archivos": 1, "por_estado": {"leido": 1}}), encoding="utf-8")
    destino = tmp_path / "salida"
    antes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in e1.iterdir()}
    assert ejecutar({"etapa": "bloque02", "e1": str(e1), "salida": str(destino), "catalogo": CATALOGO}) == 1
    assert (destino / "e3" / "000001.md").is_file()
    assert (destino / "e4" / "coincidencias.json").is_file()
    assert antes == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in e1.iterdir()}
    with unittest.TestCase().assertRaises(ValueError):
        ejecutar({"etapa": "e2", "e1": str(e1), "salida": str(e1 / "interna"), "catalogo": CATALOGO})
    assert not (e1 / "interna").exists()
    p = destino / "e2" / "000001.json"
    p.write_bytes(p.read_bytes() + b" ")
    con = tmp_path / "rechazada"
    with unittest.TestCase().assertRaises(ValueError):
        ejecutar({"etapa": "e3", "e1": str(e1), "e2": str(destino / "e2"), "salida": str(con), "catalogo": CATALOGO})
    assert not con.exists()


class PruebasMVP(unittest.TestCase):
    """Ejecuta también con unittest, sin instalar herramientas de prueba."""

    def test_reglas(self) -> None:
        """Comprueba estados y valores."""
        comprobar_reglas_y_estados()

    def test_ocr(self) -> None:
        """Comprueba localización y segmentación."""
        comprobar_segmentos_y_ocr()

    def test_unidades(self) -> None:
        """Comprueba casos ilegibles y formatos."""
        comprobar_ilegible_y_unidades()

    def test_tablas(self) -> None:
        """Comprueba celdas y fórmulas no interpretadas."""
        comprobar_tabla_y_celdas()

    def test_coincidencias(self) -> None:
        """Comprueba propuestas sin fusión."""
        comprobar_coincidencias_no_fusion()

    def test_flujo(self) -> None:
        """Prueba integración sobre carpeta temporal externa."""
        with tempfile.TemporaryDirectory() as temporal:
            comprobar_flujo(Path(temporal))


if __name__ == "__main__":
    unittest.main()
