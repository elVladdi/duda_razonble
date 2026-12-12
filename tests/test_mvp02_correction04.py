# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_mvp02_correction04.py
# COMPONENTE     : Pruebas focalizadas de mejoras 6–10
# OBJETIVO       : Verificar árboles, integración de cola y fidelidad de revisión.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-12
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.1.1
# TAREA          : MVP-02 corrección 04
# REQUERIMIENTOS : RF-01–16,47 (parcial)
# EXPERIMENTO    : E1–E4
# ENTRADAS       : Fixtures mínimos, cola real local y adaptadores PDF.
# SALIDAS        : Aserciones focalizadas.
# DEPENDENCIAS   : Biblioteca estándar y motores existentes.
# RESTRICCIONES  : Sin documentos reales ni instalación.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-12  0.1.0     CHATGPT   Pruebas de cinco mejoras.
# 2026-12-12  0.1.1     CHATGPT   AUDMVP02-04: segmentación conserva prioridad material.
# =============================================================================
"""Verifica exclusivamente mejoras 6–10 con entradas ficticias mínimas."""

import io
import json
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from duda_razonable import artefactos, cola, ingesta, lectura, lectura_base, lectura_pdf
from test_mvp02_correction02 import Pagina, OCR, objeto
from test_mvp02_correction03 import OCRPalabras, TEXTO, CATALOGO


class PruebasCorreccion04(unittest.TestCase):
    """Comprueba nombres, conservación, cola y revisión sin experimento de negocio."""

    def setUp(self) -> None:
        """Prepara raíces nuevas fuera del repositorio."""
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name).resolve()
        self.entrada = self.raiz / "cola"
        self.resultados = self.raiz / "r"
        self.resultados.mkdir()
        for nombre in cola.ESTADOS:
            (self.entrada / nombre).mkdir(parents=True)
        self.modulo = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experimento.py"))
        self.config = {"entrada": str(self.entrada), "resultados": str(self.resultados),
                       "catalogo": CATALOGO}

    def depositar(self, nombre: str, documentos: dict, estado: str = "Pendientes") -> Path:
        """Deposita copias ficticias completas."""
        caso = self.entrada / estado / nombre
        caso.mkdir()
        for relativo, datos in documentos.items():
            p = caso / relativo
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(datos)
        return caso

    def lote(self, etapa: str, **ajustes) -> tuple[int, dict]:
        """Ejecuta F5 programático y consulta su resumen privado."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            codigo = self.modulo["ejecutar"](self.config | {"etapa": etapa} | ajustes)
        self.assertNotIn(str(self.raiz), out.getvalue()+err.getvalue())
        ultimo = sorted((self.resultados / "MVP" / "lotes").glob("*.json"))[-1]
        return codigo, json.loads(ultimo.read_text(encoding="utf-8"))

    def datos(self, caso: str, etapa: str, corrida: str) -> Path:
        """Ubica corrida ficticia según contrato externo."""
        return self.resultados / "MVP" / "expedientes" / caso / etapa / corrida / "datos"

    def test_organizacion_integridad_y_descendientes(self) -> None:
        """Mismo nombre, rutas distintas, categorías explícitas y pares verificados."""
        documentos = {"comercial/uno/a.txt": TEXTO.encode(), "Comercial/dos/a.txt": TEXTO.encode(),
                      "Financiera/Contable/a.txt": TEXTO.encode(),
                      "otra/Comercializado.txt": TEXTO.encode()}
        # Evitar dos directorios solo distintos por caja en Windows.
        documentos["comercial/dos/a.txt"] = documentos.pop("Comercial/dos/a.txt")
        caso = self.depositar("Caso", documentos, "Procesados")
        codigo, lote = self.lote("e1")
        self.assertEqual(codigo, 0)
        datos = self.datos("Caso", "e1", lote["corrida"])
        resumen = json.loads((datos / "resumen.json").read_text(encoding="utf-8"))
        self.assertEqual(resumen["esquema"], artefactos.ESQUEMA)
        fichas = {f["archivo"]: f for f in resumen["inventario"]}
        self.assertEqual(fichas["comercial/uno/a.txt"]["json"], "Comercial/uno/a.txt.json")
        self.assertEqual(fichas["comercial/dos/a.txt"]["md"], "Comercial/dos/a.txt.md")
        self.assertEqual(fichas["Financiera/Contable/a.txt"]["asociaciones_evaluacion"],
                         ["Financiera", "Contable"])
        self.assertEqual(fichas["otra/Comercializado.txt"]["tipo_evaluacion"], "Sin_clasificar")
        self.assertTrue(all((datos / c).is_dir() for c in artefactos.CATEGORIAS))
        self.assertEqual(len(self.modulo["cargar_carpeta"](datos, "e1")), 4)
        codigo, descendientes = self.lote("bloque02")
        for etapa in ("e2", "e3", "e4"):
            d = self.datos("Caso", etapa, descendientes["corrida"])
            self.assertEqual(len(self.modulo["cargar_carpeta"](d, etapa)), 4)
            self.assertTrue((d / "Comercial/uno/a.txt.md").is_file())
            self.assertTrue((d / "Financiera/a.txt.json").is_file())
        self.assertTrue(all((caso / k).read_bytes() == v for k, v in documentos.items()))
        p = datos / fichas["comercial/uno/a.txt"]["md"]
        original = p.read_bytes()
        p.write_bytes(original+b" ")
        with self.assertRaises(ValueError):
            self.modulo["cargar_carpeta"](datos, "e1")
        p.write_bytes(original)
        p.unlink()
        with self.assertRaises(ValueError):
            self.modulo["cargar_carpeta"](datos, "e1")
        p.write_bytes(original)
        (datos / "Sin_clasificar" / "ajeno").mkdir()
        with self.assertRaises(ValueError):
            self.modulo["cargar_carpeta"](datos, "e1")
        (datos / "Sin_clasificar" / "ajeno").rmdir()
        resumen["inventario"][0]["json"] = "../fuera.json"
        (datos / "resumen.json").write_text(json.dumps(resumen), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.modulo["cargar_carpeta"](datos, "e1")

    def test_colisiones_y_historico(self) -> None:
        """Alternativas deterministas y carga numerada sin alterar sus huellas."""
        nombres = ["Comercial/a", "comercial/A", "Comercial/a.json/b",
                   "Comercial/"+"l"*220+".pdf", "Comercial/_alternos/a"]
        raiz = self.raiz / "corto"
        fichas = artefactos.planificar(raiz, nombres)
        self.assertEqual(fichas, artefactos.planificar(raiz, nombres))
        self.assertEqual(len({artefactos.clave(f["json"]) for f in fichas}), len(nombres))
        self.assertEqual(fichas[0]["json"], "Comercial/a.json")
        self.assertTrue(all(f["ajuste_nombre"] for f in fichas[1:]))
        for insegura in ("../fuera", "C:/fuera", "a//b", "a\\b", "CON"):
            with self.assertRaises(ValueError):
                artefactos.planificar(raiz, [insegura])
        caso = self.depositar("Viejo", {"a.txt": TEXTO.encode()}, "Procesados")
        viejo = self.raiz / "viejo"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(lectura.ejecutar(caso, viejo, lectura.Opciones()), 0)
        original = (viejo / "000001.json").read_bytes()
        digest = self.modulo["huella"](original)
        self.assertEqual(len(self.modulo["cargar_carpeta"](viejo, "e1", {"000001.json": digest})), 1)
        nuevo = self.raiz / "nuevo"
        self.modulo["etapa02"]("e2", {"e1": viejo}, nuevo, CATALOGO,
                               {"000001.json": digest}, organizado=True)
        self.assertTrue((nuevo / "Sin_clasificar/a.txt.json").is_file())
        self.assertEqual((viejo / "000001.json").read_bytes(), original)

    def test_integral_colision_error_vacio(self) -> None:
        """Solo recibe destinos efectivos del lote, no históricos ni errores."""
        self.depositar("Caso", {"viejo.txt": b"historico"}, "Procesados")
        self.depositar("Caso", {"Comercial/a.txt": TEXTO.encode()})
        self.depositar("Vacio", {})
        self.depositar("Inseguro", {".git/x": b"fixture"})
        codigo, lote = self.lote("integral")
        self.assertEqual(codigo, 1)
        self.assertEqual(lote["codigo_cola"], 1)
        self.assertEqual(lote["cola"]["cuentas"]["procesados_0"], 1)
        self.assertEqual(lote["cola"]["cuentas"]["errores"], 1)
        self.assertEqual(lote["cola"]["cuentas"]["intervencion"], 1)
        registro, = lote["expedientes"]
        destino = registro["expediente"]
        self.assertNotEqual(destino, "Caso")
        self.assertTrue((self.entrada / "Procesados" / destino / "Comercial/a.txt").is_file())
        self.assertTrue(Path(registro["recibo_cola"]).is_file())
        self.assertTrue((self.entrada / "Errores/Vacio").is_dir())
        self.assertTrue((self.entrada / "Pendientes/Inseguro").is_dir())
        self.assertEqual(set(registro["etapas"]), {"e1"})
        self.assertFalse((self.resultados / "MVP/expedientes/Caso").exists())
        # Retirar únicamente el fixture inseguro antes de comprobar cola vacía.
        (self.entrada / "Pendientes/Inseguro/.git/x").unlink()
        (self.entrada / "Pendientes/Inseguro/.git").rmdir()
        (self.entrada / "Pendientes/Inseguro").rmdir()
        codigo, vacio = self.lote("integral")
        self.assertEqual(codigo, 0)
        self.assertEqual(vacio["expedientes"], [])
        self.assertEqual(vacio["cola"]["cuentas"]["capturados"], 0)

    def test_cola_recuperacion_y_bloqueo(self) -> None:
        """Recuperación no relanza E1, error global bloquea, cola sola no lee."""
        self.depositar("Recuperar", {"a.txt": TEXTO.encode()})
        mover = cola.trasladar
        def interrumpir(origen, destino):
            """Interrumpe después del traslado verificado."""
            mover(origen, destino)
            raise KeyboardInterrupt
        args = cola.configurar_datos({k: self.config[k] for k in ("entrada", "resultados")})
        with patch.object(cola, "trasladar", side_effect=interrumpir):
            with self.assertRaises(KeyboardInterrupt):
                cola.ejecutar_configurado(*args)
        self.assertTrue((self.entrada / ".transaccion.json").exists())
        codigo, lote = self.lote("integral")
        self.assertEqual(codigo, 0)
        self.assertEqual(lote["expedientes"], [])
        self.assertTrue(lote["cola"]["recuperados"][0]["pendiente_e1"])
        self.assertFalse((self.entrada / ".transaccion.json").exists())
        self.depositar("Solo", {"a.txt": TEXTO.encode()})
        codigo, lote = self.lote("cola")
        self.assertEqual(codigo, 0)
        self.assertEqual(lote["expedientes"], [])
        self.assertTrue((self.entrada / "Procesados/Solo").exists())
        self.depositar("Bloqueado", {"a.txt": TEXTO.encode()})
        with patch.object(cola, "ejecutar_configurado", return_value=2), patch.object(
                lectura, "ejecutar", side_effect=AssertionError("no leer")):
            codigo, lote = self.lote("integral")
        self.assertEqual(codigo, 2)
        self.assertEqual(lote["expedientes"], [])
        with self.assertRaises(ValueError):
            self.modulo["ejecutar"](self.config | {"etapa": "integral", "hasta": "invalida"})
        self.assertTrue((self.entrada / "Pendientes/Bloqueado").exists())

    def test_geometria_contexto_y_discrepancia(self) -> None:
        """Deduplica contención exacta, no vecino; segmentación y cifras conservadas."""
        nativas = [objeto((30, 40, 50, 52)) | {"text": "100"},
                   objeto((48, 40, 60, 52)) | {"text": "USD"},
                   objeto((30, 60, 42, 70)) | {"text": "nota"},
                   objeto((43, 60, 60, 70)) | {"text": "fiscal"},
                   objeto((30, 80, 45, 90)) | {"text": "uno"},
                   objeto((48, 80, 63, 90)) | {"text": "dos"}]
        datos = [("100", (41, 43, 51, 49)), ("900", (34, 43, 44, 49)),
                 ("notafiscal", (30, 60, 60, 70)),
                 ("uno", (30, 92, 45, 102)), ("dos", (48, 92, 63, 102)),
                 ("nuevo", (75, 60, 85, 70))]
        for modo, origen in (("optimizado", (20, 30)), ("original", (10, 20))):
            lector = lectura_base.Lectura(lectura.Opciones(modo_ocr_pdf=modo), OCRPalabras(datos, origen))
            pagina = Pagina(TEXTO, [objeto((20, 30, 100, 110))], nativas)
            lectura_pdf.pagina_pdf(pagina, lector)
            textos = [b["texto"] for b in lector.bloques if b["metodo"] == "ocr"]
            self.assertNotIn("100", textos)
            self.assertTrue({"900", "notafiscal", "uno", "dos", "nuevo"} <= set(textos))
            self.assertEqual(lector.relaciones_ocr[0]["categoria"], "equivalencia_textual")
            self.assertEqual(lector.relaciones_ocr[0]["ocr"]["confianza"], 90)
            categorias = {i["localizador"].get("categoria_discrepancia") for i in lector.incidencias}
            self.assertTrue({"material", "linea_desplazada"} <= categorias)
            segmentadas = [i["localizador"] for i in lector.incidencias
                           if i["localizador"].get("relacion_discrepancia") == "segmentacion"]
            self.assertEqual(len(segmentadas), 1)
            self.assertEqual(segmentadas[0]["categoria_discrepancia"], "material")
            self.assertEqual([w["texto"] for w in segmentadas[0]["nativas"]], ["nota", "fiscal"])
            self.assertEqual(lector.resultado()["estado"], "parcial")

    def test_fondo_y_revision_agrupada(self) -> None:
        """Fondo opcional nunca borra advertencia; sello sigue examinado; JSON íntegro."""
        nativas = [objeto((12+i*8, 25, 19+i*8, 35)) | {"text": str(i)} for i in range(8)]
        pagina = Pagina(TEXTO, [objeto((10, 20, 110, 120)), objeto((30, 60, 50, 80))], nativas)
        ocr = OCR()
        lector = lectura_base.Lectura(lectura.Opciones(fondo_pdf="advertir_omitir"), ocr)
        lectura_pdf.pagina_pdf(pagina, lector)
        self.assertEqual(len(ocr.llamadas), 1)
        self.assertEqual(ocr.llamadas[0][:2], (40, 40))
        self.assertEqual(lector.resultado()["estado"], "parcial")
        self.assertTrue(any(i["localizador"].get("causa_region") == "fondo_candidato"
                            for i in lector.incidencias))
        for _ in range(5):
            lector.incidencia("conflicto_ocr_nativo", {"pagina": 1, "region": 2,
                               "categoria_discrepancia": "material", "ocr": {"texto": "DETALLE-FIXTURE"}})
        resultado = lector.resultado()
        grupos = lectura.grupos_revision(resultado)
        self.assertEqual(next(g for g in grupos if g["categoria"] == "material")["eventos"], 5)
        self.assertEqual(len(resultado["incidencias"]), 6)
        self.assertNotIn("DETALLE-FIXTURE", lectura.markdown(resultado))
        self.assertIn("DETALLE-FIXTURE", json.dumps(resultado))


if __name__ == "__main__":
    unittest.main()
