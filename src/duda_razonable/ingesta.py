# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : ingesta.py
# COMPONENTE     : Ingesta documental local
# OBJETIVO       : Inventariar archivos y comparar instantáneas sin extracción.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.4.0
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
# 2026-12-07  0.2.0     CHATGPT   AUD004-01/02: aislamiento transitivo, manifiesto y procedencia verificables.
# 2026-12-07  0.2.1     CHATGPT   Validación completa de estructura de manifiesto y preflight de metadatos VCS.
# 2026-12-07  0.3.0     CHATGPT   FUNC004-01: entrada directa y legado con ID general y seguridad común.
# 2026-12-09  0.4.0     CODEX     Separar el motor compartido y despachar la cola configurada.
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
    validar_expediente_anterior,
    validar_id_expediente,
)

MOTOR = "ingesta-2.1.0"
VERSIONES_ANTERIORES = {"2.0.0": "ingesta-2.0.0", VERSION: MOTOR}
FORMATO_MANIFIESTO = 2
ARTEFACTOS = ("privado.json", "cambios-privado.json", "resumen-publicable.json", "resumen.md")
METADATOS_VCS = {".git", ".hg", ".svn", ".bzr", ".gitmodules", ".gitignore", ".gitattributes", ".github"}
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


def existe_marcador(ruta: Path) -> bool:
    """Detecta incluso un enlace roto sin abrir el contenido del marcador."""
    try:
        ruta.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def es_clon(ruta: Path) -> bool:
    """Reconoce metadatos VCS y copias de código sin seguir enlaces."""
    if any(existe_marcador(ruta / n) for n in (".git", ".hg", ".svn", ".bzr")):
        return True
    if not existe_marcador(ruta / "pyproject.toml"):
        return False
    try:
        info = (ruta / "src").lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    if es_enlace(info) or not stat.S_ISDIR(info.st_mode):
        return False
    return existe_marcador(ruta / "src" / "duda_razonable")


def elemento_documental(ruta: Path, raiz: Path) -> Path:
    """Verifica contención canónica y exclusión transitiva antes de abrir contenido."""
    canonica = comprobar_ruta(ruta)
    if not dentro(canonica, raiz) or canonica != ruta:
        raise Seguridad("elemento fuera de raíz o alias")
    if canonica.name.casefold() in METADATOS_VCS:
        raise Seguridad("metadatos de control de versiones")
    fuera_clon(canonica)
    return canonica


def fuera_clon(ruta: Path) -> None:
    """Rechaza rutas bajo un checkout y solapamientos con el clon activo."""
    for origen in (Path.cwd(), Path(__file__).resolve()):
        for padre in (origen, *origen.parents):
            if es_clon(padre) and (dentro(ruta, padre) or dentro(padre, ruta)):
                raise Seguridad("ruta solapada con clon")
    for padre in (ruta, *ruta.parents):
        if es_clon(padre):
            raise Seguridad("ruta dentro de clon")


def preparar(raiz: Path | None, expediente: str, salida: Path, anterior: Path | None,
             *, documentos: Path | None = None) -> Path:
    """Valida ambos modos con el mismo aislamiento; el ID no forma ruta directa."""
    try:
        validar_id_expediente(expediente)
    except ValueError:
        raise Seguridad("identificador de expediente inválido") from None
    if (raiz is None) == (documentos is None):
        raise Seguridad("seleccione exactamente una entrada")
    entrada = comprobar_ruta(raiz if raiz is not None else documentos)
    salida = comprobar_ruta(salida, nueva=True)
    fuera_clon(entrada)
    fuera_clon(salida)
    if not entrada.is_dir():
        raise Seguridad("entrada no es directorio")
    if salida.exists() or dentro(salida, entrada) or dentro(entrada, salida):
        raise Seguridad("entrada y salida incompatibles")
    if raiz is not None:
        documentos = comprobar_ruta(entrada / expediente / "documentos")
        if not dentro(documentos, entrada) or documentos.parent.name != expediente:
            raise Seguridad("segmento de expediente no canónico")
    else:
        documentos = entrada
    if not documentos.is_dir():
        raise Seguridad("documentos no es directorio")
    elemento_documental(documentos, documentos)
    if anterior is not None:
        anterior = comprobar_ruta(anterior)
        fuera_clon(anterior)
        if (anterior.name != "privado.json"
                or dentro(anterior.parent, entrada) or dentro(entrada, anterior.parent)
                or dentro(anterior.parent, salida) or dentro(salida, anterior.parent)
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
            elemento_documental(ruta, self.documentos)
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
            elemento_documental(ruta, self.documentos)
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
            elemento_documental(carpeta, self.documentos)
            if profundidad > self.max_profundidad:
                raise Seguridad("límite de profundidad")
            hijos = []
            with os.scandir(carpeta) as iterador:
                for entrada in iterador:
                    entradas += 1
                    if entradas > self.max_entradas:
                        raise Seguridad("límite de entradas")
                    hijos.append(Path(entrada.path))
            if any(ruta.name.casefold() in METADATOS_VCS for ruta in hijos):
                raise Seguridad("metadatos de control de versiones")
            for ruta in sorted(hijos, key=lambda p: p.name):
                try:
                    info = ruta.lstat()
                except OSError:
                    # Sin stat no se puede distinguir directorio, enlace o archivo.
                    raise Seguridad("entrada no verificable") from None
                if es_enlace(info):
                    raise Seguridad("enlace dentro de expediente")
                elemento_documental(ruta, self.documentos)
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


def procedencia(documentos: Path, expediente: str) -> str:
    """Vincula privadamente ID, ruta canónica y directorio físico local.

    El traslado o reemplazo del directorio exige una nueva primera corrida.
    No es una credencial ni una autenticación frente a manipulación concertada.
    """
    info = documentos.stat()
    datos = [os.path.normcase(str(documentos)), expediente, info.st_dev, info.st_ino]
    return hashlib.sha256(json.dumps(datos, ensure_ascii=True).encode("ascii")).hexdigest()


def leer_artefacto(ruta: Path, carpeta: Path) -> bytes:
    """Lee un artefacto privado regular, único, externo y acotado a 32 MiB."""
    canonica = comprobar_ruta(ruta)
    fuera_clon(canonica)
    if canonica.parent != carpeta or canonica != ruta:
        raise Seguridad("alias de artefacto anterior")
    info = canonica.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 32 * BLOQUE:
        raise Seguridad("artefacto anterior inseguro o excesivo")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(canonica, flags), "rb") as archivo:
        if identidad(os.fstat(archivo.fileno())) != identidad(info):
            raise Seguridad("artefacto sustituido")
        datos = archivo.read(32 * BLOQUE + 1)
        if (len(datos) != info.st_size or len(datos) > 32 * BLOQUE
                or identidad(os.fstat(archivo.fileno())) != identidad(info)):
            raise Seguridad("artefacto modificado")
    return datos


def cargar_anterior(ruta: Path | None, origen: str, expediente: str) -> tuple[Expediente | None, str | None]:
    """Acepta solo una corrida terminada, compatible y vinculada al mismo caso."""
    if ruta is None:
        return None, None
    carpeta = ruta.parent
    bytes_manifiesto = leer_artefacto(carpeta / "manifiesto.json", carpeta)
    m = json.loads(bytes_manifiesto)
    claves_resumen = {"schema_version", "motor", "paquete", "estado", "archivos",
                      "estados", "grupos_duplicados", "comparacion", "cambios"}
    claves_privadas = {"fecha_utc", "limites", "escritura_finalizada", "formato_manifiesto",
                       "expediente_id", "procedencia_privada", "manifiesto_anterior_sha256",
                       "artefactos_sha256"}
    if (not isinstance(m, dict) or set(m) != claves_resumen | claves_privadas
            or m.get("formato_manifiesto") != FORMATO_MANIFIESTO
            or not isinstance(m.get("schema_version"), str)
            or m["schema_version"] not in VERSIONES_ANTERIORES
            or m.get("motor") != VERSIONES_ANTERIORES[m["schema_version"]]
            or m.get("paquete") != __version__ or m.get("escritura_finalizada") is not True
            or m.get("expediente_id") != expediente or m.get("procedencia_privada") != origen
            or m.get("estado") not in ("completo", "parcial")):
        raise Seguridad("manifiesto incompatible o procedencia distinta")
    limites = m["limites"]
    if (not isinstance(m["fecha_utc"], str)
            or not isinstance(limites, dict)
            or set(limites) != {"max_entradas", "max_bytes", "max_total", "max_profundidad"}
            or any(type(v) is not int or v <= 0 for v in limites.values())
            or type(m["comparacion"]) is not bool
            or type(m["archivos"]) is not int
            or type(m["grupos_duplicados"]) is not int):
        raise Seguridad("metadatos de corrida incompletos")
    fecha = datetime.fromisoformat(m["fecha_utc"])
    if fecha.utcoffset() != timezone.utc.utcoffset(fecha):
        raise Seguridad("fecha sin UTC")
    enlace = m["manifiesto_anterior_sha256"]
    if m["comparacion"]:
        if not isinstance(enlace, str) or not re.fullmatch(r"[0-9a-f]{64}", enlace):
            raise Seguridad("comparación sin vínculo histórico")
    elif enlace is not None:
        raise Seguridad("vínculo histórico sin comparación")
    huellas = m.get("artefactos_sha256")
    if not isinstance(huellas, dict) or set(huellas) != set(ARTEFACTOS):
        raise Seguridad("artefactos incompletos")
    datos = {}
    for nombre in ARTEFACTOS:
        contenido = leer_artefacto(carpeta / nombre, carpeta)
        if hashlib.sha256(contenido).hexdigest() != huellas[nombre]:
            raise Seguridad("huella de artefacto incorrecta")
        if nombre.endswith(".json"):
            datos[nombre] = json.loads(contenido)
    exp = validar_expediente_anterior(datos["privado.json"], m["schema_version"])
    estados = dict(sorted(Counter(d["estado"] for d in exp["documentos"]).items()))
    resumen = datos["resumen-publicable.json"]
    cambios = datos["cambios-privado.json"]
    if (not isinstance(resumen, dict) or not isinstance(cambios, dict)
            or set(cambios) != {"nuevo", "retirado", "modificado", "igual", "indeterminado"}
            or any(not isinstance(v, list)
                   or any(not isinstance(x, str) or not re.fullmatch(r"[0-9a-f]{64}", x) for x in v)
                   for v in cambios.values())
            or exp["expediente_id"] != expediente
            or m.get("archivos") != len(exp["documentos"])
            or m.get("estados") != estados
            or m.get("grupos_duplicados") != len(exp["duplicados"])
            or m.get("estado") != ("parcial" if any(k != "inventariado" for k in estados) else "completo")
            or m.get("cambios") != {k: len(v) for k, v in cambios.items()}
            or set(resumen) != claves_resumen
            or any(m.get(k) != v for k, v in resumen.items())):
        raise Seguridad("metadatos de corrida inconsistentes")
    ids = {d["id"] for d in exp["documentos"]}
    todos = [x for v in cambios.values() for x in v]
    activos = {x for k, v in cambios.items() if k != "retirado" for x in v}
    if (len(todos) != len(set(todos))
            or (not m["comparacion"] and todos)
            or (m["comparacion"] and (activos != ids or ids.intersection(cambios["retirado"])))):
        raise Seguridad("relaciones de comparación inconsistentes")
    return exp, hashlib.sha256(bytes_manifiesto).hexdigest()


def huella_archivo(ruta: Path) -> str:
    """Calcula la huella de los bytes emitidos sin cargar todo el archivo."""
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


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


LIMITES = dict(max_entradas=10000, max_bytes=256 * BLOQUE,
               max_total=4 * 1024 * BLOQUE, max_profundidad=32)


def inventariar(args: argparse.Namespace, limites: dict[str, int]) -> dict:
    """Publica una primera corrida o una comparación y devuelve su resumen."""
    documentos = preparar(args.raiz, args.expediente, args.salida, args.anterior,
                         documentos=args.documentos)
    args.salida = comprobar_ruta(args.salida, nueva=True)
    if args.anterior is not None:
        args.anterior = comprobar_ruta(args.anterior)
    origen = procedencia(documentos, args.expediente)
    anterior, manifiesto_anterior = cargar_anterior(args.anterior, origen, args.expediente)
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
    if preparar(args.raiz, args.expediente, args.salida, args.anterior,
                documentos=args.documentos) != documentos:
        raise Seguridad("entrada modificada")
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
        "formato_manifiesto": FORMATO_MANIFIESTO,
        "expediente_id": args.expediente, "procedencia_privada": origen,
        "manifiesto_anterior_sha256": manifiesto_anterior,
        "artefactos_sha256": {n: huella_archivo(args.salida / n) for n in ARTEFACTOS},
    })
    return agregado


def main(argv: list[str] | None = None) -> int:
    """Selecciona el modo manual o procesa copias desde la cola configurada."""
    parser = ParserSeguro(description="Inventario local sin extracción ni red", allow_abbrev=False)
    entrada = parser.add_mutually_exclusive_group()
    entrada.add_argument("--documentos", type=Path)
    entrada.add_argument("--raiz", type=Path)
    seleccion = parser.add_mutually_exclusive_group()
    seleccion.add_argument("--lote", action="store_true")
    seleccion.add_argument("--expediente")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--anterior", type=Path)
    for clave in LIMITES:
        parser.add_argument("--" + clave.replace("_", "-"), type=int)
    args = parser.parse_args(argv)
    ajustes = {k: getattr(args, k) for k in LIMITES if getattr(args, k) is not None}
    manual = args.documentos is not None or args.raiz is not None
    if manual and (args.config or args.lote or not args.salida or args.expediente is None):
        parser.error("modo manual incompleto")
    if not manual and (args.salida or args.anterior or ajustes):
        parser.error("parámetros de modos distintos")
    try:
        if not manual:
            from duda_razonable.cola import ejecutar
            archivo = args.config or os.environ.get("DUDA_RAZONABLE_CONFIG")
            if not archivo:
                raise Seguridad("falta configuración de cola")
            return ejecutar(Path(archivo), args.expediente)
        limites = LIMITES | ajustes
        if any(v <= 0 for v in limites.values()):
            raise Seguridad("límites inválidos")
        agregado = inventariar(args, limites)
    except Seguridad as error:
        # Los mensajes de Seguridad son literales internos, nunca rutas ni IDs.
        print(f"Ingesta detenida: {error}.", file=sys.stderr)
        return 2
    except OSError:
        print("Ingesta detenida: acceso, ruta o escritura no disponible.", file=sys.stderr)
        return 2
    except (ValueError, RecursionError):
        print("Ingesta detenida: contrato, datos históricos o parámetros inválidos.", file=sys.stderr)
        return 2
    print(json.dumps(agregado, ensure_ascii=True))
    return int(agregado["estado"] == "parcial")


if __name__ == "__main__":
    sys.exit(main())
