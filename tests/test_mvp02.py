# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_mvp02.py
# COMPONENTE     : Pruebas focalizadas MVP
# OBJETIVO       : Verificar reglas, evidencia y flujo de E2–E4.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.2.2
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
# 2026-12-12  0.2.0     CHATGPT   Pruebas focalizadas de lote y procedencia.
# 2026-12-12  0.2.1     CHATGPT   Compatibilidad del adaptador de prueba con progreso.
# 2026-12-12  0.2.2     CHATGPT   Corridas masivas con nombres originales.
# =============================================================================
"""Pruebas focalizadas del bloque 02; no repiten E1 ni procesan expedientes reales."""

import hashlib
import io
import json
import runpy
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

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
    etapa02 = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experimento.py"))["etapa02"]
    e1 = tmp_path / "e1"
    e1.mkdir()
    (e1 / "000001.json").write_text(json.dumps(lectura_minima("Factura comercial\nMonto: 2")), encoding="utf-8")
    (e1 / "000001.md").write_text("fixture", encoding="utf-8")
    (e1 / "resumen.json").write_text(json.dumps({"archivos": 1, "por_estado": {"leido": 1}}), encoding="utf-8")
    destino = tmp_path / "salida"
    antes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in e1.iterdir()}
    destino.mkdir()
    assert etapa02("e2", {"e1": e1}, destino / "e2", CATALOGO) == 0
    assert etapa02("e3", {"e1": e1, "e2": destino / "e2"}, destino / "e3", CATALOGO) == 1
    assert etapa02("e4", {"e3": destino / "e3"}, destino / "e4", {}) == 1
    assert (destino / "e3" / "000001.md").is_file()
    assert (destino / "e4" / "coincidencias.json").is_file()
    assert antes == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in e1.iterdir()}
    with unittest.TestCase().assertRaises(ValueError):
        etapa02("e2", {"e1": e1}, e1 / "interna", CATALOGO)
    assert not (e1 / "interna").exists()
    p = destino / "e2" / "000001.json"
    p.write_bytes(p.read_bytes() + b" ")
    con = tmp_path / "rechazada"
    with unittest.TestCase().assertRaises(ValueError):
        etapa02("e3", {"e1": e1, "e2": destino / "e2"}, con, CATALOGO)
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


class PruebasCorreccion01(unittest.TestCase):
    """Solo el delta masivo; E1 se usa como motor existente, sin repetir sus pruebas."""

    def setUp(self) -> None:
        """Crea dos carpetas mínimas y configuración de cola reutilizable."""
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name).resolve()
        self.procesados = self.raiz / "cola" / "Procesados"
        self.resultados = self.raiz / "resultados"
        self.procesados.mkdir(parents=True)
        self.resultados.mkdir()
        self.nombres = ["Caso con espacios", "Caso-B"]
        for n, nombre in enumerate(self.nombres, 1):
            sub = self.procesados / nombre / "sub"
            sub.mkdir(parents=True)
            (sub / "a.txt").write_text(f"Factura comercial\nMonto: {n}\nMoneda: USD", encoding="utf-8")
        self.modulo = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experimento.py"))
        self.config = {"entrada": str(self.procesados.parent), "resultados": str(self.resultados),
                       "catalogo": CATALOGO}
        self.base = self.resultados / "MVP" / "expedientes"

    def lote(self, etapa: str) -> dict:
        """Ejecuta el lote y comprueba que consola solo contiene los cuatro conteos."""
        salida = io.StringIO()
        with redirect_stdout(salida):
            codigo = self.modulo["ejecutar"](self.config | {"etapa": etapa})
        conteos = json.loads(salida.getvalue())
        self.assertEqual(set(conteos), {"completados", "parciales", "omitidos", "fallidos"})
        self.assertEqual(codigo, int(any(conteos[k] for k in ("parciales", "omitidos", "fallidos"))))
        lotes = self.resultados / "MVP" / "lotes"
        ultimo = json.loads(sorted(lotes.glob("*.json"))[-1].read_text(encoding="utf-8"))
        self.assertEqual(ultimo["conteos"], conteos)
        return ultimo

    def marca(self, nombre: str, etapa: str, lote: dict) -> dict:
        """Lee la marca privada de una etapa de la corrida indicada."""
        ruta = self.base / nombre / etapa / lote["corrida"] / "corrida.json"
        return json.loads(ruta.read_text(encoding="utf-8"))

    def test_procedencia_y_repeticion(self) -> None:
        """E3 usa el E1 exacto, E4 no mezcla casos y F5 no sobrescribe resultados."""
        a = self.lote("e1")
        self.assertEqual(a["conteos"]["completados"], 2)
        e2 = self.lote("e2")
        viejos = {}
        for nombre in self.nombres:
            p = self.base / nombre / "e1" / a["corrida"] / "datos" / "Sin_clasificar" / "sub" / "a.txt.json"
            viejos[p] = p.read_bytes()
            self.assertEqual(self.marca(nombre, "e2", e2)["entradas"]["e1"], a["corrida"])
        b = self.lote("e1")
        self.assertNotEqual(a["corrida"], b["corrida"])
        # Una corrida sin marca, aunque más reciente, no se utiliza.
        incompleta = self.base / self.nombres[0] / "e2" / "99991231T235959999999Z-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        incompleta.mkdir()
        e3 = self.lote("e3")
        e4 = self.lote("e4")
        for n, nombre in enumerate(self.nombres, 1):
            self.assertEqual(self.marca(nombre, "e3", e3)["entradas"], {"e2": e2["corrida"], "e1": a["corrida"]})
            self.assertEqual(self.marca(nombre, "e4", e4)["entradas"]["e3"], e3["corrida"])
            p = self.base / nombre / "e4" / e4["corrida"] / "datos" / "Sin_clasificar" / "sub" / "a.txt.json"
            documento = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(documento["registros"][0]["campos"]["monto"]["original"], str(n))
        bloque = self.lote("bloque02")
        for nombre in self.nombres:
            self.assertEqual(self.marca(nombre, "e2", bloque)["entradas"]["e1"], b["corrida"])
            self.assertEqual(self.marca(nombre, "e3", bloque)["entradas"]["e2"], bloque["corrida"])
            self.assertEqual(self.marca(nombre, "e4", bloque)["entradas"]["e3"], bloque["corrida"])
        self.assertTrue(all(p.read_bytes() == datos for p, datos in viejos.items()))
        self.assertTrue(all((self.procesados / n / "sub" / "a.txt").is_file() for n in self.nombres))

    def test_omision_y_fallo_contenido(self) -> None:
        """Un fallo E1 no impide el otro caso; E2 omite insumo ausente y no lo relanza."""
        lector = self.modulo["lectura"]
        original = lector.ejecutar

        def fallar(caso: Path, destino: Path, opciones: object, **kwargs) -> int:
            """Simula fallo contenido antes de emitir la marca de finalización."""
            if caso.name == self.nombres[0]:
                raise OSError("fixture")
            return original(caso, destino, opciones, **kwargs)

        with patch.object(lector, "ejecutar", side_effect=fallar):
            lote = self.lote("e1")
        self.assertEqual(lote["conteos"]["fallidos"], 1)
        self.assertEqual(lote["conteos"]["completados"], 1)
        self.assertFalse((self.base / self.nombres[0] / "e1" / lote["corrida"] / "corrida.json").exists())
        with patch.object(lector, "ejecutar", side_effect=AssertionError("no relanzar E1")):
            e2 = self.lote("e2")
        self.assertEqual(e2["conteos"]["omitidos"], 1)
        self.assertEqual(e2["conteos"]["completados"], 1)
        self.assertEqual(self.marca(self.nombres[1], "e2", e2)["entradas"]["e1"], lote["corrida"])

    def test_integridad_y_raices(self) -> None:
        """Rechaza una entrada E1 alterada sin afectar al vecino y detiene raíz solapada."""
        e1 = self.lote("e1")
        p = self.base / self.nombres[0] / "e1" / e1["corrida"] / "datos" / "Sin_clasificar" / "sub" / "a.txt.json"
        p.write_bytes(p.read_bytes() + b" ")
        e2 = self.lote("e2")
        self.assertEqual(e2["conteos"]["fallidos"], 1)
        self.assertEqual(e2["conteos"]["completados"], 1)
        self.assertFalse((self.base / self.nombres[0] / "e2" / e2["corrida"] / "corrida.json").exists())
        with self.assertRaises(ValueError):
            self.modulo["ejecutar"](self.config | {"etapa": "e1", "resultados": str(self.procesados)})


if __name__ == "__main__":
    unittest.main()
