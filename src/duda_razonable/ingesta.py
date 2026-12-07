# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : ingesta.py
# COMPONENTE     : Ingesta documental local
# OBJETIVO       : Inventariar archivos y comparar instantáneas sin extracción.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.2
# TAREA          : DEV-004
# REQUERIMIENTOS : RF-01–06,42,51 (parcial)
# EXPERIMENTO    : No aplica
# ENTRADAS       : Raíz externa, expediente, salida nueva y límites.
# SALIDAS        : Inventario privado, manifiesto y resumen agregado.
# DEPENDENCIAS   : Biblioteca estándar Python 3.11; pytest para pruebas.
# RESTRICCIONES  : Solo carpetas externas autorizadas, sin red ni extracción.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CHATGPT   Implementación inicial.
# 2026-12-07  0.1.1     CHATGPT   Normalización y límites de rutas; manifiesto final.
# 2026-12-07  0.1.2     CHATGPT   Protección de copias sin Git e identidad separada.
# =============================================================================
"""Ingesta local de solo lectura; CLI offline y códigos 0, 1 o 2.

El operador garantiza almacenamiento y permisos autorizados y ausencia de
modificación concurrente hostil. No se interpreta contenido documental.
"""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from duda_razonable import __version__
from duda_razonable.contratos import (
    VERSION,
    Documento,
    Expediente,
    identificador,
    identificador_archivo,
    validar_expediente,
)

MOTOR = "ingesta-1.0.0"
BLOQUE = 1024 * 1024


class Seguridad(ValueError):
    """Violación estructural que impide publicar un inventario."""


def es_enlace(info: os.stat_result) -> bool:
    """Detecta enlaces POSIX y cualquier reparse point en Windows."""
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def comprobar_ruta(ruta: Path, nueva: bool = False) -> Path:
    """Exige ruta absoluta sin ascensos ni enlaces en ningún componente existente."""
    if not ruta.is_absolute() or ".." in ruta.parts:
        raise Seguridad("ruta inválida")
    if os.name == "nt":
        # No admitir UNC, rutas de dispositivo, ADS ni alias de puntos/espacios.
        if not re.fullmatch(r"[A-Za-z]:", ruta.drive):
            raise Seguridad("unidad no local")
        for nombre in ruta.parts[1:]:
            if ":" in nombre or nombre.endswith((".", " ")):
                raise Seguridad("componente de ruta ambiguo")
        import ctypes

        if ctypes.windll.kernel32.GetDriveTypeW(ruta.anchor) not in (2, 3, 6):
            raise Seguridad("unidad no local")
    for parte in reversed((ruta, *ruta.parents)):
        try:
            info = parte.lstat()
        except FileNotFoundError:
            if nueva and parte == ruta:
                continue
            raise Seguridad("ruta inexistente") from None
        if es_enlace(info):
            raise Seguridad("enlace o reparse point")
        if parte != ruta and not stat.S_ISDIR(info.st_mode):
            raise Seguridad("ancestro no directorio")
    # Resolver alias de nombre corto y normalizar la capitalización antes de comparar.
    return ruta.resolve(strict=not nueva)


def dentro(ruta: Path, raiz: Path) -> bool:
    """Compara rutas absolutas con semántica de la plataforma."""
    return ruta == raiz or ruta.is_relative_to(raiz)


def es_clon(ruta: Path) -> bool:
    """Reconoce Git y copias de código restauradas sin metadatos Git."""
    return (ruta / ".git").exists() or (
        (ruta / "pyproject.toml").is_file()
        and (ruta / "src" / "duda_razonable").is_dir()
    )


def fuera_clon(ruta: Path) -> None:
    """Rechaza rutas bajo un checkout y solapamientos con el clon activo."""
    for origen in (Path.cwd(), Path(__file__).resolve()):
        for padre in (origen, *origen.parents):
            if es_clon(padre) and (dentro(ruta, padre) or dentro(padre, ruta)):
                raise Seguridad("ruta solapada con clon")
    for padre in (ruta, *ruta.parents):
        if es_clon(padre):
            raise Seguridad("ruta dentro de clon")


def preparar(raiz: Path, expediente: str, salida: Path, anterior: Path | None) -> Path:
    """Comprueba aislamiento y colisiones antes de cualquier escritura."""
    if not re.fullmatch(r"EXP-00[1-4]", expediente):
        raise Seguridad("expediente inválido")
    raiz = comprobar_ruta(raiz)
    salida = comprobar_ruta(salida, nueva=True)
    fuera_clon(raiz)
    fuera_clon(salida)
    if not raiz.is_dir() or salida.exists() or dentro(salida, raiz) or dentro(raiz, salida):
        raise Seguridad("entrada y salida incompatibles")
    documentos = comprobar_ruta(raiz / expediente / "documentos")
    if not documentos.is_dir():
        raise Seguridad("documentos no es directorio")
    if anterior is not None:
        anterior = comprobar_ruta(anterior)
        fuera_clon(anterior)
        if (dentro(anterior, raiz) or dentro(anterior, salida)
                or not anterior.is_file() or anterior.lstat().st_nlink != 1):
            raise Seguridad("inventario anterior inseguro")
    return documentos


class AccesoDocumental(Protocol):
    """Interfaz de acceso reemplazable; no presupone API ni almacenamiento remoto."""

    def inventariar(self, expediente: str) -> list[Documento]:
        """Devuelve metadatos de cada ocurrencia del expediente seleccionado."""
        ...


def tipo_archivo(extension: str, cabecera: bytes) -> tuple[str, str, str]:
    """Determina candidato por firma mínima o extensión; no valida estructura."""
    if cabecera.startswith(b"%PDF-"):
        return "pdf", "inventariado", "firma_pdf_presente_no_validacion_estructural"
    if extension == ".pdf":
        return "pdf", "firma_invalida", "firma_pdf_ausente"
    if cabecera.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        tipo = "office" if extension in (".docx", ".xlsx", ".pptx") else "zip"
        return tipo, "no_soportado", "contenedor_no_inspeccionado"
    if cabecera.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        return "imagen", "no_soportado", "imagen_no_inspeccionada"
    if extension == ".txt":
        return "txt", "inventariado", "candidato_por_extension_sin_decodificar"
    tipo = {
        ".zip": "zip", ".doc": "office", ".docx": "office", ".xls": "office",
        ".xlsx": "office", ".pptx": "office", ".png": "imagen", ".jpg": "imagen",
        ".jpeg": "imagen", ".tif": "imagen", ".tiff": "imagen",
    }.get(extension, "desconocido")
    return tipo, "no_soportado", "formato_no_inspeccionado"


def identidad(info: os.stat_result) -> tuple[int, int, int, int, int]:
    """Identidad y metadatos para detectar sustitución o modificación observable."""
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class AccesoLocal:
    """Adaptador local limitado; el recorrido no sigue enlaces ni archivos especiales."""

    def __init__(self, documentos: Path, max_entradas: int, max_bytes: int,
                 max_total: int, max_profundidad: int) -> None:
        """Recibe directorio validado y límites positivos de trabajo en bytes y entradas."""
        self.documentos = documentos
        self.max_entradas = max_entradas
        self.max_bytes = max_bytes
        self.max_total = max_total
        self.max_profundidad = max_profundidad
        self.leidos = 0

    def archivo(self, ruta: Path, expediente: str, info: os.stat_result) -> Documento:
        """Calcula hash streaming y registra motivos sin exponer errores del sistema."""
        relativa = ruta.relative_to(self.documentos).as_posix()
        id_doc = identificador(expediente, relativa)
        extension = ruta.suffix.lower()
        tipo, _, _ = tipo_archivo(extension, b"")
        doc: Documento = {
            "id": id_doc, "ruta": relativa, "archivo_id": identificador_archivo(expediente, relativa), "version_id": None,
            "sha256": None, "tamano": info.st_size, "extension": extension,
            "tipo": tipo, "estado": "no_legible", "motivo": "lectura_fallida",
            "fecha_modificacion_ns": info.st_mtime_ns if info.st_mtime_ns >= 0 else None,
        }
        if info.st_nlink != 1:
            raise Seguridad("archivo con enlaces duros")
        if info.st_size > self.max_bytes or self.leidos + info.st_size > self.max_total:
            doc.update(estado="limite", motivo="limite_bytes")
            return doc
        try:
            comprobar_ruta(ruta)
            flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
            flags |= getattr(os, "O_NONBLOCK", 0)
            fd = os.open(ruta, flags)
            with os.fdopen(fd, "rb") as archivo:
                abierto = os.fstat(archivo.fileno())
                if not stat.S_ISREG(abierto.st_mode) or identidad(abierto) != identidad(info):
                    raise Seguridad("archivo sustituido")
                if abierto.st_nlink != 1:
                    raise Seguridad("archivo con enlaces duros")
                h = hashlib.sha256()
                cabecera = b""
                cantidad = 0
                while True:
                    bloque = archivo.read(min(BLOQUE, self.max_bytes - cantidad + 1,
                                              self.max_total - self.leidos + 1))
                    if not bloque:
                        break
                    cantidad += len(bloque)
                    self.leidos += len(bloque)
                    if cantidad > self.max_bytes or self.leidos > self.max_total:
                        doc.update(estado="limite", motivo="limite_durante_lectura")
                        return doc
                    if not cabecera:
                        cabecera = bloque[:16]
                    h.update(bloque)
                final = os.fstat(archivo.fileno())
            comprobar_ruta(ruta)
            if (identidad(final) != identidad(info) or identidad(ruta.lstat()) != identidad(info)
                    or cantidad != info.st_size):
                doc.update(estado="modificado", motivo="cambio_durante_lectura")
                return doc
        except OSError:
            return doc
        digest = h.hexdigest()
        tipo, estado, motivo = tipo_archivo(extension, cabecera)
        doc.update(sha256=digest, version_id=digest, tipo=tipo, estado=estado, motivo=motivo)
        return doc

    def inventariar(self, expediente: str) -> list[Documento]:
        """Recorre en orden estable; fallos de enumeración o enlaces abortan cerradamente."""
        resultado = []
        pendientes = [(self.documentos, 0)]
        entradas = 0
        self.leidos = 0
        while pendientes:
            carpeta, profundidad = pendientes.pop()
            comprobar_ruta(carpeta)
            if profundidad > self.max_profundidad:
                raise Seguridad("límite de profundidad")
            hijos = []
            with os.scandir(carpeta) as iterador:
                for entrada in iterador:
                    entradas += 1
                    if entradas > self.max_entradas:
                        raise Seguridad("límite de entradas")
                    hijos.append(Path(entrada.path))
            for ruta in sorted(hijos, key=lambda p: p.name):
                try:
                    info = ruta.lstat()
                except OSError:
                    # Sin stat no se puede distinguir directorio, enlace o archivo.
                    raise Seguridad("entrada no verificable") from None
                if es_enlace(info):
                    raise Seguridad("enlace dentro de expediente")
                if stat.S_ISDIR(info.st_mode):
                    pendientes.append((ruta, profundidad + 1))
                elif stat.S_ISREG(info.st_mode):
                    resultado.append(self.archivo(ruta, expediente, info))
                else:
                    raise Seguridad("entrada especial")
        return sorted(resultado, key=lambda d: d["ruta"])


def crear_inventario(acceso: AccesoDocumental, expediente: str) -> Expediente:
    """Construye el contrato validado y conserva todas las ocurrencias duplicadas."""
    docs = acceso.inventariar(expediente)
    grupos: dict[str, list[str]] = {}
    for doc in docs:
        if doc["sha256"] is not None:
            grupos.setdefault(doc["sha256"], []).append(doc["id"])
    exp = {
        "schema_version": VERSION, "expediente_id": expediente, "dam": None,
        "documentos": docs, "duplicados": [
            {"sha256": h, "documentos": sorted(ids)}
            for h, ids in sorted(grupos.items()) if len(ids) > 1
        ], "campos": [], "hallazgos": [], "pagos": [],
    }
    return validar_expediente(exp)


def comparar(actual: Expediente, anterior: Expediente | None) -> dict[str, list[str]]:
    """Compara snapshots; sin hash suficiente la coincidencia es indeterminada."""
    cambios: dict[str, list[str]] = {
        k: [] for k in ("nuevo", "retirado", "modificado", "igual", "indeterminado")
    }
    if anterior is None:
        return cambios
    if actual["expediente_id"] != anterior["expediente_id"]:
        raise Seguridad("cruce de expedientes")
    a = {d["id"]: d for d in actual["documentos"]}
    b = {d["id"]: d for d in anterior["documentos"]}
    for clave in sorted(a.keys() | b.keys()):
        if clave not in b:
            estado = "nuevo"
        elif clave not in a:
            estado = "retirado"
        elif a[clave]["sha256"] is None or b[clave]["sha256"] is None:
            estado = "indeterminado"
        else:
            estado = "igual" if a[clave]["sha256"] == b[clave]["sha256"] else "modificado"
        cambios[estado].append(clave)
    return cambios


def cargar_anterior(ruta: Path | None) -> Expediente | None:
    """Carga un inventario privado anterior con tamaño máximo y validación de contrato."""
    if ruta is None:
        return None
    with ruta.open("rb") as archivo:
        datos = archivo.read(32 * BLOQUE + 1)
    if len(datos) > 32 * BLOQUE:
        raise Seguridad("inventario anterior demasiado grande")
    return validar_expediente(json.loads(datos))


def escribir(ruta: Path, datos: object) -> None:
    """Crea JSON UTF-8 exclusivo; permisos POSIX restrictivos, no garantiza ACL Windows."""
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=True, indent=2, allow_nan=False)
        archivo.write("\n")


class ParserSeguro(argparse.ArgumentParser):
    """Evita que argparse reproduzca valores sensibles de parámetros erróneos."""

    def error(self, message: str) -> None:
        """Interrumpe con mensaje genérico y código de uso 2."""
        self.exit(2, "Parámetros inválidos. Consulte --help.\n")


def main(argv: list[str] | None = None) -> int:
    """Ejecuta ingesta; 0 completo sin incidencias, 1 parcial, 2 error estructural."""
    parser = ParserSeguro(description="Inventario local sin extracción ni red")
    parser.add_argument("--raiz", required=True, type=Path)
    parser.add_argument("--expediente", required=True)
    parser.add_argument("--salida", required=True, type=Path)
    parser.add_argument("--anterior", type=Path)
    parser.add_argument("--max-entradas", type=int, default=10000)
    parser.add_argument("--max-bytes", type=int, default=256 * BLOQUE)
    parser.add_argument("--max-total", type=int, default=4 * 1024 * BLOQUE)
    parser.add_argument("--max-profundidad", type=int, default=32)
    args = parser.parse_args(argv)
    try:
        limites = {k: getattr(args, k) for k in
                   ("max_entradas", "max_bytes", "max_total", "max_profundidad")}
        if any(v <= 0 for v in limites.values()):
            raise Seguridad("límites inválidos")
        documentos = preparar(args.raiz, args.expediente, args.salida, args.anterior)
        args.raiz = comprobar_ruta(args.raiz)
        args.salida = comprobar_ruta(args.salida, nueva=True)
        if args.anterior is not None:
            args.anterior = comprobar_ruta(args.anterior)
        anterior = cargar_anterior(args.anterior)
        if anterior is not None and anterior["expediente_id"] != args.expediente:
            raise Seguridad("cruce de expedientes")
        exp = crear_inventario(AccesoLocal(documentos, **limites), args.expediente)
        cambios = comparar(exp, anterior)
        estados = dict(sorted(Counter(d["estado"] for d in exp["documentos"]).items()))
        parcial = any(k != "inventariado" for k in estados)
        agregado = {
            "schema_version": VERSION, "motor": MOTOR, "paquete": __version__,
            "estado": "parcial" if parcial else "completo",
            "archivos": len(exp["documentos"]), "estados": estados,
            "grupos_duplicados": len(exp["duplicados"]),
            "comparacion": anterior is not None,
            "cambios": {k: len(v) for k, v in cambios.items()},
        }
        preparar(args.raiz, args.expediente, args.salida, args.anterior)
        args.salida.mkdir(mode=0o700)
        escribir(args.salida / "privado.json", exp)
        escribir(args.salida / "cambios-privado.json", cambios)
        escribir(args.salida / "resumen-publicable.json", agregado)
        # Markdown agregado, sin nombres, rutas, hashes ni textos de documentos.
        with (args.salida / "resumen.md").open("x", encoding="utf-8") as archivo:
            archivo.write("# Inventario agregado\n\n")
            for clave, valor in agregado.items():
                archivo.write(f"- {clave}: {valor}\n")
        # El manifiesto es el último archivo y acredita finalización de escrituras.
        escribir(args.salida / "manifiesto.json", {
            **agregado, "fecha_utc": datetime.now(timezone.utc).isoformat(),
            "limites": limites, "escritura_finalizada": True,
        })
    except (OSError, ValueError, RecursionError):
        print("Ingesta detenida: ruta, seguridad, contrato o escritura inválida.", file=sys.stderr)
        return 2
    print(json.dumps(agregado, ensure_ascii=True))
    return 1 if parcial else 0


if __name__ == "__main__":
    sys.exit(main())
