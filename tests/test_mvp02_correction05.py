# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_mvp02_correction05.py
# COMPONENTE     : Revalidación focalizada de prioridad documental
# OBJETIVO       : Acreditar AUDMVP02-04 sin modificar reglas geométricas.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-12
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.1.0
# TAREA          : MVP-02 corrección 05
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
# ENTRADAS       : Fixtures mínimos y adaptadores PDF/OCR existentes.
# SALIDAS        : Aserciones de prioridad, evidencia y agrupación.
# DEPENDENCIAS   : Biblioteca estándar y módulos existentes.
# RESTRICCIONES  : No expedientes reales, instalaciones ni suites históricas.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-12  0.1.0     CHATGPT   AUDMVP02-04.
# =============================================================================
"""Verifica diferencias literales y segmentación con prioridad conservadora."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from duda_razonable import lectura, lectura_base, lectura_pdf
from test_mvp02_correction02 import Pagina, objeto
from test_mvp02_correction03 import OCRPalabras

MODOS = (("optimizado", (20, 30)), ("original", (10, 20)))
CAJA = (50, 50, 75, 60)
REGION = (20, 30, 100, 110)


def leer(modo: str, origen: tuple, texto: str, nativas: list, ocr: list) -> dict:
    """Ejecuta selección y comparación comunes sobre un raster adaptado."""
    lector = lectura_base.Lectura(lectura.Opciones(modo_ocr_pdf=modo), OCRPalabras(ocr, origen))
    lector.formato = "pdf"
    pagina = Pagina(texto, [objeto(REGION)], [objeto(r) | {"text": t} for t, r in nativas])
    lectura_pdf.pagina_pdf(pagina, lector)
    return lector.resultado()


class PruebasCorreccion05(unittest.TestCase):
    """Aísla la prioridad de discrepancias y sus consecuencias de revisión."""

    def test_diferencias_literales(self) -> None:
        """Referencia, código sin contexto, cifra, signo y palabra ordinaria conservados."""
        casos = [
            ("Referencia:", "ABCDE", "ABCDF"),
            ("Identificador:", "ABCDE", "abcde"),
            ("Referencia:", "ÁBCDE", "ABCDE"),
            (None, "KLMNO", "KLMNP"),
            ("Monto:", "100", "900"),
            ("Monto:", "-100", "100"),
            (None, "factura", "FACTURA"),
            (None, "mercancia", "mercancía"),
            (None, "factura", "facturo"),
        ]
        for modo, origen in MODOS:
            for etiqueta, nativo, reconocido in casos:
                with self.subTest(modo=modo, nativo=nativo, ocr=reconocido):
                    palabras = [(nativo, CAJA)]
                    if etiqueta:
                        palabras.insert(0, (etiqueta, (24, 50, 46, 60)))
                    texto = "Documento de prueba documental\n" + " ".join(t for t, _ in palabras)
                    r = leer(modo, origen, texto, palabras, [(reconocido, CAJA)])
                    self.assertEqual(r["estado"], "parcial")
                    self.assertEqual(r["bloques"][0]["texto"], texto)
                    self.assertIn({"texto": nativo, "caja_pt": CAJA}, r["bloques"][0]["palabras"])
                    b, = [b for b in r["bloques"] if b["metodo"] == "ocr"]
                    self.assertEqual((b["texto"], b["confianza"]), (reconocido, 90))
                    self.assertEqual(b["localizador"]["caja_pt"], list(CAJA))
                    i, = r["incidencias"]
                    self.assertEqual(i["causa"], "conflicto_ocr_nativo")
                    loc = i["localizador"]
                    self.assertEqual(loc["categoria_discrepancia"], "material")
                    self.assertEqual(loc["ocr"]["texto"], reconocido)
                    self.assertEqual(loc["ocr"]["confianza"], 90)
                    self.assertEqual(loc["nativas"], [{"texto": nativo, "caja_pt": CAJA}])
                    self.assertEqual((loc["pagina"], loc["region"], loc["dpi"]),
                                     (1, 0 if modo == "original" else 1, 144))
                    self.assertEqual(lectura.grupos_revision(r)[0]["categoria"], "material")

    def test_segmentacion_referencia(self) -> None:
        """Separar o juntar letras no equivale a conservar un identificador literal."""
        izquierda, derecha = (50, 50, 60, 60), (61, 50, 75, 60)
        separadas = [("ABC", izquierda), ("DEF", derecha)]
        unida = [("ABCDEF", CAJA)]
        for modo, origen in MODOS:
            for nativas, ocr in ((separadas, unida), (unida, separadas)):
                with self.subTest(modo=modo, fusion=len(ocr)==1):
                    texto = "Documento de prueba. Referencia: " + " ".join(t for t, _ in nativas)
                    r = leer(modo, origen, texto, [("Referencia:", (24, 50, 46, 60)), *nativas], ocr)
                    self.assertEqual(r["estado"], "parcial")
                    self.assertEqual([b["texto"] for b in r["bloques"] if b["metodo"] == "ocr"],
                                     [t for t, _ in ocr])
                    for t, caja in nativas:
                        self.assertIn({"texto": t, "caja_pt": caja}, r["bloques"][0]["palabras"])
                    self.assertEqual(len(r["incidencias"]), len(ocr))
                    for i in r["incidencias"]:
                        self.assertEqual(i["causa"], "revision_ocr_nativo")
                        loc = i["localizador"]
                        self.assertEqual(loc["categoria_discrepancia"], "material")
                        self.assertEqual(loc["relacion_discrepancia"], "segmentacion")
                        self.assertEqual(loc["nativas"], [{"texto": t, "caja_pt": caja} for t, caja in nativas])
                        self.assertEqual(loc["ocr"]["confianza"], 90)
                        if len(ocr) == 2:
                            self.assertEqual(len(loc["vecinos_ocr"]), 1)
                            self.assertNotEqual(loc["vecinos_ocr"][0]["texto"], loc["ocr"]["texto"])
                    grupo, = lectura.grupos_revision(r)
                    self.assertEqual((grupo["categoria"], grupo["eventos"]), ("material", len(ocr)))

    def test_igualdad_y_agrupacion_real(self) -> None:
        """Igualdad contenida no penalizada; resumen/MD reales preservan prioridad."""
        for modo, origen in MODOS:
            with self.subTest(modo=modo):
                nativas = [("ABCDE", (30, 40, 50, 52)), ("USD", (48, 40, 60, 52))]
                r = leer(modo, origen, "Documento de prueba ABCDE USD", nativas,
                         [("ABCDE", (41, 43, 51, 49)), ("nuevo", (75, 65, 85, 75))])
                self.assertEqual(r["estado"], "leido")
                self.assertEqual(r["incidencias"], [])
                self.assertEqual([b["texto"] for b in r["bloques"] if b["metodo"] == "ocr"], ["nuevo"])
                relacion, = r["relaciones_ocr"]
                self.assertEqual(relacion["categoria"], "equivalencia_textual")
                self.assertEqual(relacion["ocr"]["confianza"], 90)
                self.assertEqual(relacion["nativas"][0]["texto"], "ABCDE")
                nativas = [("ABCDE", CAJA), ("ABC", (50, 70, 60, 80)), ("DEF", (61, 70, 75, 80))]
                r = leer(modo, origen, "Documento de prueba. Referencia: ABCDE ABC DEF", nativas,
                         [("ABCDF", CAJA), ("ABCDEF", (50, 70, 75, 80))])
                with tempfile.TemporaryDirectory() as temporal:
                    raiz = Path(temporal).resolve()
                    entrada, salida = raiz / "entrada", raiz / "salida"
                    entrada.mkdir()
                    fuente = entrada / "fixture.pdf"
                    fuente.write_bytes(b"%PDF-fixture")
                    with patch.object(lectura, "aislado", return_value=r), redirect_stdout(io.StringIO()):
                        self.assertEqual(lectura.ejecutar(entrada, salida, lectura.Opciones(modo_ocr_pdf=modo),
                                                         progreso=lambda evento: None, organizado=True), 1)
                    resumen = json.loads((salida / "resumen.json").read_text(encoding="utf-8"))
                    self.assertEqual(resumen["por_estado"], {"parcial": 1})
                    self.assertEqual(resumen["eventos_por_categoria_revision"], {"material": 2})
                    self.assertEqual(resumen["documentos_por_categoria_revision"], {"material": 1})
                    self.assertEqual(resumen["paginas_por_categoria_revision"], {"material": 1})
                    self.assertEqual(resumen["por_causa"], {"conflicto_ocr_nativo": 1, "revision_ocr_nativo": 1})
                    revision = (salida / "revision.md").read_text(encoding="utf-8")
                    self.assertIn("| material | conflicto_ocr_nativo | 1 |", revision)
                    self.assertIn("| material | revision_ocr_nativo | 1 |", revision)
                    md = (salida / "Sin_clasificar/fixture.pdf.md").read_text(encoding="utf-8")
                    self.assertIn('"categoria": "material"', md)
                    self.assertIn("ABCDE", md)
                    self.assertIn("ABCDF", md)
                    j = json.loads((salida / "Sin_clasificar/fixture.pdf.json").read_text(encoding="utf-8"))
                    self.assertEqual(j["incidencias"], json.loads(json.dumps(r["incidencias"])))
                    self.assertEqual(fuente.read_bytes(), b"%PDF-fixture")


if __name__ == "__main__":
    unittest.main()
