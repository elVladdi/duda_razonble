# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_mvp02_correction03.py
# COMPONENTE     : Revalidación focalizada de fidelidad documental
# OBJETIVO       : Acreditar cobertura PDF, conflicto OCR/nativo y relación tabular.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-12
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.1.1
# TAREA          : MVP-02 corrección 03
# REQUERIMIENTOS : RF-06–13,14–16 (parcial)
# EXPERIMENTO    : E1–E4
# ENTRADAS       : Fixtures mínimos y adaptadores PDF/OCR.
# SALIDAS        : Aserciones focalizadas por hallazgo.
# DEPENDENCIAS   : Biblioteca estándar y adaptadores existentes.
# RESTRICCIONES  : No expedientes reales, no instalación ni experimento de negocio.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-12  0.1.0     CHATGPT   AUDMVP02-01/02/03.
# 2026-12-12  0.1.1     CHATGPT   Compatibilidad de rutas y revisión de geometría.
# =============================================================================
"""Verifica los tres hallazgos sin motores PDF/OCR reales ni datos reservados."""

import io
import json
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from duda_razonable import clasificacion, extraccion, lectura, lectura_base, lectura_pdf, validacion
from test_mvp02_correction02 import Imagen, OCR, Pagina, objeto

TEXTO = "Factura comercial\nMonto: 100\nMoneda: USD"
CATALOGO = {"factura": {"indicadores": ["factura comercial"],
                       "campos": ["monto", "moneda", "proveedor", "comprador"]}}


def contexto(modo: str = "optimizado", ocr=None) -> lectura_base.Lectura:
    """Crea lector acotado con adaptador mínimo."""
    return lectura_base.Lectura(lectura.Opciones(modo_ocr_pdf=modo), ocr or OCR())


class RasterLimitado(Pagina):
    """Emula raster inesperadamente menor que la caja visible esperada."""

    def to_image(self, resolution: int):
        """Cubre solo parte de la página sin alterar cropbox deliberado."""
        self.render.append(resolution)
        return SimpleNamespace(bbox=(10, 20, 70, 120), original=Imagen(120, 200))


class OCRPalabras:
    """Adaptador con palabras predefinidas en coordenadas absolutas de página."""

    def __init__(self, palabras: list, origen: tuple) -> None:
        """Conserva texto y transforma en píxeles relativos a recorte a 144 DPI."""
        self.datos = palabras
        self.origen = origen

    def palabras(self, imagen, opciones) -> list:
        """Devuelve cajas locales y texto sin ejecutar OCR real."""
        x, y = self.origen
        return [{"texto": texto, "caja": [2*(a-x), 2*(b-y), 2*(c-x), 2*(d-y)],
                 "orden": [1, 1, 1, n], "confianza": 90, "idioma": "eng"}
                for n, (texto, (a, b, c, d)) in enumerate(self.datos, 1)]


class PruebasCorreccion03(unittest.TestCase):
    """Cubre criterios de revalidación exactos de la auditoría."""

    def test_cobertura_nativa_y_cropbox(self) -> None:
        """Página sin imágenes y región fuera del cropbox no son pérdida heurística."""
        for modo in ("original", "optimizado"):
            lector = contexto(modo)
            pagina = Pagina(TEXTO, [])
            lectura_pdf.pagina_pdf(pagina, lector)
            self.assertEqual(lector.resultado()["estado"], "leido")
            self.assertEqual(pagina.render, [])
            pagina = Pagina(TEXTO, [objeto((90, 40, 100, 50))])
            pagina.cropbox = (10, 20, 80, 120)
            lector = contexto(modo)
            lectura_pdf.pagina_pdf(pagina, lector)
            self.assertEqual(lector.resultado()["estado"], "leido")
            self.assertEqual(lector.eventos_pdf[0]["cobertura"], "fuera_visible")
            self.assertEqual(lector.eventos_pdf[0]["caja_pt"], (90, 40, 100, 50))

    def test_cobertura_recorte_y_duplicado(self) -> None:
        """OCR parcial y regiones fuera de raster no acreditan cobertura completa."""
        imagenes = [objeto((20, 30, 40, 50)), objeto((20, 30, 40, 50)),
                    objeto((60, 60, 80, 80)), objeto((90, 60, 100, 80)),
                    objeto((90, 60, 100, 80))]
        for modo in ("optimizado", "original"):
            lector = contexto(modo)
            lectura_pdf.pagina_pdf(RasterLimitado(TEXTO, imagenes), lector)
            self.assertEqual(lector.resultado()["estado"], "parcial")
            omitidas = {i["localizador"]["region"]: i["localizador"]
                        for i in lector.incidencias if i["causa"] == "cobertura_pdf_no_verificada"}
            self.assertEqual(set(omitidas), {3, 4, 5})
            self.assertEqual(omitidas[3]["causa_region"], "recorte_incompleto")
            self.assertEqual(omitidas[4]["causa_region"], "fuera_raster")
            self.assertEqual(omitidas[3]["caja_pt"], (60, 60, 80, 80))
            self.assertEqual(omitidas[5]["dimensiones_fuente_px"], (500, 500))
            self.assertTrue(any(e.get("region") == 1 and e["evento"] == "region_examinada"
                                for e in lector.eventos_pdf))
            if modo == "optimizado":
                self.assertEqual(omitidas[5]["causa_region"], "duplicado_no_examinado")
                self.assertTrue(any(e.get("region") == 2 and
                                    e.get("cobertura") == "examinada_equivalente_geometrica"
                                    for e in lector.eventos_pdf))

    def test_duplicado_ocr_fallido_y_limite(self) -> None:
        """Sin texto OCR o límite de fuente, ninguna geometría repetida se presume examinada."""
        r = objeto((20, 30, 50, 60))
        pagina = Pagina(TEXTO, [r, r])
        lector = contexto()
        with patch.object(lector.ocr, "palabras", return_value=[]):
            lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(lector.resultado()["estado"], "parcial")
        avisos = [i["localizador"] for i in lector.incidencias
                  if i["causa"] == "cobertura_pdf_no_verificada"]
        self.assertEqual({a["region"] for a in avisos}, {1, 2})
        self.assertTrue(any(a["causa_region"] == "duplicado_no_examinado" for a in avisos))
        gigante = objeto((60, 70, 90, 100), (5000, 5000))
        lector = contexto()
        pagina = Pagina(TEXTO, [r, gigante])
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(pagina.render, [])
        self.assertEqual(lector.resultado()["estado"], "parcial")
        avisos = [i["localizador"] for i in lector.incidencias
                  if i["causa"] == "cobertura_pdf_no_verificada"]
        self.assertEqual({a["region"] for a in avisos}, {1, 2})
        self.assertTrue(all(a["causa_region"] == "imagen_fuente_excesiva" for a in avisos))

    def test_conflicto_ocr_nativo_ambos_modos(self) -> None:
        """Igual, distinto, solapamiento parcial y no solapado conservan cajas y texto."""
        nativas = [objeto((50, 50, 60, 60)) | {"text": "100"},
                   objeto((65, 50, 75, 60)) | {"text": "USD"},
                   objeto((50, 65, 60, 75)) | {"text": "ABC"}]
        palabras = [("100", (50, 50, 60, 60)), ("900", (51, 51, 59, 59)),
                    ("USD", (65, 50, 75, 60)), ("ABC", (57, 65, 64, 75)),
                    ("nuevo", (65, 65, 75, 75))]
        for modo, origen in (("optimizado", (40, 40)), ("original", (10, 20))):
            with self.subTest(modo=modo):
                lector = contexto(modo, OCRPalabras(palabras, origen))
                pagina = Pagina(TEXTO, [objeto((40, 40, 80, 80))], nativas)
                lectura_pdf.pagina_pdf(pagina, lector)
                nativo = lector.bloques[0]
                self.assertEqual(nativo["texto"], TEXTO)
                self.assertEqual(nativo["palabras"][0], {"texto": "100", "caja_pt": (50, 50, 60, 60)})
                ocr = {b["texto"]: b["localizador"] for b in lector.bloques if b["metodo"] == "ocr"}
                self.assertEqual(set(ocr), {"900", "ABC", "nuevo"})
                self.assertEqual(ocr["900"]["caja_pt"], [51, 51, 59, 59])
                self.assertEqual(ocr["nuevo"]["caja_pt"], [65, 65, 75, 75])
                conflictos = [i["localizador"] for i in lector.incidencias if i["causa"] == "conflicto_ocr_nativo"]
                self.assertEqual(len(conflictos), 1)
                self.assertTrue(any(i["causa"] == "revision_ocr_nativo" for i in lector.incidencias))
                self.assertEqual(conflictos[0]["ocr"]["texto"], "900")
                self.assertEqual(conflictos[0]["nativas"][0]["texto"], "100")
                self.assertEqual(conflictos[0]["pagina"], 1)
                self.assertEqual(lector.resultado()["estado"], "parcial")
                limpio = contexto(modo, OCRPalabras([palabras[0], palabras[-1]], origen))
                lectura_pdf.pagina_pdf(pagina, limpio)
                self.assertEqual(limpio.resultado()["estado"], "leido")
                self.assertEqual([b["texto"] for b in limpio.bloques if b["metodo"] == "ocr"], ["nuevo"])

    def test_propagacion_lote_y_descendientes(self) -> None:
        """La advertencia llega a resumen E1, estado de lote y resultados E2/E3/E4."""
        lector = contexto()
        lector.formato = "pdf"
        lectura_pdf.pagina_pdf(Pagina(TEXTO, [objeto((12, 22, 20, 30), (24, 24))]), lector)
        esperado = json.loads(json.dumps(lector.resultado()))
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal).resolve()
            entrada = raiz / "cola" / "Procesados" / "Caso fixture"
            entrada.mkdir(parents=True)
            resultados = raiz / "resultados"
            resultados.mkdir()
            fuente = entrada / "a.pdf"
            fuente.write_bytes(b"%PDF-fixture")
            modulo = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experimento.py"))
            cfg = {"procesados": str(entrada.parent), "resultados": str(resultados), "catalogo": CATALOGO}
            out, err = io.StringIO(), io.StringIO()
            with patch.object(lectura, "aislado", return_value=esperado), redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(modulo["ejecutar"](cfg | {"etapa": "e1"}), 1)
            self.assertEqual(json.loads(out.getvalue())["parciales"], 1)
            base = resultados / "MVP" / "expedientes" / entrada.name
            e1, = (base / "e1").iterdir()
            resumen = json.loads((e1 / "datos" / "resumen.json").read_text(encoding="utf-8"))
            self.assertEqual(resumen["por_estado"], {"parcial": 1})
            self.assertEqual(resumen["por_causa"]["cobertura_pdf_no_verificada"], 1)
            antes = (e1 / "datos" / "Sin_clasificar" / "a.pdf.json").read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(modulo["ejecutar"](cfg | {"etapa": "bloque02"}), 1)
            for etapa in ("e2", "e3", "e4"):
                corrida, = (base / etapa).iterdir()
                resultado = json.loads((corrida / "datos" / "Sin_clasificar" / "a.pdf.json").read_text(encoding="utf-8"))
                self.assertEqual(resultado["estado_e1"], "parcial")
                self.assertEqual(resultado["incidencias_e1"], esperado["incidencias"])
                if etapa == "e4":
                    self.assertEqual(resultado["registros"][0]["estado_validacion"], "parcial")
            self.assertEqual((e1 / "datos" / "Sin_clasificar" / "a.pdf.json").read_bytes(), antes)
            self.assertEqual(fuente.read_bytes(), b"%PDF-fixture")

    def test_relacion_tabular_y_cabeceras(self) -> None:
        """Cabeceras PDF/Word/Excel no producen entidades; conserva positivos y candidatos."""
        documentos = []
        for metodo in ("pdf_tabla", "docx_tabla", "xlsx_celda"):
            if metodo == "xlsx_celda":
                bloques = [{"metodo": metodo, "localizador": {"hoja": "A", "celda": celda}, "texto": valor}
                           for celda, valor in (("A1", "Proveedor"), ("B1", "Comprador"),
                                                ("A2", "Monto"), ("B2", "20"),
                                                ("A3", "Moneda"), ("B3", "USD"),
                                                ("A4", "Comprador"), ("B4", "Entidad fixture"))]
            else:
                lugar = {"pagina": 1, "tabla": 1} if metodo == "pdf_tabla" else {"parte": "fixture", "tabla": 1}
                bloques = [{"metodo": metodo, "localizador": lugar,
                            "filas": [["Proveedor", "Comprador"], ["Monto", "20"],
                                      ["Moneda", "USD"], ["Comprador", "Entidad fixture"]]}]
            e1 = {"archivo": metodo, "sha256": "a"*64, "estado": "leido", "incidencias": [], "bloques": bloques}
            e3 = extraccion.extraer(e1, clasificacion.clasificar(e1, CATALOGO), CATALOGO)
            campos = e3["registros"][0]["campos"]
            for rol in ("proveedor", "comprador"):
                campo = campos[rol]
                self.assertEqual(campo["estado"], "ambiguo")
                self.assertIsNone(campo["normalizado"])
                candidato = campo["candidatos"][0]
                self.assertEqual(candidato["relacion"], "adyacencia")
                self.assertFalse(candidato["relacion_acreditada"])
                self.assertTrue(candidato["evidencias"])
            cabecera = campos["proveedor"]["candidatos"][0]
            self.assertEqual(cabecera["texto_fuente"], ["Proveedor", "Comprador"])
            if metodo == "xlsx_celda":
                self.assertEqual([e["localizador"]["celda"] for e in cabecera["evidencias"]], ["A1", "B1"])
            else:
                self.assertEqual(cabecera["evidencias"][0]["columnas"], [1, 2])
                self.assertEqual(cabecera["evidencias"][0]["fila_tabla"], 1)
            for campo, valor in (("monto", "20"), ("moneda", "USD")):
                self.assertEqual(campos[campo]["estado"], "presente")
                self.assertEqual(campos[campo]["original"], valor)
                self.assertTrue(campos[campo]["candidatos"][0]["relacion_acreditada"])
            documentos.append(validacion.validar(e3))
        self.assertEqual(validacion.coincidencias(documentos), [])
        # Un separador realmente observado no se confunde con relación inferida.
        e1 = {"archivo": "fixture", "sha256": "b"*64, "estado": "leido", "incidencias": [],
              "bloques": [{"metodo": "txt", "localizador": {}, "texto": "Proveedor: Entidad fixture"}]}
        e3 = extraccion.extraer(e1, clasificacion.clasificar(e1, CATALOGO), CATALOGO)
        proveedor = e3["registros"][0]["campos"]["proveedor"]
        self.assertEqual(proveedor["estado"], "presente")
        self.assertEqual(proveedor["candidatos"][0]["relacion"], "explicita")


if __name__ == "__main__":
    unittest.main()
