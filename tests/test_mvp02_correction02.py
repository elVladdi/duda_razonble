# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_mvp02_correction02.py
# COMPONENTE     : Pruebas focalizadas E1
# OBJETIVO       : Verificar TXT, reglas PDF, límites y progreso/log del lote.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-12
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.1.2
# TAREA          : MVP-02 corrección 02
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
# ENTRADAS       : Fixtures mínimos, adaptadores PDF/OCR sin documentos reales.
# SALIDAS        : Aserciones focalizadas de reglas, tiempo y compatibilidad.
# DEPENDENCIAS   : Biblioteca estándar y módulos existentes.
# RESTRICCIONES  : No instalar PDF/OCR, no repetir suites históricas.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-12  0.1.0     CHATGPT   Pruebas exclusivas de las cinco mejoras.
# 2026-12-12  0.1.1     CHATGPT   Cotejo de tiempos por formato compatibles.
# 2026-12-12  0.1.2     CHATGPT   AUDMVP02-01/02: aserciones de cobertura revisadas.
# =============================================================================
"""Prueba la lógica de PDF con adaptadores y el lector TXT existente con proceso aislado."""

import codecs
import io
import json
import math
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from duda_razonable import lectura, lectura_base, lectura_pdf


class Imagen:
    """Raster mínimo con tamaño, recorte y gestión de recursos sin Pillow."""

    def __init__(self, ancho: int, alto: int) -> None:
        """Conserva dimensiones del adaptador."""
        self.width, self.height = ancho, alto

    def __enter__(self):
        """Devuelve raster del adaptador."""
        return self

    def __exit__(self, *_):
        """No hay recurso nativo que liberar."""

    def crop(self, caja: tuple):
        """Emula recorte dentro del raster."""
        a, b, c, d = caja
        assert 0 <= a < c <= self.width and 0 <= b < d <= self.height
        return Imagen(c-a, d-b)


def objeto(rect: tuple, srcsize: tuple = (500, 500)) -> dict:
    """Construye geometría mínima de imagen o palabra PDF."""
    return dict(zip(("x0", "top", "x1", "bottom"), rect)) | {"srcsize": srcsize}


class Pagina:
    """Adaptador con bbox no nula, tabla y conteo de render real invocado."""

    def __init__(self, texto, imagenes: list, palabras: list = ()) -> None:
        """Prepara solo propiedades usadas por el lector."""
        self.page_number = 1
        self.bbox = self.mediabox = self.cropbox = (10, 20, 110, 120)
        self.texto = texto
        self.images = imagenes
        self.palabras = palabras
        self.render = []
        self.tablas = 0

    def extract_text(self):
        """Devuelve texto o None observado por adaptador."""
        return self.texto

    def extract_words(self):
        """Devuelve cajas de evidencia nativa."""
        return self.palabras

    def find_tables(self):
        """Registra que el lector consulta tablas aunque no renderice."""
        self.tablas += 1
        return []

    def to_image(self, resolution: int):
        """Registra DPI solicitado y dimensiones del raster simulado."""
        self.render.append(resolution)
        n = math.ceil(100 * resolution / 72)
        return SimpleNamespace(bbox=self.bbox, original=Imagen(n, n))


class OCR:
    """Adaptador que registra dimensiones y retorna una palabra en caja local."""

    def __init__(self) -> None:
        """Inicia lista de llamadas."""
        self.llamadas = []

    def palabras(self, imagen, opciones):
        """Retorna evidencia mínima, no OCR real."""
        self.llamadas.append((imagen.width, imagen.height, opciones.segundos))
        return [{"texto": "dato", "caja": [2, 4, 6, 8], "orden": [1, 1, 1, 1],
                 "confianza": 90, "idioma": "eng"}]


class PruebasCorreccion02(unittest.TestCase):
    """Verifica exclusivamente el delta autorizado."""

    def test_txt(self) -> None:
        """Preserva texto y saltos, distingue BOM, heurística y configuración explícita."""
        texto = "  Línea ñ\r\nsegunda\tlínea  "
        casos = [(texto.encode("utf-8"), "utf-8", "utf8_valido"),
                 (codecs.BOM_UTF8 + texto.encode("utf-8"), "utf-8-sig", "bom"),
                 (codecs.BOM_UTF16_LE + texto.encode("utf-16-le"), "utf-16-le", "bom"),
                 (codecs.BOM_UTF16_BE + texto.encode("utf-16-be"), "utf-16-be", "bom"),
                 (texto.encode("cp1252"), "cp1252", "heuristica_ambigua")]
        for datos, codec, metodo in casos:
            with self.subTest(codec=codec):
                r = lectura.analizar(datos, lectura.Opciones())
                self.assertEqual(r["estado"], "leido")
                b = r["bloques"][0]
                self.assertEqual((b["texto"], b["codificacion"], b["metodo_codificacion"]),
                                 (texto, codec, metodo))
                self.assertEqual(b["localizador"]["byte_fin_exclusivo"], len(datos))
        r = lectura.analizar(texto.encode("cp1252"), lectura.Opciones(codificacion="cp1252"))
        self.assertEqual(r["bloques"][0]["metodo_codificacion"], "explicita")
        for datos in (b"\x00abc", b"\x01\xff\x02", b"\x1f\x8btexto", b"\xef\xbb\xbf\xff"):
            self.assertNotEqual(lectura.analizar(datos, lectura.Opciones())["formato"], "txt")
        self.assertNotEqual(lectura.analizar(texto.encode("cp1252"),
                            lectura.Opciones(codificacion="utf-8"))["formato"], "txt")
        self.assertNotEqual(lectura.analizar(texto.encode("utf-16-le"),
                            lectura.Opciones())["formato"], "txt")

    def test_pdf_adornos_y_original(self) -> None:
        """Evita raster si solo hay adornos/cobertura; original sigue seleccionable."""
        texto = "Texto nativo suficiente para la prueba"
        imagenes = [objeto((12, 22, 20, 30), (24, 24)), objeto((50, 50, 60, 60))]
        palabras = [objeto((49, 49, 61, 61)) | {"text": "100"}]
        pagina = Pagina(texto, imagenes, palabras)
        ocr = OCR()
        lector = lectura_base.Lectura(lectura.Opciones(), ocr)
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(pagina.render, [])
        self.assertEqual(pagina.tablas, 1)
        self.assertEqual(ocr.llamadas, [])
        self.assertEqual({e["causa"] for e in lector.eventos_pdf},
                         {"adorno_pequeno_heuristico", "cobertura_nativa", "sin_region_elegible"})
        self.assertEqual(lector.resultado()["estado"], "parcial")
        self.assertEqual(len(lector.incidencias), 2)
        for incidencia, imagen in zip(lector.incidencias, imagenes):
            self.assertEqual(incidencia["causa"], "cobertura_pdf_no_verificada")
            self.assertEqual(incidencia["localizador"]["caja_pt"], lectura_pdf.caja(imagen))
            self.assertEqual(incidencia["localizador"]["dimensiones_fuente_px"], imagen["srcsize"])
            self.assertEqual(incidencia["localizador"]["pagina"], 1)
        lector = lectura_base.Lectura(lectura.Opciones(modo_ocr_pdf="original"), ocr)
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(pagina.render, [144])
        self.assertEqual(ocr.llamadas[0][:2], (200, 200))

    def test_pdf_mixto_y_escaneado(self) -> None:
        """Conserva sello pequeño de alta resolución, recorta y transforma coordenadas."""
        texto = "Texto nativo suficiente para la prueba"
        pagina = Pagina(texto, [objeto((30, 40, 38, 48)), objeto((30, 40, 38, 48))])
        ocr = OCR()
        lector = lectura_base.Lectura(lectura.Opciones(), ocr)
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(pagina.render, [144])
        self.assertEqual(ocr.llamadas[0][:2], (16, 16))
        self.assertEqual(len(ocr.llamadas), 1)
        bloque = lector.bloques[-1]
        self.assertEqual(bloque["localizador"]["caja_pt"], [31, 42, 33, 44])
        self.assertEqual(bloque["localizador"]["region"], 1)
        self.assertTrue(any(e.get("causa") == "region_repetida" and
                            e["cobertura"] == "examinada_equivalente_geometrica"
                            for e in lector.eventos_pdf))
        self.assertEqual(lector.resultado()["estado"], "leido")
        pagina = Pagina(None, [])
        ocr = OCR()
        lector = lectura_base.Lectura(lectura.Opciones(), ocr)
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(ocr.llamadas[0][:2], (200, 200))
        self.assertEqual(lector.bloques[0]["localizador"]["caja_pt"], [11, 22, 13, 24])

    def test_pdf_limites(self) -> None:
        """Reduce DPI antes de rasterizar y rechaza fuente/raster excesivos."""
        pagina = Pagina(None, [])
        ocr = OCR()
        lector = lectura_base.Lectura(lectura.Opciones(max_pixeles=10000), ocr)
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(pagina.render, [72])
        self.assertEqual(lector.bloques[0]["localizador"]["caja_pt"], [12, 24, 16, 28])
        self.assertEqual(lector.resultado()["estado"], "parcial")
        self.assertEqual(lector.incidencias[0]["causa"], "dpi_reducido")
        for pagina in (Pagina(None, []), Pagina(None, [objeto((10, 20, 110, 120), (200, 200))])):
            lector = lectura_base.Lectura(lectura.Opciones(max_pixeles=9999), OCR())
            lectura_pdf.pagina_pdf(pagina, lector)
            self.assertEqual(pagina.render, [])
            self.assertEqual(lector.resultado()["estado"], "limite")
            self.assertEqual(lector.incidencias[0]["localizador"]["limite_pixeles"], 9999)
        with self.assertRaises(ValueError):
            lectura.validar_opciones(lectura.Opciones(dpi_min_pdf=200))
        self.assertEqual((lectura.Opciones().max_paginas, lectura.Opciones().segundos), (200, 120))

    def test_tiempos_exclusivos(self) -> None:
        """Descuenta método OCR anidado de tiempo DOCX, incluso sin bibliotecas."""
        lector = lectura_base.Lectura(lectura.Opciones(), OCR())
        with patch.object(lectura_base.time, "monotonic", side_effect=[0, 2, 5, 10]):
            with lector.medir("docx"):
                with lector.medir("ocr"):
                    pass
        self.assertEqual(lector.tiempos, {"ocr": 3, "docx": 7})

    def test_lote_log_y_compatibilidad(self) -> None:
        """Prueba progreso visible antes de trabajador, log incremental y salida utilizable."""
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal).resolve()
            procesados = raiz / "cola" / "Procesados"
            resultados = raiz / "resultados"
            resultados.mkdir()
            caso = procesados / "Nombre privado fixture"
            otro = procesados / "Segundo fixture"
            caso.mkdir(parents=True)
            otro.mkdir()
            originales = {caso / "nombre secreto.txt": b"Factura comercial\nMonto: 1",
                          caso / "binario.txt": b"\x00\x01",
                          caso / "grande.txt": b"x"*257,
                          otro / "dato.txt": codecs.BOM_UTF16_LE + "Factura comercial\nMonto: 2".encode("utf-16-le")}
            for p, datos in originales.items():
                p.write_bytes(datos)
            modulo = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experimento.py"))
            config = {"procesados": str(procesados), "resultados": str(resultados), "etapa": "e1",
                      "lectura": {"max_bytes": 256}}
            out, err = io.StringIO(), io.StringIO()
            aislado = lectura.aislado
            lotes = resultados / "MVP" / "lotes"

            def verificar(datos: bytes, opciones, salida: Path) -> dict:
                """Exige un evento ya escrito antes de invocar el trabajador real."""
                log, = lotes.glob("*.log")
                evento = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
                self.assertEqual(evento["evento"], "documento_inicio")
                self.assertIn("en procesamiento", err.getvalue())
                return aislado(datos, opciones, salida)

            with redirect_stdout(out), redirect_stderr(err), patch.object(lectura, "aislado", side_effect=verificar):
                codigo = modulo["ejecutar"](config)
            self.assertEqual(codigo, 1)
            self.assertEqual(json.loads(out.getvalue()), {"completados": 1, "parciales": 1,
                                                          "omitidos": 0, "fallidos": 0})
            log, = lotes.glob("*.log")
            texto = log.read_text(encoding="utf-8")
            eventos = [json.loads(linea) for linea in texto.splitlines()]
            self.assertEqual((eventos[0]["evento"], eventos[-1]["evento"]), ("lote_inicio", "lote_fin"))
            fines = [e for e in eventos if e["evento"] == "documento_fin"]
            self.assertEqual(len(fines), 4)
            self.assertTrue(any(e["por_causa"].get("limite_bytes") == 1 for e in fines))
            self.assertTrue(any(e["codificaciones"].get("utf-16-le") == 1 for e in fines))
            self.assertTrue(all(e["segundos"] >= sum(e["segundos_por_metodo"].values()) for e in fines))
            self.assertTrue(all(e["segundos_no_desglosados"] >= 0 for e in fines))
            self.assertTrue(all(a["segundos_lote"] <= b["segundos_lote"] for a, b in zip(eventos, eventos[1:])))
            for prohibido in ("Nombre privado", "nombre secreto", "Factura comercial", str(raiz), "sha256"):
                self.assertNotIn(prohibido, texto + err.getvalue() + out.getvalue())
            self.assertIn("100% terminados", err.getvalue())
            self.assertTrue(all(p.read_bytes() == datos for p, datos in originales.items()))
            corrida = log.stem
            base = resultados / "MVP" / "expedientes"
            datos = base / caso.name / "e1" / corrida / "datos"
            self.assertEqual(len(modulo["cargar_carpeta"](datos, "e1")), 3)
            resumen = json.loads((datos / "resumen.json").read_text(encoding="utf-8"))
            self.assertEqual(resumen["por_causa"]["limite_bytes"], 1)
            self.assertIn("segundos_por_formato", resumen)
            for formato, segundos in resumen["segundos_por_formato"].items():
                self.assertGreaterEqual(resumen["segundos_totales_por_formato"][formato], segundos)
            self.assertAlmostEqual(sum(resumen["segundos_totales_por_formato"].values()),
                                   resumen["segundos_archivos"])
            antes = (datos / "resumen.json").read_bytes()
            out2, err2 = io.StringIO(), io.StringIO()
            with redirect_stdout(out2), redirect_stderr(err2):
                modulo["ejecutar"](config | {"etapa": "e2", "catalogo": {
                    "factura": {"indicadores": ["factura comercial"], "campos": ["monto"]}}})
            self.assertIn("e2 en procesamiento", err2.getvalue())
            self.assertEqual((datos / "resumen.json").read_bytes(), antes)
            self.assertEqual(len(list(lotes.glob("*.log"))), 2)

            # Un artefacto previo sin los campos nuevos sigue siendo consumible.
            viejo = raiz / "anterior"
            viejo.mkdir()
            (viejo / "000001.json").write_text('{"estado":"leido","bloques":[]}', encoding="utf-8")
            (viejo / "000001.md").write_text("fixture", encoding="utf-8")
            (viejo / "resumen.json").write_text('{"archivos":1,"por_estado":{"leido":1}}', encoding="utf-8")
            self.assertEqual(len(modulo["cargar_carpeta"](viejo, "e1")), 1)


if __name__ == "__main__":
    unittest.main()
