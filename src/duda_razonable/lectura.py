# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : lectura.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Ejecutar lectura experimental por contenido con salidas privadas por archivo.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.0
#
# TAREA          : DEV-005
# REQUERIMIENTOS : RF-06,09–11 (parcial)
# EXPERIMENTO    : E1
#
# ENTRADAS       : Carpeta documental absoluta, salida nueva y límites u opciones OCR.
# SALIDAS        : Markdown y JSON por archivo, resumen agregado y código 0, 1 o 2.
# DEPENDENCIAS   : Python 3.11, extra lectura y Tesseract local cuando se requiera OCR.
# RESTRICCIONES  : Sin red ni modificación de originales. Directorios bajo control exclusivo del operador.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Primera iteración ejecutable de E1.
# =============================================================================
"""Ejecutar con python -m duda_razonable.lectura --documentos DIR --salida DIR_NUEVO.

Cada analizador recibe bytes en un proceso desechable con plazo por documento.
El código 0 indica corrida completa, 1 incidencias y 2 fallo de infraestructura.
Los informes y temporales son privados. El operador controla las ACL de Windows.
"""

import codecs
import hashlib
import json
import multiprocessing
import os
import re
import stat
import sys
import tempfile
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

from duda_razonable import ingesta
from duda_razonable.lectura_base import (
    OCR,
    Incidencia,
    Lectura,
    Opciones,
    idiomas_validos,
    leer_imagen,
)
from duda_razonable.lectura_office import leer_zip
from duda_razonable.lectura_pdf import leer_pdf


def clasificar(datos: bytes) -> str:
    """Reconoce firmas y deja los candidatos sin firma para decodificación estricta."""
    if b"%PDF-" in datos[:1024] and datos[:datos.index(b"%PDF-")].strip() == b"":
        return "pdf"
    for firma, tipo in ((b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n\x1a\n", "png"),
                        (b"II*\x00", "tiff"), (b"MM\x00*", "tiff"),
                        (b"II+\x00", "tiff"), (b"MM\x00+", "tiff"),
                        (b"PK\x03\x04", "zip"), (b"PK\x05\x06", "zip"),
                        (b"{\\rtf", "rtf"), (b"GIF87a", "gif"), (b"GIF89a", "gif"),
                        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "ole")):
        if datos.startswith(firma):
            return tipo
    return "desconocido"


def analizar(datos: bytes, opciones: Opciones, ocr: OCR | None = None) -> dict:
    """Lee un archivo aislado y conserva evidencia ya obtenida si falla una parte."""
    lectura = Lectura(opciones, ocr)
    lectura.formato = clasificar(datos)
    estado = None
    try:
        if lectura.formato == "pdf":
            estado = leer_pdf(datos, lectura)
        elif lectura.formato in ("jpg", "png", "tiff"):
            leer_imagen(datos, lectura, {})
        elif lectura.formato == "zip":
            estado = leer_zip(datos, lectura)
        elif lectura.formato != "desconocido":
            estado = "no_soportado"
            lectura.incidencia("formato_sin_lector", {})
        else:
            with lectura.medir("txt"):
                texto = datos.decode(opciones.codificacion, errors="strict")
                if any(ord(c) < 32 and c not in "\r\n\t\f" for c in texto):
                    raise UnicodeError
                lectura.formato = "txt"
                lectura.bloque("txt", {"byte_inicio": 0, "byte_fin_exclusivo": len(datos)},
                               texto=texto, codificacion=opciones.codificacion)
    except UnicodeError:
        lectura.incidencia("contenido_o_codificacion_no_reconocidos", {})
        estado = "no_soportado" if lectura.formato == "desconocido" else "ilegible"
    except ImportError:
        lectura.incidencia("dependencia_ausente", {})
    except Incidencia as error:
        lectura.incidencia(str(error), {})
    except Exception:
        # Las bibliotecas pueden incluir texto o rutas en sus excepciones.
        lectura.incidencia("formato_danado_o_ilegible", {})
    return lectura.resultado(estado)


def enumerar(raiz: Path) -> list[Path]:
    """Valida la frontera completa antes de publicar; un árbol inseguro detiene la corrida."""
    archivos = []
    carpetas = [raiz]
    while carpetas:
        carpeta = carpetas.pop()
        ingesta.elemento_documental(carpeta, raiz)
        for ruta in carpeta.iterdir():
            ingesta.elemento_documental(ruta, raiz)
            info = ruta.lstat()
            if info.st_dev != raiz.stat().st_dev or os.path.ismount(ruta):
                raise ingesta.Seguridad("montaje no autorizado")
            if stat.S_ISDIR(info.st_mode):
                carpetas.append(ruta)
            elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                archivos.append(ruta)
            else:
                raise ingesta.Seguridad("entrada no regular o enlazada")
    return sorted(archivos, key=lambda p: p.relative_to(raiz).as_posix())


def copiar_bytes(ruta: Path, raiz: Path, limite: int) -> bytes:
    """Lee una única instantánea acotada y coteja identidad antes y después."""
    ingesta.elemento_documental(ruta, raiz)
    info = ruta.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ingesta.Seguridad("entrada insegura")
    if info.st_size > limite:
        raise Incidencia("limite_bytes")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(ruta, flags | getattr(os, "O_NONBLOCK", 0)), "rb") as f:
        abierto = os.fstat(f.fileno())
        # Windows 3.12 puede dar ctime distinto en stat y fstat. Contrastar
        # ctime dentro de cada API y verificar identidad física entre ambas.
        if (not os.path.samestat(info, abierto) or abierto.st_nlink != 1
                or not stat.S_ISREG(abierto.st_mode)
                or (info.st_size, info.st_mtime_ns) != (abierto.st_size, abierto.st_mtime_ns)):
            raise ingesta.Seguridad("archivo sustituido")
        datos = f.read(info.st_size + 1)
        ingesta.elemento_documental(ruta, raiz)
        if (len(datos) != info.st_size or ingesta.identidad(info) != ingesta.identidad(ruta.lstat())
                or ingesta.identidad(abierto) != ingesta.identidad(os.fstat(f.fileno()))):
            raise Incidencia("fuente_modificada")
    return datos


def trabajador(datos: bytes, opciones: Opciones, destino: Path, plazo: float) -> None:
    """Aísla diagnóstico nativo y serializa únicamente resultados en el temporal privado."""
    with open(os.devnull, "w") as silencio:
        for fd in (1, 2):
            os.dup2(silencio.fileno(), fd)
        # El subproceso OCR recibe el presupuesto restante del analizador.
        restante = max(0.0, plazo - time.monotonic() - 0.2)
        ingesta.escribir(destino, analizar(datos, replace(opciones, segundos=restante)))


def fallo(opciones: Opciones, causa: str, formato: str = "desconocido") -> dict:
    """Construye un resultado sin bloques ni información fabricada."""
    lectura = Lectura(opciones)
    lectura.formato = formato
    lectura.incidencia(causa, {})
    return lectura.resultado("limite" if causa.startswith("limite") else "ilegible")


def aislado(datos: bytes, opciones: Opciones, salida: Path) -> dict:
    """Impone el plazo incluso cuando una biblioteca nativa deja de responder."""
    with tempfile.TemporaryDirectory(dir=salida) as temporal:
        archivo = Path(temporal) / "resultado.json"
        plazo = time.monotonic() + opciones.segundos
        proceso = multiprocessing.get_context("spawn").Process(
            target=trabajador, args=(datos, opciones, archivo, plazo))
        proceso.start()
        try:
            proceso.join(max(0.0, plazo - time.monotonic()))
            if proceso.is_alive():
                return fallo(opciones, "limite_tiempo", clasificar(datos))
            if proceso.exitcode or not archivo.is_file():
                return fallo(opciones, "fallo_analizador", clasificar(datos))
            return json.loads(archivo.read_bytes())
        finally:
            if proceso.is_alive():
                proceso.kill()
                proceso.join()
            proceso.close()


def markdown(resultado: dict) -> str:
    """Muestra texto, tablas y localizadores literalmente en bloques de código inertes."""
    secciones = ["# Lectura documental", ""]
    for registro in [{k: v for k, v in resultado.items() if k != "bloques"}, *resultado["bloques"]]:
        metadatos = {k: v for k, v in registro.items() if k != "texto"}
        contenido = json.dumps(metadatos, ensure_ascii=False, indent=2)
        if "texto" in registro:
            contenido += "\n\n" + registro["texto"]
        mayor = max((len(m) for m in re.findall(r"\x60+", contenido)), default=0)
        cerca = chr(96) * max(3, mayor + 1)
        secciones.extend([cerca, contenido, cerca, ""])
    return "\n".join(secciones)


def ejecutar(documentos: Path, salida: Path, opciones: Opciones) -> int:
    """Genera dos archivos por entrada y publica el resumen agregado al finalizar."""
    raiz = ingesta.preparar(None, "E1", salida, None, documentos=documentos)
    salida = ingesta.comprobar_ruta(salida, nueva=True)
    for recurso in (opciones.tesseract, opciones.tessdata):
        if recurso is not None:
            canon = ingesta.comprobar_ruta(recurso, nueva=True)
            if ingesta.dentro(canon, raiz) or ingesta.dentro(canon, salida):
                raise ingesta.Seguridad("recurso OCR dentro de datos")
    if os.name == "nt" and opciones.tesseract and opciones.tesseract.suffix.lower() != ".exe":
        raise ingesta.Seguridad("Tesseract requiere ejecutable nativo")
    entradas = enumerar(raiz)
    salida.mkdir(mode=0o700)
    formatos, estados, metodos = Counter(), Counter(), Counter()
    tiempos, tiempos_metodos = Counter(), Counter()
    for n, ruta in enumerate(entradas, 1):
        inicio = time.monotonic()
        digest = None
        try:
            datos = copiar_bytes(ruta, raiz, opciones.max_bytes)
        except Incidencia as error:
            resultado = fallo(opciones, str(error))
        except OSError:
            resultado = fallo(opciones, "lectura_denegada")
        else:
            digest = hashlib.sha256(datos).hexdigest()
            resultado = aislado(datos, opciones, salida)
        duracion = time.monotonic() - inicio
        resultado.update(archivo=ruta.relative_to(raiz).as_posix(), sha256=digest, segundos=duracion)
        nombre = f"{n:06d}"
        ingesta.escribir(salida / (nombre + ".json"), resultado)
        with (salida / (nombre + ".md")).open("x", encoding="utf-8", errors="backslashreplace", newline="") as f:
            f.write(markdown(resultado))
        formatos[resultado["formato"]] += 1
        estados[resultado["estado"]] += 1
        tiempos[resultado["formato"]] += duracion
        metodos.update(resultado["segundos_por_metodo"].keys())
        tiempos_metodos.update(resultado["segundos_por_metodo"])
    resumen = dict(archivos=len(entradas), por_formato=formatos, por_estado=estados,
                   archivos_por_metodo=metodos, segundos_por_formato=tiempos,
                   segundos_por_metodo=tiempos_metodos)
    ingesta.escribir(salida / "resumen.json", resumen)
    print(json.dumps(resumen))
    return int(any(e != "leido" for e in estados))


def main(argv: list[str] | None = None) -> int:
    """Valida opciones y evita exponer rutas o excepciones de documentos en consola."""
    p = ingesta.ParserSeguro(description=__doc__, allow_abbrev=False)
    p.add_argument("--documentos", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    pred = Opciones()
    for clave in ("max_bytes", "max_descomprimido", "max_paginas", "max_pixeles", "segundos",
                  "min_caracteres"):
        p.add_argument("--" + clave.replace("_", "-"), type=int, default=getattr(pred, clave))
    p.add_argument("--codificacion", default=pred.codificacion)
    p.add_argument("--tesseract", type=Path)
    p.add_argument("--tessdata", type=Path)
    p.add_argument("--idiomas")
    args = vars(p.parse_args(argv))
    documentos, salida = args.pop("documentos"), args.pop("salida")
    try:
        opciones = Opciones(**args)
        if (any(type(v) is int and v < (0 if k == "min_caracteres" else 1)
                for k, v in args.items()) or (opciones.idiomas and not idiomas_validos(opciones.idiomas))):
            raise ValueError
        codecs.lookup(opciones.codificacion)
        return ejecutar(documentos, salida, opciones)
    except (ValueError, OSError, LookupError, OverflowError):
        print("Lectura detenida por parámetros, seguridad o acceso local.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
