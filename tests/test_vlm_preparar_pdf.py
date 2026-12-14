# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_vlm_preparar_pdf.py
# COMPONENTE     : Pruebas de preparación PDF
# OBJETIVO       : Verificar artefactos, cobertura, límites y enlace al cliente.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-14
# ÚLTIMA REVISIÓN: 2026-12-14
# VERSIÓN        : 0.1.1
#
# TAREA          : VLM-004
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : P03
#
# ENTRADAS       : PDF mínimo ficticio en directorio temporal y API simulada.
# SALIDAS        : Aserciones unittest; artefactos temporales eliminados al terminar.
# DEPENDENCIAS   : Python 3.11, PyMuPDF y cliente VLM-003.
# RESTRICCIONES  : Sin expedientes, servidor Ollama, red ni dataset de evaluación.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-14  0.1.0     CHATGPT   Pruebas focalizadas de VLM-004.
# 2026-12-14  0.1.1     CHATGPT   Diagnóstico de PDF vacío y límite de bytes.
# =============================================================================
"""Pruebas focalizadas P03 con PyMuPDF real y transporte VLM simulado.

Ejecutar py -3.11 -m unittest discover -s tests -p test_vlm_preparar_pdf.py -v.
Los PDF se construyen exclusivamente dentro de TemporaryDirectory; se verifica
texto nativo, raster PNG, hashes y rutas. No se mide fidelidad del modelo.
Ver docs/vlm-direct/p03.md para contratos y alcance de las pruebas.
"""

import base64
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pymupdf as fitz

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import vlm_preparar_pdf as pdf  # noqa: E402
import vlm_prueba as vlm  # noqa: E402


class PruebasPDF(unittest.TestCase):
    """Comprueba preparación real y uso del cliente sin red ni fuentes reales."""

    def setUp(self) -> None:
        """Genera dos páginas ficticias: texto desordenado y dibujo sin texto.

        La primera se inserta de abajo hacia arriba para comprobar sort=True;
        la segunda conserva evidencia visual aunque get_text sea vacío.
        unittest elimina la raíz al terminar. No se crean fixtures en el clon.
        """
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name).resolve()
        self.original = self.raiz / "fixture.pdf"
        self.resultados = self.raiz / "resultados"
        self.resultados.mkdir()
        with fitz.open() as doc:
            p = doc.new_page(width=300, height=200)
            p.insert_text((20, 120), "SEGUNDO-02")
            p.insert_text((20, 40), "PRIMERO-01")
            p.add_rect_annot(fitz.Rect(180, 30, 220, 80))
            p = doc.new_page(width=200, height=300)
            p.draw_rect(fitz.Rect(20, 30, 80, 90), color=(1, 0, 0), fill=(1, 0, 0))
            p.set_rotation(90)
            doc.save(self.original)
        self.bytes_pdf = self.original.read_bytes()
        self.config = {"pdf": str(self.original), "resultados": str(self.resultados)}

    def correr(self, config: dict | None = None) -> int:
        """Invoca orquestador y verifica ausencia de fixture/rutas en consola."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            codigo = pdf.ejecutar(self.config if config is None else config)
        for privado in (str(self.raiz), "PRIMERO-01", "SEGUNDO-02", "fixture.pdf"):
            self.assertNotIn(privado, out.getvalue() + err.getvalue())
        return codigo

    def ultima(self) -> tuple[Path, dict]:
        """Devuelve carpeta reciente y manifiesto de la misma etiqueta P03."""
        salida = sorted(self.resultados.iterdir())[-1]
        return salida, json.loads((salida / "manifiesto.json").read_text(encoding="utf-8"))

    def test_preparacion_real_y_cobertura(self) -> None:
        """Verifica páginas, orden del texto, imagen visible, hashes y no Ollama.

        Compara PNG con el raster directo de PyMuPDF y comprueba píxel rojo
        en la página rotada sin texto; no representa una validación visual
        general de documentos reales.
        """
        with patch.object(vlm, "api", side_effect=AssertionError("No debe consultar")) as api:
            self.assertEqual(self.correr(), 0)
            api.assert_not_called()
        salida, m = self.ultima()
        self.assertEqual(m["pdf"]["sha256"], hashlib.sha256(self.bytes_pdf).hexdigest())
        self.assertEqual(m["pymupdf"], fitz.VersionBind)
        self.assertEqual(m["estado_preparacion"], "completa")
        self.assertEqual(m["cobertura"], {"total": 2, "intentadas": 2, "completas": 2,
                                         "con_error": 0, "pendientes": 0,
                                         "rango_sin_fichas": None, "completa": True})
        self.assertEqual(m["inferencia"]["estado"], "no_solicitada")
        self.assertEqual(m["render"]["dpi_solicitado"], 150)
        self.assertEqual([p["pagina"] for p in m["paginas"]], [1, 2])
        self.assertEqual([p["texto"]["estado"] for p in m["paginas"]], ["no_vacio", "vacio"])
        self.assertEqual(m["paginas"][1]["texto"]["caracteres"], 0)
        self.assertEqual(m["paginas"][1]["rotacion_grados"], 90)
        with fitz.open(self.original) as doc:
            for i, ficha in enumerate(m["paginas"]):
                pagina = doc[i]
                esperado = pagina.get_text("text", sort=True)
                self.assertEqual(ficha["texto"]["caracteres"], len(esperado))
                self.assertEqual(ficha["dimensiones_pt"], [pagina.rect.width, pagina.rect.height])
                texto = salida / f"pagina-{i+1:04d}.txt"
                png = salida / f"pagina-{i+1:04d}.png"
                self.assertEqual(texto.read_bytes(), esperado.encode("utf-8"))
                raster = pagina.get_pixmap(dpi=150, colorspace=fitz.csRGB, alpha=False, annots=True)
                self.assertEqual(png.read_bytes(), raster.tobytes("png"))
                self.assertEqual(ficha["png"]["dimensiones_px"], [raster.width, raster.height])
                self.assertEqual(ficha["png"]["dpi_efectivo"], [150, 150])
                self.assertEqual(ficha["png"]["estado"], "generado")
                for clave, ruta in (("texto", texto), ("png", png)):
                    datos = ruta.read_bytes()
                    self.assertEqual(ficha[clave]["artefacto"],
                                     {"archivo": ruta.name, "bytes": len(datos),
                                      "sha256": hashlib.sha256(datos).hexdigest()})
        self.assertLess((salida / "pagina-0001.txt").read_text(encoding="utf-8").index("PRIMERO-01"),
                        (salida / "pagina-0001.txt").read_text(encoding="utf-8").index("SEGUNDO-02"))
        self.assertEqual((salida / "pagina-0002.txt").read_bytes(), b"")
        # Centro de rectángulo rojo transformado por rotación y escala.
        pix = fitz.Pixmap(str(salida / "pagina-0002.png"))
        self.assertEqual(pix.pixel(round(240 * 150 / 72), round(50 * 150 / 72)), (255, 0, 0))
        self.assertEqual(self.original.read_bytes(), self.bytes_pdf)
        self.assertEqual(self.correr(self.config | {"dpi": 100}), 0)
        segunda, m2 = self.ultima()
        self.assertNotEqual(segunda, salida)
        self.assertEqual(m2["paginas"][0]["png"]["dpi_efectivo"], [100, 100])
        self.assertTrue((salida / "manifiesto.json").is_file())

    def test_inferencia_tres_modos_cliente_existente(self) -> None:
        """Ejecuta el cliente real con api simulada; verifica selección y enlace.

        Para cada modo se prepara todo el PDF, pero solo pagina 1 o 2
        participa en un generate. La respuesta simulada no acredita inferencia.
        """
        llamadas = []
        respuesta = {"response": "RESPUESTA FICTICIA", "done": False, "done_reason": "length"}

        def api(ruta: str, datos: dict | None = None, **kwargs) -> dict:
            """Entrega identidad local y respuesta ficticias; registra payload."""
            llamadas.append((ruta, datos))
            return {"/api/version": {"version": "0.40.19"},
                    "/api/tags": {"models": [{"name": vlm.MODELO, "size": 123}]},
                    "/api/show": {"model_info": {"general.architecture": "qwen"}},
                    "/api/generate": respuesta}[ruta]

        for modo, numero in (("texto", 1), ("imagen", 2), ("ambos", 1)):
            with self.subTest(modo=modo):
                llamadas.clear()
                config = self.config | {"inferir": True, "pagina": numero,
                                        "vlm": {"modo": modo, "opciones": {"seed": 7}}}
                with patch.object(vlm, "api", side_effect=api):
                    self.assertEqual(self.correr(config), 0)
                salida, m = self.ultima()
                self.assertEqual(m["cobertura"]["completas"], 2)
                self.assertEqual([r for r, _ in llamadas],
                                 ["/api/version", "/api/tags", "/api/show", "/api/generate"])
                payload = llamadas[-1][1]
                prefijo = f"pagina-{numero:04d}"
                prompt = (RAIZ / vlm.PROMPT).read_bytes().decode("utf-8-sig")
                if modo in ("texto", "ambos"):
                    prompt += "\n\n" + (salida / (prefijo + ".txt")).read_bytes().decode("utf-8-sig")
                self.assertEqual(payload["prompt"], prompt)
                if modo in ("imagen", "ambos"):
                    self.assertEqual(base64.b64decode(payload["images"][0]),
                                     (salida / (prefijo + ".png")).read_bytes())
                else:
                    self.assertNotIn("images", payload)
                self.assertEqual(payload["options"], vlm.OPCIONES | {"seed": 7})
                self.assertFalse({"context", "messages", "tools"} & payload.keys())
                enlace = m["inferencia"]
                self.assertEqual(enlace["estado"], "respuesta_registrada")
                self.assertEqual(enlace["pagina"], numero)
                self.assertEqual(enlace["codigo_cliente"], 0)
                resultado = json.loads((salida / enlace["resultado"]).read_text(encoding="utf-8"))
                self.assertEqual(resultado["respuesta_api"], respuesta)
                self.assertEqual((salida / enlace["respuesta"]).read_text(encoding="utf-8"), respuesta["response"])
                for modalidad, dato in enlace["entradas"].items():
                    self.assertEqual(resultado["sha256_" + modalidad], dato["sha256"])
                    self.assertEqual(dato["archivo"], prefijo + (".txt" if modalidad == "texto" else ".png"))

    def test_seleccion_vacia_fuera_de_rango_y_error_cliente(self) -> None:
        """Rechaza texto vacío o página inexistente sin inferir; registra fallo API."""
        for modo, pagina, causa in (("texto", 2, "texto_vacio_requiere_modo_imagen"),
                                    ("ambos", 2, "texto_vacio_requiere_modo_imagen"),
                                    ("imagen", 3, "pagina_fuera_de_rango")):
            with self.subTest(modo=modo, pagina=pagina), patch.object(vlm, "api") as api:
                self.assertEqual(self.correr(self.config | {"inferir": True, "pagina": pagina,
                                                            "vlm": {"modo": modo}}), 2)
                api.assert_not_called()
                _, m = self.ultima()
                self.assertTrue(m["cobertura"]["completa"])
                self.assertEqual(m["inferencia"]["causa"], causa)
        with patch.object(vlm, "api", side_effect=vlm.ErrorPrueba("HTTP_503")):
            self.assertEqual(self.correr(self.config | {"inferir": True}), 1)
        salida, m = self.ultima()
        self.assertEqual(m["inferencia"]["codigo_cliente"], 1)
        self.assertEqual(m["inferencia"]["estado"], "error_cliente")
        self.assertTrue((salida / m["inferencia"]["resultado"]).is_file())
        self.assertIsNone(m["inferencia"]["respuesta"])

    def test_errores_independientes_y_limite_render(self) -> None:
        """Limita raster antes de render; fallo de extracción no borra PNG ni otras páginas."""
        with patch.object(pdf, "MAX_PIXELES", 1), patch.object(vlm, "api") as api:
            self.assertEqual(self.correr(self.config | {"inferir": True}), 1)
            api.assert_not_called()
        _, m = self.ultima()
        self.assertEqual(m["cobertura"]["con_error"], 2)
        self.assertFalse(m["cobertura"]["completa"])
        self.assertEqual(m["inferencia"]["estado"], "bloqueada_preparacion")
        self.assertEqual(m["paginas"][0]["texto"]["estado"], "no_vacio")
        self.assertEqual(m["paginas"][0]["errores"][0]["causa"], "limite_render")
        original = fitz.Page.get_text

        def fallar(pagina: fitz.Page, *args, **kwargs) -> str:
            """Simula fallo de extracción en una sola página; delega las otras."""
            if pagina.number == 0:
                raise RuntimeError("PRIMERO-01")
            return original(pagina, *args, **kwargs)

        with patch.object(fitz.Page, "get_text", fallar):
            self.assertEqual(self.correr(), 1)
        _, m = self.ultima()
        self.assertEqual(m["paginas"][0]["texto"]["estado"], "error")
        self.assertEqual(m["paginas"][0]["png"]["estado"], "generado")
        self.assertEqual(m["paginas"][1]["texto"]["estado"], "vacio")
        self.assertEqual(m["cobertura"]["completas"], 1)
        self.assertEqual(m["cobertura"]["pendientes"], 0)

    def test_pdf_corrupto_cifrado_y_limites(self) -> None:
        """Errores de PDF y dependencia dejan manifiesto sin cobertura falsa."""
        corrupto = self.raiz / "corrupto.pdf"
        corrupto.write_bytes(b"%PDF-1.7\nfixture no valido")
        self.assertEqual(self.correr(self.config | {"pdf": str(corrupto)}), 1)
        _, m = self.ultima()
        self.assertIsNotNone(m["error_documento"])
        self.assertFalse(m["cobertura"]["completa"])
        cifrado = self.raiz / "cifrado.pdf"
        with fitz.open(self.original) as doc:
            doc.save(cifrado, encryption=fitz.PDF_ENCRYPT_AES_256,
                     user_pw="fixture", owner_pw="fixture-owner")
        self.assertEqual(self.correr(self.config | {"pdf": str(cifrado)}), 1)
        _, m = self.ultima()
        self.assertEqual(m["error_documento"], "pdf_cifrado")
        self.assertEqual(m["paginas"], [])
        with patch.object(pdf, "MAX_PAGINAS", 1):
            self.assertEqual(self.correr(), 1)
        _, m = self.ultima()
        self.assertEqual(m["cobertura"]["pendientes"], 2)
        self.assertEqual(m["cobertura"]["rango_sin_fichas"], [1, 2])
        with patch.object(pdf, "MAX_BYTES", 10), patch.object(vlm, "leer") as leer:
            self.assertEqual(self.correr(), 1)
            leer.assert_not_called()
        _, m = self.ultima()
        self.assertEqual(m["error_documento"], "limite_bytes_pdf")
        self.assertIsNone(m["total_paginas"])
        vacio = self.raiz / "vacio.pdf"
        vacio.write_bytes(b"")
        self.assertEqual(self.correr(self.config | {"pdf": str(vacio)}), 1)
        _, m = self.ultima()
        self.assertEqual(m["error_documento"], "pdf_vacio")
        self.assertIsNone(m["pdf"])
        with patch.object(pdf, "preparar_documento", side_effect=ImportError):
            self.assertEqual(self.correr(), 1)
        _, m = self.ultima()
        self.assertEqual(m["error_documento"], "dependencia_pymupdf_no_disponible")

    def test_configuracion_f5_rutas_y_colision(self) -> None:
        """Comprueba perfil nuevo, raíz externa, exclusión y CLI sin inferencia."""
        with patch.object(vlm, "api") as api:
            for cambios in ({"resultados": str(RAIZ)}, {"pdf": "relativo.pdf"},
                            {"dpi": 301}, {"pagina": 0}, {"inferir": "sí"},
                            {"vlm": {"modo": "automático"}}, {"vlm": {"texto": "ajeno"}}):
                self.assertEqual(self.correr(self.config | cambios), 2)
            otro = self.raiz / "otro-clon"
            otro.mkdir()
            (otro / ".git").mkdir()
            self.assertEqual(self.correr(self.config | {"resultados": str(otro)}), 2)
            destino = self.resultados / "existente"
            destino.mkdir()
            testigo = destino / "manifiesto.json"
            testigo.write_bytes(b"intacto")
            with patch.object(vlm, "nueva_corrida", return_value="existente"):
                self.assertEqual(self.correr(), 2)
            self.assertEqual(testigo.read_bytes(), b"intacto")
            api.assert_not_called()
        perfiles = json.loads((RAIZ / ".vscode/launch.json").read_text(encoding="utf-8"))
        nuevo, = [p for p in perfiles["configurations"] if p["name"] == "VLM-004 — preparar PDF"]
        self.assertEqual(nuevo["program"], "${workspaceFolder}/scripts/vlm_preparar_pdf.py")
        self.assertEqual(nuevo["cwd"], "${workspaceFolder}")
        self.assertNotIn("args", nuevo)
        ejemplo = json.loads((RAIZ / "configs/vlm-pdf.example.json").read_text(encoding="utf-8"))
        self.assertFalse(ejemplo["inferir"])
        self.assertEqual(ejemplo["dpi"], pdf.DPI)
        local = self.raiz / "local.json"
        local.write_text(json.dumps(self.config), encoding="utf-8")
        with patch.object(pdf, "CONFIG", local), patch.object(pdf, "ejecutar", return_value=0) as ejecutar:
            self.assertEqual(pdf.main([]), 0)
            ejecutar.assert_called_once_with(self.config)


if __name__ == "__main__":
    unittest.main()
