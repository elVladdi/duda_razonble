# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : lectura_office.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Leer partes internas DOCX y XLSX por sus relaciones y tipos de contenido.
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
# ENTRADAS       : ZIP OOXML en memoria y límites de lectura.
# SALIDAS        : Párrafos, tablas, imágenes y celdas con procedencia dentro del paquete.
# DEPENDENCIAS   : zipfile, ElementTree y el adaptador de imágenes local.
# RESTRICCIONES  : Sin extracción al disco, resolución de recursos externos ni evaluación de fórmulas.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Primera iteración ejecutable de E1.
# 2026-12-09  0.1.1     CODEX     AUD005-02: cuadrícula de Word y presencia de caché en Excel.
# =============================================================================
"""Lectura de valores OOXML tal como están almacenados, sin abrir aplicaciones Office."""

import io
import posixpath
import re
import zipfile
from collections.abc import Iterator
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from duda_razonable.lectura_base import Incidencia, Lectura, leer_imagen


class ArbolSeguro(ET.TreeBuilder):
    """Rechaza declaraciones de tipo antes de expandir entidades del documento."""

    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        """Interrumpe el análisis ante un DTD interno o externo."""
        raise Incidencia("dtd_no_admitido")


class Paquete:
    """Acceso exclusivamente por nombre interno con descompresión total acotada."""

    def __init__(self, archivo: zipfile.ZipFile, limite: int) -> None:
        """Comprueba el directorio central y descarta nombres duplicados o ambiguos."""
        self.archivo = archivo
        self.nombres = set(archivo.namelist())
        entradas = archivo.infolist()
        if len(entradas) > 10000 or sum(i.file_size for i in entradas) > limite:
            raise Incidencia("limite_descompresion")
        if len(entradas) != len(self.nombres):
            raise Incidencia("partes_duplicadas")
        self.cache: dict[str, bytes] = {}

    def bytes(self, nombre: str) -> bytes:
        """Lee una parte una vez, con la comprobación CRC de zipfile."""
        if nombre not in self.cache:
            self.cache[nombre] = self.archivo.read(nombre)
        return self.cache[nombre]

    def xml(self, nombre: str) -> ET.Element:
        """Analiza XML sin DTD, XInclude ni consultas fuera del paquete."""
        return ET.fromstring(self.bytes(nombre), parser=ET.XMLParser(target=ArbolSeguro()))

    def relaciones(self, parte: str) -> dict:
        """Resuelve únicamente destinos internos; un enlace externo queda sin destino."""
        carpeta, nombre = posixpath.split(parte)
        rels = posixpath.join(carpeta, "_rels", nombre + ".rels")
        resultado = {}
        if rels not in self.nombres:
            return resultado
        for relacion in self.xml(rels):
            objetivo = unquote(relacion.attrib["Target"])
            uri = urlsplit(objetivo)
            destino = None
            if (relacion.get("TargetMode", "Internal") == "Internal" and not uri.scheme
                    and not uri.netloc and "\\" not in objetivo):
                candidato = posixpath.normpath(posixpath.join(carpeta, uri.path)
                                              if not uri.path.startswith("/") else uri.path[1:])
                if ".." not in PurePosixPath(candidato).parts and candidato in self.nombres:
                    destino = candidato
            rid = relacion.attrib["Id"]
            if rid in resultado:
                raise Incidencia("relacion_ambigua")
            resultado[rid] = (relacion.attrib["Type"].rsplit("/", 1)[-1], destino)
        return resultado


def atributo(nodo: ET.Element, local: str) -> str | None:
    """Localiza un atributo con espacio de nombres por su nombre local."""
    return next((v for k, v in nodo.attrib.items() if k.endswith("}" + local)), None)


def texto_word(parrafo: ET.Element) -> str:
    """Conserva las secuencias de texto, tabulaciones y saltos explícitos."""
    fragmentos = []
    for nodo in parrafo.iter():
        nombre = nodo.tag.rsplit("}", 1)[-1]
        if nombre == "t":
            fragmentos.append(nodo.text or "")
        elif nombre in ("tab", "br", "cr"):
            fragmentos.append("\t" if nombre == "tab" else "\n")
    return "".join(fragmentos)


def medida_cuadricula(nodo: ET.Element, ruta: str, defecto: int) -> int | None:
    """Distingue una medida omitida de una duplicada, inválida o fuera del dominio."""
    medidas = nodo.findall(ruta)
    if not medidas:
        return defecto
    valor = atributo(medidas[0], "val") or ""
    if len(medidas) != 1 or not re.fullmatch(r"[+-]?[0-9]+", valor):
        return None
    try:
        numero = int(valor)
    except ValueError:
        return None
    return numero if numero >= defecto else None


def leer_word(paquete: Paquete, parte: str, lectura: Lectura) -> None:
    """Emite párrafos y tablas por orden XML, enlazando imágenes con el párrafo o celda."""
    rels = paquete.relaciones(parte)
    indices = {"p": 0, "tbl": 0}

    def recorrer(nodo: ET.Element, lugar: dict) -> None:
        """Visita contenedores conservando el localizador de cada celda y tabla anidada."""
        nombre = nodo.tag.rsplit("}", 1)[-1]
        if nombre == "p":
            indices["p"] += 1
            punto = lugar | {"parrafo": indices["p"]}
            lectura.bloque("docx_parrafo", punto, texto=texto_word(nodo))
            for figura in nodo.iter():
                tipo = figura.tag.rsplit("}", 1)[-1]
                if tipo not in ("blip", "imagedata"):
                    continue
                rid = atributo(figura, "embed") or atributo(figura, "id") or atributo(figura, "link")
                clase, destino = rels.get(rid, (None, None))
                sitio = punto | {"relacion": rid, "imagen": destino}
                if clase != "image" or destino is None:
                    lectura.incidencia("imagen_no_interna", sitio)
                    continue
                try:
                    leer_imagen(paquete.bytes(destino), lectura, sitio)
                except ImportError:
                    lectura.incidencia("dependencia_imagen_ausente", sitio)
                except MemoryError:
                    raise
                except Exception:
                    lectura.incidencia("imagen_no_legible", sitio)
        elif nombre == "tbl":
            indices["tbl"] += 1
            tabla = lugar | {"tabla": indices["tbl"]}
            filas = nodo.findall("{*}tr")
            # La matriz es la vista tabular; cada párrafo conserva además su localizador.
            lectura.bloque("docx_tabla", tabla, filas=[
                ["\n".join(texto_word(p) for p in celda.findall("{*}p")) for celda in fila.findall("{*}tc")]
                for fila in filas])
            for i, fila in enumerate(filas, 1):
                antes = medida_cuadricula(fila, "{*}trPr/{*}gridBefore", 0)
                columna = None if antes is None else antes + 1
                for j, celda in enumerate(fila.findall("{*}tc"), 1):
                    ancho = medida_cuadricula(celda, "{*}tcPr/{*}gridSpan", 1)
                    if ancho is None:
                        columna = None
                    recorrer(celda, tabla | {"fila": i, "celda_fisica": j, "columna": columna,
                                            "grid_span": ancho})
                    columna = columna + ancho if columna is not None and ancho is not None else None
        else:
            for hijo in nodo:
                recorrer(hijo, lugar)

    recorrer(paquete.xml(parte), {"parte": parte})


def cadena_excel(nodo: ET.Element) -> str:
    """Concatena texto simple o enriquecido omitiendo anotaciones fonéticas."""
    return "".join(t.text or "" for t in nodo.iterfind("{*}t")) + "".join(
        t.text or "" for t in nodo.iterfind("{*}r/{*}t"))


def celdas(hoja: ET.Element) -> Iterator[tuple[str, ET.Element]]:
    """Resuelve referencias explícitas e implícitas por el orden de filas y columnas OOXML."""
    fila = 0
    for elemento in hoja.iterfind("{*}sheetData/{*}row"):
        fila = int(elemento.get("r", str(fila + 1)))
        columna = 0
        for celda in elemento.findall("{*}c"):
            direccion = celda.get("r")
            if direccion is not None:
                partes = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})", direccion)
                if not partes:
                    raise ValueError("referencia de celda inválida")
                columna = 0
                for letra in partes[1]:
                    columna = columna * 26 + ord(letra) - ord("A") + 1
                fila = int(partes[2])
            else:
                columna += 1
                numero, letras = columna, ""
                while numero:
                    numero, resto = divmod(numero - 1, 26)
                    letras = chr(ord("A") + resto) + letras
                direccion = letras + str(fila)
            yield direccion, celda


def leer_excel(paquete: Paquete, parte: str, lectura: Lectura) -> None:
    """Lee todas las hojas y las celdas almacenadas, incluidas fórmulas y cachés."""
    rels = paquete.relaciones(parte)
    compartidas = []
    for tipo, destino in rels.values():
        if tipo == "sharedStrings" and destino:
            compartidas = [cadena_excel(n) for n in paquete.xml(destino).findall("{*}si")]
    for hoja in paquete.xml(parte).iterfind("{*}sheets/{*}sheet"):
        lugar = {"hoja": hoja.attrib["name"], "visibilidad": hoja.get("state", "visible")}
        tipo, ruta = rels.get(atributo(hoja, "id"), (None, None))
        lectura.bloque("xlsx_hoja", lugar)
        if not ruta or tipo != "worksheet":
            lectura.incidencia("tipo_hoja_no_legible", lugar)
            continue
        try:
            for direccion, celda in celdas(paquete.xml(ruta)):
                tipo = celda.get("t", "n")
                v = celda.find("{*}v")
                valor = v.text if v is not None else None
                f = celda.find("{*}f")
                registro = {"tipo_celda": tipo, "valor_xml": valor}
                if f is not None:
                    cache = "" if tipo == "str" and v is not None and valor is None else valor
                    if tipo == "n" and cache is not None and not cache.strip():
                        cache = None
                    registro.update(formula=f.text, atributos_formula=f.attrib,
                                    cache_presente=cache is not None, valor_cache=cache)
                if tipo == "s" and valor is not None:
                    if not valor.isdecimal() or int(valor) >= len(compartidas):
                        lectura.incidencia("indice_texto_invalido", lugar | {"celda": direccion})
                    else:
                        registro["texto"] = compartidas[int(valor)]
                elif tipo == "inlineStr":
                    inline = celda.find("{*}is")
                    registro["texto"] = cadena_excel(inline) if inline is not None else ""
                lectura.bloque("xlsx_celda", lugar | {"celda": direccion}, **registro)
        except (KeyError, ValueError, ET.ParseError, zipfile.BadZipFile):
            lectura.incidencia("hoja_ilegible", lugar)


def leer_zip(datos: bytes, lectura: Lectura) -> str | None:
    """Distingue las familias OOXML por la relación de inicio y el tipo de su parte."""
    with zipfile.ZipFile(io.BytesIO(datos)) as archivo:
        if any(i.flag_bits & 1 for i in archivo.infolist()):
            lectura.incidencia("zip_cifrado", {})
            return "protegido"
        paquete = Paquete(archivo, lectura.opciones.max_descomprimido)
        if "[Content_Types].xml" not in paquete.nombres or "_rels/.rels" not in paquete.nombres:
            lectura.incidencia("zip_sin_lector", {})
            return "no_soportado"
        tipos = {n.get("PartName", "").lstrip("/"): n.get("ContentType", "")
                 for n in paquete.xml("[Content_Types].xml").findall("{*}Override")}
        principales = [p for t, p in paquete.relaciones("").values() if t == "officeDocument" and p]
        if len(principales) != 1:
            raise Incidencia("parte_principal_ambigua")
        parte, = principales
        tipo = tipos.get(parte, "")
        if tipo.endswith("wordprocessingml.document.main+xml"):
            lectura.formato = "docx"
            with lectura.medir("docx"):
                leer_word(paquete, parte, lectura)
                for clase, ruta in paquete.relaciones(parte).values():
                    if ruta and clase in ("header", "footer", "footnotes", "endnotes"):
                        leer_word(paquete, ruta, lectura)
        elif tipo.endswith("spreadsheetml.sheet.main+xml"):
            lectura.formato = "xlsx"
            with lectura.medir("xlsx"):
                leer_excel(paquete, parte, lectura)
        else:
            lectura.formato = "pptx" if "presentationml" in tipo else "ooxml"
            lectura.incidencia("tipo_ooxml_sin_lector", {})
            return "no_soportado"
    return None
