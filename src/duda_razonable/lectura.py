# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : lectura.py
# COMPONENTE     : Lectura documental experimental
# OBJETIVO       : Ejecutar lectura experimental por contenido con salidas privadas por archivo.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX / CHATGPT
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.3.0
#
# TAREA          : DEV-005 / MVP-02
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
# 2026-12-09  0.1.1     CODEX     AUD005-01: contención Win32 del trabajador y sus descendientes.
# 2026-12-12  0.2.0     CHATGPT   TXT estricto, progreso y mediciones del padre.
# 2026-12-12  0.2.1     CHATGPT   Separa tiempo total del tiempo histórico de lectura.
# 2026-12-12  0.3.0     CHATGPT   MVP-02: árbol organizado y revisión agrupada.
# =============================================================================
"""Ejecutar con python -m duda_razonable.lectura --documentos DIR --salida DIR_NUEVO.

Cada analizador recibe bytes en un proceso desechable con plazo por documento.
El código 0 indica corrida completa, 1 incidencias y 2 fallo de infraestructura.
Los informes y temporales son privados. El operador controla las ACL de Windows.
"""

import codecs
import ctypes
import hashlib
import json
import multiprocessing
import os
import re
import stat
import sys
import tempfile
import time
import unicodedata
from collections import Counter
from dataclasses import replace
from multiprocessing.synchronize import Event
from pathlib import Path
from typing import Callable

from duda_razonable import artefactos, ingesta
from duda_razonable.lectura_base import (
    OCR,
    Incidencia,
    Lectura,
    Opciones,
    idiomas_validos,
    leer_imagen,
    validar_opciones,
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
    for firma in (b"\x7fELF", b"\x1f\x8b", b"Rar!\x1a\x07", b"7z\xbc\xaf\x27\x1c",
                  b"\x00\x00\x01\x00", b"\x00\x00\x00\x00"):
        if datos.startswith(firma):
            return "binario"
    return "desconocido"


def decodificar_txt(datos: bytes, codificacion: str) -> tuple[str, str, str]:
    """Decodifica estrictamente; BOM es evidencia, CP1252 es hipótesis textual."""
    if codificacion != "auto":
        codec = codecs.lookup(codificacion).name
        texto = datos.decode(codec, errors="strict")
        metodo = "explicita"
    elif datos.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        raise UnicodeError("UTF-32 no seleccionado")
    elif datos.startswith(codecs.BOM_UTF8):
        codec, metodo = "utf-8-sig", "bom"
        texto = datos.decode(codec, errors="strict")
    elif datos.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        codec, metodo = ("utf-16-le" if datos.startswith(codecs.BOM_UTF16_LE) else "utf-16-be"), "bom"
        texto = datos[2:].decode(codec, errors="strict")
    else:
        try:
            codec, metodo = "utf-8", "utf8_valido"
            texto = datos.decode(codec, errors="strict")
        except UnicodeError:
            codec, metodo = "cp1252", "heuristica_ambigua"
            texto = datos.decode(codec, errors="strict")
    # Rechazar nulos, controles C0/C1, sustitutos y caracteres no asignados.
    # No normalizar saltos, espacios ni caracteres observados.
    if any(unicodedata.category(c) in ("Cc", "Cs", "Cn") and c not in "\r\n\t\f" for c in texto):
        raise UnicodeError("controles no textuales")
    if metodo == "heuristica_ambigua":
        # Un binario imprimible puede ser indistinguible de texto. Exigir
        # evidencia alfanumérica y predominio de texto, no solo decodificabilidad.
        if (not any(c.isalpha() for c in texto) or
                sum(c.isalnum() or c.isspace() for c in texto) < .6 * len(texto)):
            raise UnicodeError("evidencia textual insuficiente")
    return texto, codec, metodo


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
                texto, codec, metodo = decodificar_txt(datos, opciones.codificacion)
                lectura.formato = "txt"
                lectura.bloque("txt", {"byte_inicio": 0, "byte_fin_exclusivo": len(datos)},
                               texto=texto, codificacion=codec, metodo_codificacion=metodo)
    except MemoryError:
        lectura.incidencia("limite_memoria", {"max_memoria_mb": opciones.max_memoria_mb})
        estado = "limite"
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


class LimpiezaIncierta(OSError):
    """Detiene el lote si no se certifica el fin del árbol de procesos."""


class LimitesBasicos(ctypes.Structure):
    """ABI de JOBOBJECT_BASIC_LIMIT_INFORMATION con tamaños nativos de puntero."""

    _fields_ = [("tiempos", ctypes.c_int64 * 2), ("LimitFlags", ctypes.c_uint32),
                ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                ("procesos", ctypes.c_uint32), ("afinidad", ctypes.c_size_t),
                ("prioridad", ctypes.c_uint32), ("planificacion", ctypes.c_uint32)]


class LimitesExtendidos(ctypes.Structure):
    """Clase 9: límites básicos, seis contadores de E/S y cuatro SIZE_T de memoria."""

    _fields_ = [("basicos", LimitesBasicos), ("io", ctypes.c_uint64 * 6),
                ("memoria_proceso", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("pico_proceso", ctypes.c_size_t), ("pico_job", ctypes.c_size_t)]


class Contabilidad(ctypes.Structure):
    """Clase 1: tiempos acumulados y contadores de procesos del job."""

    _fields_ = [("tiempos", ctypes.c_int64 * 4), ("fallos_pagina", ctypes.c_uint32),
                ("total", ctypes.c_uint32), ("activos", ctypes.c_uint32),
                ("terminados", ctypes.c_uint32)]


class JobWindows:
    """Job anónimo por archivo con cuota de memoria compartida y cierre de descendientes."""

    def __init__(self, mib: int) -> None:
        """Configura el job antes del spawn. NULL en seguridad crea un handle no heredable."""
        handle, ptr, dword = ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32
        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        for nombre, retorno, argumentos in (
            ("CreateJobObjectW", handle, [ptr, ctypes.c_wchar_p]),
            ("SetInformationJobObject", ctypes.c_int, [handle, ctypes.c_int, ptr, dword]),
            ("AssignProcessToJobObject", ctypes.c_int, [handle, handle]),
            ("TerminateJobObject", ctypes.c_int, [handle, dword]),
            ("QueryInformationJobObject", ctypes.c_int, [handle, ctypes.c_int, ptr, dword,
                                                         ctypes.POINTER(dword)]),
            ("CloseHandle", ctypes.c_int, [handle]),
        ):
            funcion = getattr(self.api, nombre)
            funcion.argtypes, funcion.restype = argumentos, retorno
        if not 0 < mib <= sys.maxsize // 2**20:
            raise ValueError("cuota de memoria inválida")
        limites = LimitesExtendidos()
        limites.basicos.LimitFlags = 0x200 | 0x2000  # JOB_MEMORY y KILL_ON_JOB_CLOSE; sin breakaway.
        limites.JobMemoryLimit = mib * 2**20
        self.handle = self.api.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError("creación del job fallida")
        if not self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(limites),
                                                ctypes.sizeof(limites)):
            self.cerrar()
            raise OSError("configuración del job fallida")

    def asignar(self, proceso: multiprocessing.Process) -> None:
        """Asocia el handle del proceso spawn mientras su barrera sigue cerrada."""
        if not self.api.AssignProcessToJobObject(self.handle, proceso.sentinel):
            raise OSError("asignación al job fallida")

    def cerrar(self) -> None:
        """Libera el único handle de propiedad del supervisor."""
        if not self.api.CloseHandle(self.handle):
            raise LimpiezaIncierta("cierre del job no certificado")

    def terminar(self) -> None:
        """Termina incluso descendientes huérfanos y espera hasta cinco segundos a activos=0."""
        try:
            if not self.api.TerminateJobObject(self.handle, 1):
                raise LimpiezaIncierta("terminación del job no certificada")
            limite = time.monotonic() + 5
            info = Contabilidad()
            while True:
                if not self.api.QueryInformationJobObject(self.handle, 1, ctypes.byref(info),
                                                          ctypes.sizeof(info), None):
                    raise LimpiezaIncierta("consulta del job fallida")
                if not info.activos:
                    return
                if time.monotonic() >= limite:
                    raise LimpiezaIncierta("job todavía activo")
                time.sleep(0.01)
        finally:
            self.cerrar()


def trabajador(datos: bytes, opciones: Opciones, destino: Path, plazo: float, barrera: Event) -> None:
    """Aísla diagnóstico nativo y serializa únicamente resultados en el temporal privado."""
    with open(os.devnull, "w") as silencio:
        for fd in (1, 2):
            os.dup2(silencio.fileno(), fd)
        if not barrera.wait(max(0.0, plazo - time.monotonic())) or time.monotonic() >= plazo:
            sys.exit(80)
        # El subproceso OCR recibe el presupuesto restante del analizador.
        restante = max(0.0, plazo - time.monotonic() - 0.2)
        try:
            ingesta.escribir(destino, analizar(datos, replace(opciones, segundos=restante)))
        except MemoryError:
            sys.exit(81)


def fallo(opciones: Opciones, causa: str, formato: str = "desconocido") -> dict:
    """Construye un resultado sin bloques ni información fabricada."""
    lectura = Lectura(opciones)
    lectura.formato = formato
    limites = {"limite_bytes": {"max_bytes": opciones.max_bytes},
               "limite_tiempo": {"segundos": opciones.segundos},
               "limite_memoria": {"max_memoria_mb": opciones.max_memoria_mb}}
    lectura.incidencia(causa, limites.get(causa, {}))
    return lectura.resultado("limite" if causa.startswith("limite") else "ilegible")


def aislado(datos: bytes, opciones: Opciones, salida: Path) -> dict:
    """Supervisa el plazo; en Windows impone además la cuota y limpieza de todo el job."""
    with tempfile.TemporaryDirectory(dir=salida) as temporal:
        archivo = Path(temporal) / "resultado.json"
        plazo = time.monotonic() + opciones.segundos
        contexto = multiprocessing.get_context("spawn")
        barrera = contexto.Event()
        proceso = contexto.Process(target=trabajador, args=(datos, opciones, archivo, plazo, barrera))
        job = None
        try:
            try:
                if os.name == "nt":
                    job = JobWindows(opciones.max_memoria_mb)
                proceso.start()
                if job is not None:
                    job.asignar(proceso)
            except LimpiezaIncierta:
                raise
            except OSError:
                return fallo(opciones, "contencion_no_disponible", clasificar(datos))
            barrera.set()
            proceso.join(max(0.0, plazo - time.monotonic()))
            if proceso.is_alive() or proceso.exitcode == 80:
                return fallo(opciones, "limite_tiempo", clasificar(datos))
            if proceso.exitcode == 81:
                return fallo(opciones, "limite_memoria", clasificar(datos))
            if proceso.exitcode or not archivo.is_file():
                return fallo(opciones, "fallo_analizador", clasificar(datos))
            return json.loads(archivo.read_bytes())
        finally:
            try:
                if job is not None:
                    job.terminar()
            finally:
                if proceso.pid is not None:
                    if proceso.is_alive():
                        proceso.kill()
                    proceso.join(5)
                    if proceso.exitcode is None:
                        raise LimpiezaIncierta("trabajador todavía activo")
                proceso.close()


def grupos_revision(resultado: dict) -> list[dict]:
    """Agrupa incidencias sin sustituir el detalle íntegro del JSON."""
    grupos = {}
    for i in resultado["incidencias"]:
        loc = i["localizador"]
        causa = i["causa"]
        categoria = ("cobertura" if causa == "cobertura_pdf_no_verificada" else
                     loc.get("categoria_discrepancia", "material") if causa in ("conflicto_ocr_nativo", "revision_ocr_nativo") else
                     "reconocimiento" if causa in ("ocr_sin_texto", "revision_ocr_nativo") else "otra")
        clave = (loc.get("pagina"), loc.get("region"), categoria, causa)
        g = grupos.setdefault(clave, {"pagina": clave[0], "region": clave[1],
                                      "categoria": categoria, "causa": causa, "eventos": 0})
        g["eventos"] += 1
    return sorted(grupos.values(), key=lambda g: (g["pagina"] or 0, g["region"] or 0,
                                                  g["categoria"], g["causa"]))


def markdown(resultado: dict) -> str:
    """Presenta texto y localizadores inertes; el detalle de revisión queda en JSON."""
    secciones = ["# Lectura documental", ""]
    cabecera = {k: v for k, v in resultado.items()
                if k not in ("bloques", "incidencias", "eventos_pdf", "relaciones_ocr")}
    cabecera["revision_agrupada"] = grupos_revision(resultado)
    for registro in [cabecera, *resultado["bloques"]]:
        metadatos = {k: v for k, v in registro.items() if k not in ("texto", "palabras")}
        contenido = json.dumps(metadatos, ensure_ascii=False, indent=2)
        if "texto" in registro:
            contenido += "\n\n" + registro["texto"]
        mayor = max((len(m) for m in re.findall(r"\x60+", contenido)), default=0)
        cerca = chr(96) * max(3, mayor + 1)
        secciones.extend([cerca, contenido, cerca, ""])
    secciones.append("Detalle íntegro de incidencias, palabras nativas y relaciones: consultar JSON asociado.")
    return "\n".join(secciones)


def mostrar_progreso(evento: dict, stream=None) -> None:
    """Imprime solo ordinales, estados, formatos y tiempos, nunca datos fuente."""
    tipo = evento["evento"]
    if tipo == "documento_inicio":
        mensaje = (f'Documento {evento["documento"]}/{evento["documentos"]} '
                   f'[{evento["formato"]}] en procesamiento; '
                   f'{evento["porcentaje"]:.0f}% terminados; {evento["segundos_expediente"]:.1f}s')
    elif tipo == "documento_fin":
        mensaje = (f'Documento {evento["documento"]}/{evento["documentos"]} '
                   f'[{evento["formato"]}] {evento["estado"]}; '
                   f'{evento["porcentaje"]:.0f}% terminados; {evento["segundos"]:.1f}s archivo; '
                   f'{evento["segundos_expediente"]:.1f}s expediente')
    else:
        return
    print(mensaje, file=stream or sys.stderr, flush=True)


def ejecutar(documentos: Path, salida: Path, opciones: Opciones,
             progreso: Callable[[dict], None] | None = None, *, organizado: bool = False) -> int:
    """Genera MD/JSON por entrada; comunica eventos del padre antes/después del trabajador."""
    validar_opciones(opciones)
    inicio_expediente = time.monotonic()
    emitir = progreso if progreso is not None else mostrar_progreso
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
    inventario = artefactos.planificar(salida, [p.relative_to(raiz).as_posix() for p in entradas]) if organizado else []
    salida.mkdir(mode=0o700)
    huellas = {}
    revision = []
    docs_causa, paginas_causa = Counter(), Counter()
    docs_categoria, paginas_categoria, eventos_categoria = Counter(), Counter(), Counter()
    if organizado:
        artefactos.crear_carpetas(salida, inventario)
    formatos, estados, metodos = Counter(), Counter(), Counter()
    tiempos, tiempos_metodos, tiempos_totales = Counter(), Counter(), Counter()
    causas, eventos_pdf, codificaciones, modos_codificacion = Counter(), Counter(), Counter(), Counter()
    omisiones_pdf = Counter()
    total = len(entradas)
    total_archivos = 0.0
    total_no_desglosado = 0.0
    for n, ruta in enumerate(entradas, 1):
        inicio = time.monotonic()
        digest = None
        base = {"documento": n, "documentos": total}
        try:
            datos = copiar_bytes(ruta, raiz, opciones.max_bytes)
        except Incidencia as error:
            resultado = fallo(opciones, str(error))
            datos = None
        except OSError:
            resultado = fallo(opciones, "lectura_denegada")
            datos = None
        formato = clasificar(datos) if datos is not None else "desconocido"
        emitir(base | {"evento": "documento_inicio", "formato": formato,
                       "porcentaje": 100 * (n-1) / total,
                       "segundos_expediente": time.monotonic() - inicio_expediente})
        if datos is not None:
            digest = hashlib.sha256(datos).hexdigest()
            resultado = aislado(datos, opciones, salida)
        # El JSON conserva el significado previo de segundos: hasta fin de lectura.
        duracion = time.monotonic() - inicio
        resultado.update(archivo=ruta.relative_to(raiz).as_posix(), sha256=digest, segundos=duracion)
        grupos = grupos_revision(resultado)
        docs_causa.update({g["causa"] for g in grupos})
        paginas_causa.update(c for c, _ in {(g["causa"], g["pagina"]) for g in grupos if g["pagina"] is not None})
        docs_categoria.update({g["categoria"] for g in grupos})
        paginas_categoria.update(c for c, _ in {(g["categoria"], g["pagina"]) for g in grupos if g["pagina"] is not None})
        for g in grupos:
            eventos_categoria[g["categoria"]] += g["eventos"]
        if grupos:
            revision.append({"ordinal": n, "grupos": grupos})
        if organizado:
            huellas.update(artefactos.escribir_par(salida, inventario[n-1], resultado, markdown))
        else:
            nombre = f"{n:06d}"
            ingesta.escribir(salida / (nombre + ".json"), resultado)
            with (salida / (nombre + ".md")).open("x", encoding="utf-8", errors="backslashreplace", newline="") as f:
                f.write(markdown(resultado))
        duracion_total = time.monotonic() - inicio
        medidos = resultado["segundos_por_metodo"]
        no_desglosado = max(0.0, duracion_total - sum(medidos.values()))
        total_archivos += duracion_total
        total_no_desglosado += no_desglosado
        formatos[resultado["formato"]] += 1
        estados[resultado["estado"]] += 1
        tiempos[resultado["formato"]] += duracion
        tiempos_totales[resultado["formato"]] += duracion_total
        metodos.update(medidos.keys())
        tiempos_metodos.update(medidos)
        por_causa = Counter(i["causa"] for i in resultado["incidencias"])
        pdf = Counter(i["evento"] for i in resultado.get("eventos_pdf", []))
        omisiones = Counter(i["causa"] for i in resultado.get("eventos_pdf", []) if "causa" in i)
        cod = Counter(b["codificacion"] for b in resultado["bloques"] if b["metodo"] == "txt")
        modos = Counter(b["metodo_codificacion"] for b in resultado["bloques"]
                        if b["metodo"] == "txt" and "metodo_codificacion" in b)
        causas.update(por_causa)
        eventos_pdf.update(pdf)
        omisiones_pdf.update(omisiones)
        codificaciones.update(cod)
        modos_codificacion.update(modos)
        emitir(base | {"evento": "documento_fin", "formato": resultado["formato"],
                       "estado": resultado["estado"], "porcentaje": 100 * n / total,
                       "segundos": duracion_total, "segundos_expediente": time.monotonic()-inicio_expediente,
                       "segundos_por_metodo": medidos, "segundos_no_desglosados": no_desglosado,
                       "por_causa": por_causa, "eventos_pdf": pdf, "omisiones_pdf": omisiones,
                       "codificaciones": cod, "metodos_codificacion": modos})
    resumen = dict(archivos=total, por_formato=formatos, por_estado=estados,
                   archivos_por_metodo=metodos, segundos_por_formato=tiempos,
                   segundos_por_metodo=tiempos_metodos, segundos_totales_por_formato=tiempos_totales,
                   por_causa=causas,
                   eventos_pdf=eventos_pdf, omisiones_pdf=omisiones_pdf, codificaciones=codificaciones,
                   metodos_codificacion=modos_codificacion, segundos_archivos=total_archivos,
                   segundos_no_desglosados=total_no_desglosado,
                   segundos_expediente=time.monotonic()-inicio_expediente,
                   opciones_lectura={k: getattr(opciones, k) for k in (
                       "max_bytes", "max_descomprimido", "max_paginas", "max_pixeles", "segundos",
                       "min_caracteres", "max_memoria_mb", "codificacion", "modo_ocr_pdf",
                       "dpi_pdf", "dpi_min_pdf", "adorno_pt", "adorno_px", "fondo_pdf", "idiomas")})
    resumen.update(documentos_por_causa=docs_causa, paginas_por_causa=paginas_causa,
                   documentos_revision=len(revision), documentos_por_categoria_revision=docs_categoria,
                   paginas_por_categoria_revision=paginas_categoria, eventos_por_categoria_revision=eventos_categoria)
    if organizado:
        with (salida / "revision.md").open("x", encoding="utf-8") as f:
            f.write("# Revisión documental por ordinal, página y región\n\n")
            f.write("| Documento | Página | Región | Categoría | Causa | Eventos |\n")
            f.write("|---:|---:|---:|---|---|---:|\n")
            for doc in revision:
                for g in doc["grupos"]:
                    f.write(f'| {doc["ordinal"]} | {g["pagina"]} | {g["region"]} | {g["categoria"]} | {g["causa"]} | {g["eventos"]} |\n')
        huellas["revision.md"] = artefactos.digest(salida / "revision.md")
        resumen.update(esquema=artefactos.ESQUEMA, inventario=inventario, huellas=huellas)
    ingesta.escribir(salida / "resumen.json", resumen)
    print(json.dumps({k: v for k, v in resumen.items() if k not in ("inventario", "huellas")}), flush=True)
    return int(any(e != "leido" for e in estados))


def main(argv: list[str] | None = None) -> int:
    """Valida opciones y evita exponer rutas o excepciones de documentos en consola."""
    p = ingesta.ParserSeguro(description=__doc__, allow_abbrev=False)
    p.add_argument("--documentos", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    pred = Opciones()
    for clave in ("max_bytes", "max_descomprimido", "max_paginas", "max_pixeles", "segundos",
                  "min_caracteres", "max_memoria_mb", "dpi_pdf", "dpi_min_pdf", "adorno_pt", "adorno_px"):
        p.add_argument("--" + clave.replace("_", "-"), type=int, default=getattr(pred, clave))
    p.add_argument("--codificacion", default=pred.codificacion)
    p.add_argument("--fondo-pdf", choices=("examinar", "advertir_omitir"), default=pred.fondo_pdf)
    p.add_argument("--modo-ocr-pdf", choices=("optimizado", "original"), default=pred.modo_ocr_pdf)
    p.add_argument("--tesseract", type=Path)
    p.add_argument("--tessdata", type=Path)
    p.add_argument("--idiomas")
    args = vars(p.parse_args(argv))
    documentos, salida = args.pop("documentos"), args.pop("salida")
    try:
        opciones = Opciones(**args)
        validar_opciones(opciones)
        return ejecutar(documentos, salida, opciones)
    except LimpiezaIncierta:
        print("Lectura detenida: limpieza de procesos no certificada.", file=sys.stderr)
        return 2
    except (ValueError, OSError, LookupError, OverflowError):
        print("Lectura detenida por parámetros, seguridad o acceso local.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
