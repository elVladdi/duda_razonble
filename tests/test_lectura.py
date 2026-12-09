# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_lectura.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Comprobar lectores E1 y aislamiento con entradas mínimas ficticias.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.1
#
# TAREA          : DEV-005
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
#
# ENTRADAS       : Bytes generados en memoria y carpetas temporales sin datos de expedientes.
# SALIDAS        : Aserciones de contenido, límites, privacidad e integridad.
# DEPENDENCIAS   : unittest y paquete local; extra lectura para PDF e imágenes.
# RESTRICCIONES  : El adaptador OCR de pruebas devuelve resultados prefijados, sin ejecutar modelos.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Primera iteración ejecutable de E1.
# 2026-12-09  0.1.1     CODEX     Regresiones focalizadas de contención Win32 y localizadores OOXML.
# =============================================================================
"""Pruebas focalizadas que también se pueden ejecutar con unittest discover."""

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from duda_razonable.lectura import JobWindows, aislado, analizar, main, trabajador
from duda_razonable.lectura_base import Opciones, Tesseract

PIL = find_spec("PIL") is not None
PDF = PIL and find_spec("pdfplumber") is not None and find_spec("pypdfium2") is not None
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def paquete(tipo: str, parte: str, xml: str, resto: dict) -> bytes:
    """Crea únicamente las partes necesarias para reconocer y leer el paquete mínimo."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'<Types><Override PartName="/{parte}" '
                   f'ContentType="application/vnd.openxmlformats-officedocument.{tipo}"/></Types>')
        z.writestr("_rels/.rels", f'<Relationships><Relationship Id="r1" '
                   f'Type="{R}/officeDocument" Target="{parte}"/></Relationships>')
        z.writestr(parte, xml)
        for nombre, datos in resto.items():
            z.writestr(nombre, datos)
    return buf.getvalue()


def pdf_minimo(imagen: bool, segunda_escaneada: bool = False) -> bytes:
    """Construye texto y cuadrícula, imagen opcional y una segunda página escaneada."""
    contenido = (b"BT /F1 12 Tf 15 160 Td (NATIVO 001) Tj ET\n"
                 b"20 60 m 100 60 l 20 80 m 100 80 l 20 100 m 100 100 l "
                 b"20 60 m 20 100 l 60 60 m 60 100 l 100 60 m 100 100 l S\n")
    if imagen:
        contenido += b"q 40 0 0 20 20 30 cm /Im Do Q\n"
    objetos = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] "
               b"/Resources << /Font << /F1 4 0 R >> /XObject << /Im 6 0 R >> >> /Contents 5 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Length %d >>\nstream\n" % len(contenido) + contenido + b"endstream",
               b"<< /Type /XObject /Subtype /Image /Width 1 /Height 1 /ColorSpace /DeviceGray "
               b"/BitsPerComponent 8 /Length 1 >>\nstream\n\x80\nendstream"]
    if segunda_escaneada:
        objetos[1] = b"<< /Type /Pages /Count 2 /Kids [3 0 R 7 0 R] >>"
        objetos.append(objetos[2].replace(b"/Contents 5 0 R", b"/Contents 8 0 R"))
        orden = b"q 40 0 0 20 20 30 cm /Im Do Q\n"
        objetos.append(b"<< /Length %d >>\nstream\n" % len(orden) + orden + b"endstream")
    datos = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objetos, 1):
        offsets.append(len(datos))
        datos.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(datos)
    datos.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        datos.extend(f"{offset:010} 00000 n \n".encode())
    datos.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return bytes(datos)


class OCRSimulado:
    """Devuelve palabras ficticias conocidas para comprobar localización y deduplicación."""

    def palabras(self, imagen, opciones: Opciones) -> list[dict]:
        """Las cajas grandes corresponden a la página de 200 puntos a 144 dpi."""
        cajas = [[32, 64, 80, 78], [54, 306, 90, 327]] if imagen.width == 400 else [[0, 0, 1, 1]]
        return [dict(texto=t, caja=c, confianza=87.5, idioma="spa", orden=[1, 1, 1, i])
                for i, (t, c) in enumerate(zip(["NATIVO", "002"], cajas), 1)]


def trabajador_fixture(datos, opciones, destino, plazo, barrera):
    """Reutiliza la barrera real; sustituye solo el analizador dentro del proceso spawn."""
    def auxiliar(contenido, configuracion):
        """Prueba una reserva acotada o inicia un descendiente Python inactivo."""
        if contenido == b"memoria":
            bytearray(128 * 2**20)
        elif contenido.startswith(b"pids:"):
            hijo = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
            marcador = Path(os.fsdecode(contenido[5:]))
            temporal = marcador.with_suffix(".tmp")
            temporal.write_text(f"{os.getpid()} {hijo.pid}", encoding="ascii")
            temporal.rename(marcador)
            hijo.wait()
        return analizar(contenido, configuracion)

    with patch("duda_razonable.lectura.analizar", auxiliar):
        trabajador(datos, opciones, destino, plazo, barrera)


class TestCorreccion01(unittest.TestCase):
    """Regresiones nuevas de AUD005-01 y AUD005-02."""

    @unittest.skipUnless(os.name == "nt", "requiere Job Object Win32")
    def test_terminacion_del_arbol(self) -> None:
        """Observa handles vivos de trabajador e hijo y comprueba ambos tras el plazo."""
        import _winapi

        with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as ejecutor:
            carpeta = Path(tmp)
            pids = carpeta / "pids"
            with patch("duda_razonable.lectura.trabajador", trabajador_fixture):
                futuro = ejecutor.submit(aislado, b"pids:" + os.fsencode(pids),
                                         Opciones(segundos=5), carpeta)
                limite = time.monotonic() + 5
                while not pids.exists() and not futuro.done() and time.monotonic() < limite:
                    time.sleep(0.02)
                self.assertTrue(pids.exists(), "el auxiliar no alcanzó la barrera abierta")
                handles = []
                try:
                    for pid in pids.read_text(encoding="ascii").split():
                        handle = _winapi.OpenProcess(0x00100000, False, int(pid))  # SYNCHRONIZE
                        handles.append(handle)
                        self.assertEqual(_winapi.WaitForSingleObject(handle, 0), 258)
                    self.assertEqual(futuro.result(timeout=12)["incidencias"][0]["causa"], "limite_tiempo")
                    for handle in handles:
                        self.assertEqual(_winapi.WaitForSingleObject(handle, 0), 0)
                finally:
                    for handle in handles:
                        _winapi.CloseHandle(handle)
            self.assertEqual(list(carpeta.iterdir()), [pids])

    @unittest.skipUnless(os.name == "nt", "requiere Job Object Win32")
    def test_cuota_efectiva_y_siguiente_archivo(self) -> None:
        """Una reserva de 128 MiB excede el job de 96 MiB; el archivo siguiente sí se lee."""
        with tempfile.TemporaryDirectory() as tmp:
            raiz, salida = Path(tmp) / "docs", Path(tmp) / "salida"
            raiz.mkdir()
            (raiz / "a").write_bytes(b"memoria")
            (raiz / "b").write_bytes(b"siguiente")
            with patch("duda_razonable.lectura.trabajador", trabajador_fixture):
                codigo = main(["--documentos", str(raiz), "--salida", str(salida), "--max-memoria-mb", "96"])
            self.assertEqual(codigo, 1)
            primero = json.loads((salida / "000001.json").read_bytes())
            self.assertEqual(primero["incidencias"][0]["causa"], "limite_memoria")
            self.assertEqual(json.loads((salida / "000002.json").read_bytes())["estado"], "leido")

    @unittest.skipUnless(os.name == "nt", "requiere Job Object Win32")
    def test_asignacion_fallida(self) -> None:
        """La denegación de asignación nunca abre el evento ni deja archivos temporales."""
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(JobWindows, "asignar", side_effect=OSError), \
                    patch("multiprocessing.synchronize.Event.set") as abrir:
                resultado = aislado(b"texto", Opciones(), Path(tmp))
            abrir.assert_not_called()
            self.assertEqual(resultado["incidencias"][0]["causa"], "contencion_no_disponible")
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_posiciones_word(self) -> None:
        """Conserva ordinal físico, columnas desplazadas y posición indeterminada."""
        xml = (f'<w:document xmlns:w="{W}"><w:body><w:tbl><w:tr>'
               '<w:trPr><w:gridBefore w:val="2"/></w:trPr>'
               '<w:tc><w:tcPr><w:gridSpan w:val="3"/></w:tcPr><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc>'
               '<w:tc><w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc>'
               '<w:tc><w:tcPr><w:gridSpan w:val="x"/></w:tcPr><w:p/></w:tc><w:tc><w:p/></w:tc>'
               '</w:tr><w:tr><w:trPr><w:gridBefore w:val="-1"/></w:trPr><w:tc><w:p/></w:tc>'
               '</w:tr></w:tbl></w:body></w:document>')
        resultado = analizar(paquete("wordprocessingml.document.main+xml", "word/d.xml", xml, {}), Opciones())
        parrafos = [b for b in resultado["bloques"] if b["metodo"] == "docx_parrafo"]
        self.assertEqual([p["texto"] for p in parrafos], ["A", "B", "", "", ""])
        self.assertEqual([(p["localizador"]["celda_fisica"], p["localizador"]["columna"])
                          for p in parrafos], [(1, 3), (2, 6), (3, None), (4, None), (1, None)])

    def test_cache_excel(self) -> None:
        """Distingue ausencia, vacío numérico, texto literal, cero y cadena vacía explícita."""
        libro = f'<workbook xmlns:r="{R}"><sheets><sheet name="Uno" r:id="a"/></sheets></workbook>'
        hoja = ('<worksheet><sheetData><row><c><f>1</f></c><c><f>2</f><v/></c>'
                '<c><f>3</f><v>3.00</v></c><c><f>4</f><v>0</v></c>'
                '<c t="str"><f>5</f><v/></c></row></sheetData></worksheet>')
        partes = {"xl/_rels/b.xml.rels": f'<Relationships><Relationship Id="a" Type="{R}/worksheet" '
                  'Target="s.xml"/></Relationships>', "xl/s.xml": hoja}
        r = analizar(paquete("spreadsheetml.sheet.main+xml", "xl/b.xml", libro, partes), Opciones())
        self.assertEqual([(c["cache_presente"], c["valor_cache"]) for c in r["bloques"]
                          if c["metodo"] == "xlsx_celda"],
                         [(False, None), (False, None), (True, "3.00"), (True, "0"), (True, "")])


class TestLectura(unittest.TestCase):
    """Comprueba la primera iteración sin acceder a modelos ni archivos institucionales."""

    def test_txt_y_binario(self) -> None:
        """Conserva codificación, espacios y saltos; señala datos binarios sin lector."""
        contenido = " á\t001,20\r\n\n"
        r = analizar(contenido.encode("cp1252"), Opciones(codificacion="cp1252"))
        self.assertEqual(r["bloques"][0]["texto"], contenido)
        self.assertEqual(analizar(b"\x00\x03", Opciones())["estado"], "no_soportado")
        self.assertEqual(analizar(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", Opciones())["formato"], "ole")
        self.assertEqual(analizar(b"{\\rtf1 texto}", Opciones())["estado"], "no_soportado")

    def test_plazo_del_analizador(self) -> None:
        """Un presupuesto agotado interrumpe el proceso y limpia los temporales privados."""
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp)
            r = aislado(b"abc", Opciones(segundos=0.00001), salida)
            self.assertEqual(r["estado"], "limite")
            self.assertEqual(r["incidencias"][0]["causa"], "limite_tiempo")
            self.assertEqual(list(salida.iterdir()), [])

    def test_excel(self) -> None:
        """Lee hoja oculta, texto compartido, fórmula con y sin caché y números literales."""
        hojas = '<sheet name="Uno" r:id="a"/><sheet name="Dos" state="hidden" r:id="b"/>'
        rels = "".join(f'<Relationship Id="{i}" Type="{R}/{t}" Target="{p}"/>'
                       for i, t, p in [("a", "worksheet", "a.xml"), ("b", "worksheet", "b.xml"),
                                       ("s", "sharedStrings", "s.xml")])
        def hoja(celdas: str) -> str:
            """Envuelve las celdas de una fila ficticia."""
            return f'<worksheet xmlns="{X}"><sheetData><row>{celdas}</row></sheetData></worksheet>'
        datos = paquete("spreadsheetml.sheet.main+xml", "xl/book.xml",
                        f'<workbook xmlns="{X}" xmlns:r="{R}"><sheets>{hojas}</sheets></workbook>',
                        {"xl/_rels/book.xml.rels": f"<Relationships>{rels}</Relationships>",
                         "xl/s.xml": "<sst><si><t> 01 </t></si></sst>",
                         "xl/a.xml": hoja('<c t="s"><v>0</v></c>'),
                         "xl/b.xml": hoja('<c r="A1"><f>1+1</f><v>2.00</v></c>'
                                          '<c r="A2"><f>NOW()</f></c>')})
        r = analizar(datos, Opciones())
        self.assertEqual(r["estado"], "leido")
        a, b, c = [v for v in r["bloques"] if v["metodo"] == "xlsx_celda"]
        self.assertEqual(a["texto"], " 01 ")
        self.assertEqual(a["localizador"]["celda"], "A1")
        self.assertEqual((b["formula"], b["valor_cache"]), ("1+1", "2.00"))
        self.assertEqual(b["localizador"], dict(hoja="Dos", visibilidad="hidden", celda="A1"))
        self.assertFalse(c["cache_presente"])

    def test_word_y_relaciones(self) -> None:
        """Conserva párrafos y tablas y registra enlaces de imagen sin abrir la red."""
        xml = (f'<document xmlns="{W}" xmlns:r="{R}"><body><p><r><t> 001</t><tab/><t>fin</t>'
               '</r><blip r:embed="imagen"/><blip r:link="fuera"/></p><tbl>'
               '<tr><tc><p><r><t>A</t></r></p></tc></tr></tbl></body></document>')
        rels = (f'<Relationships><Relationship Id="imagen" Type="{R}/image" Target="media/img"/>'
                f'<Relationship Id="fuera" Type="{R}/image" TargetMode="External" '
                'Target="https://example.invalid/archivo"/></Relationships>')
        datos = paquete("wordprocessingml.document.main+xml", "word/doc.xml", xml,
                        {"word/_rels/doc.xml.rels": rels, "word/media/img": b"imagen ficticia"})
        with patch("duda_razonable.lectura_office.leer_imagen") as leer:
            r = analizar(datos, Opciones())
        self.assertEqual(leer.call_count, 1)
        self.assertEqual(leer.call_args.args[0], b"imagen ficticia")
        self.assertEqual(r["bloques"][0]["texto"], " 001\tfin")
        self.assertEqual(r["bloques"][1]["filas"], [["A"]])
        self.assertEqual(r["bloques"][2]["localizador"]["columna"], 1)
        self.assertEqual(r["incidencias"][0]["causa"], "imagen_no_interna")

    def test_limites_zip_y_xml(self) -> None:
        """Un ZIP ordinario, PPTX, exceso descomprimido y DTD quedan explícitos."""
        datos = paquete("presentationml.presentation.main+xml", "ppt/p.xml", "<p/>", {})
        self.assertEqual(analizar(datos, Opciones())["formato"], "pptx")
        self.assertEqual(analizar(datos, Opciones(max_descomprimido=30))["incidencias"][0]["causa"],
                         "limite_descompresion")
        con_dtd = paquete("wordprocessingml.document.main+xml", "word/a.xml",
                          '<!DOCTYPE doc [<!ENTITY a "x">]><doc>&a;</doc>', {})
        self.assertEqual(analizar(con_dtd, Opciones())["incidencias"][0]["causa"], "dtd_no_admitido")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("otro", "txt")
        self.assertEqual(analizar(buf.getvalue(), Opciones())["estado"], "no_soportado")

    @unittest.skipUnless(PDF, "requiere el extra lectura")
    def test_pdf_nativo_y_mixto(self) -> None:
        """Comprueba cuadrícula, texto, imagen incrustada y eliminación del OCR superpuesto."""
        for mixto in (False, True):
            with self.subTest(mixto=mixto):
                r = analizar(pdf_minimo(mixto), Opciones(min_caracteres=2), OCRSimulado())
                self.assertEqual(r["estado"], "leido", r["incidencias"])
                self.assertEqual(r["bloques"][0]["texto"], "NATIVO 001")
                tabla, = [b for b in r["bloques"] if b["metodo"] == "pdf_tabla"]
                self.assertEqual(len(tabla["filas"]), 2)
                palabras = [b for b in r["bloques"] if b["metodo"] == "ocr"]
                self.assertEqual([p["texto"] for p in palabras], ["002"] if mixto else [])
                if mixto:
                    self.assertEqual(palabras[0]["localizador"]["pagina"], 1)
                    self.assertEqual(palabras[0]["localizador"]["caja_pt"], [27, 153, 45, 163.5])

    @unittest.skipUnless(PIL, "requiere Pillow")
    def test_imagenes_y_tsv(self) -> None:
        """Lee JPEG/PNG y dos cuadros TIFF, limita píxeles y explicita los recursos ausentes."""
        from PIL import Image

        img = Image.new("RGB", (3, 2))
        for formato in ("PNG", "JPEG", "TIFF"):
            buf = io.BytesIO()
            img.save(buf, format=formato, **({"save_all": True, "append_images": [img.copy()]}
                                             if formato == "TIFF" else {}))
            datos = buf.getvalue()
            r = analizar(datos, Opciones(), OCRSimulado())
            self.assertEqual([b["localizador"]["cuadro"] for b in r["bloques"]],
                             [1, 2] if formato == "TIFF" else [1])
            self.assertEqual(r["bloques"][0]["confianza"], 87.5)
            self.assertEqual(analizar(datos, Opciones())["incidencias"][0]["causa"], "recursos_ocr_ausentes")
            self.assertEqual(analizar(datos, Opciones(max_pixeles=5))["incidencias"][0]["causa"],
                             "limite_pixeles")
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            exe = carpeta / "simulado.exe"
            exe.touch()
            (carpeta / "spa.traineddata").touch()
            tsv = (b"level\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
                   b"5\t1\t2\t3\t4\t0\t1\t2\t1\t83.25\t0007\n")
            with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, tsv)) as lanzar:
                palabra, = Tesseract().palabras(img, Opciones(tesseract=exe, tessdata=carpeta))
            self.assertEqual(palabra, dict(texto="0007", caja=[0, 1, 2, 2], orden=[1, 2, 3, 4],
                                           confianza=83.25, idioma="spa"))
            self.assertFalse(lanzar.call_args.kwargs["shell"])

    @unittest.skipUnless(PDF, "requiere el extra lectura")
    def test_pdf_por_pagina_y_limites(self) -> None:
        """Elige OCR en la segunda página y conserva texto ante límites o recursos ausentes."""
        datos = pdf_minimo(False, segunda_escaneada=True)
        r = analizar(datos, Opciones(min_caracteres=1), OCRSimulado())
        self.assertEqual({b["localizador"]["pagina"] for b in r["bloques"] if b["metodo"] == "ocr"}, {2})
        for opciones, causa in [(Opciones(max_paginas=1), "limite_paginas"),
                                (Opciones(max_pixeles=10), "limite_pixeles"),
                                (Opciones(), "recursos_ocr_ausentes")]:
            r = analizar(datos, opciones)
            self.assertEqual(r["estado"], "parcial")
            self.assertIn(causa, [i["causa"] for i in r["incidencias"]])
            self.assertEqual(r["bloques"][0]["texto"], "NATIVO 001")

    def test_cli_y_aislamiento(self) -> None:
        """Procesa nombres arbitrarios, preserva originales, acota tamaño y rechaza solapes."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            raiz = base / "documentos"
            sub = raiz / "interior"
            sub.mkdir(parents=True)
            datos = b"texto privado 001\r\n"
            (sub / "foto.jpg").write_bytes(datos)
            (sub / "ilegible").write_bytes(b"\x00\xff")
            (raiz / "grande").write_bytes(b"z" * 33)
            salida = base / "salida"
            p = subprocess.run([sys.executable, "-m", "duda_razonable.lectura", "--documentos", raiz,
                                "--salida", salida, "--max-bytes", "32"], capture_output=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertNotIn(b"privado", p.stdout + p.stderr)
            self.assertNotIn(b"foto.jpg", p.stdout + p.stderr)
            resumen = json.loads(p.stdout)
            self.assertEqual(resumen["por_estado"], {"leido": 1, "limite": 1, "no_soportado": 1})
            informes = [json.loads(f.read_bytes()) for f in salida.glob("[0-9]*.json")]
            leido, = [r for r in informes if r["formato"] == "txt"]
            self.assertEqual(leido["sha256"], hashlib.sha256(datos).hexdigest())
            self.assertEqual(leido["bloques"][0]["texto"], datos.decode())
            self.assertEqual(len(list(salida.glob("*.md"))), 3)
            self.assertEqual((sub / "foto.jpg").read_bytes(), datos)
            for prohibido in (salida, sub / "nueva"):
                self.assertEqual(main(["--documentos", str(raiz), "--salida", str(prohibido)]), 2)
            os.link(sub / "foto.jpg", base / "alias")
            self.assertEqual(main(["--documentos", str(raiz), "--salida", str(base / "otra")]), 2)
            self.assertFalse((base / "otra").exists())


if __name__ == "__main__":
    unittest.main()
