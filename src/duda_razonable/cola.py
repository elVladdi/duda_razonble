# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : cola.py
# COMPONENTE     : Cola local de copias de trabajo
# OBJETIVO       : Orquestar captura, verificación y traslado recuperable.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.1.4
#
# TAREA          : DEV-004
# REQUERIMIENTOS : RF-01–06,42,51 (parcial)
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : JSON privado, carpetas autorizadas y selector opcional.
# SALIDAS        : Corridas, registro privado por caso y conteos por lote.
# DEPENDENCIAS   : Python 3.11, motor de ingesta y renombre exclusivo del sistema.
# RESTRICCIONES  : Recepción completa, volumen local y exclusión de escritores externos.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Implementación de FUNC004-02, versión 2.
# 2026-12-09  0.1.1     CODEX     AUD004-03: validar diario y recibo antes de modificar la cola.
# 2026-12-09  0.1.2     CHATGPT   FUNC004-03: separar nombre de carpeta e identificador interno.
# 2026-12-09  0.1.3     CHATGPT   FUNC004-04: rechazar expedientes sin documentos con evidencia íntegra.
# 2026-12-12  0.1.4     CHATGPT   MVP-02: interfaz en memoria y recibos del lote.
# =============================================================================
"""Trabajador secuencial de la cola. La única búsqueda de trabajo enumera Pendientes."""

import argparse
import ctypes
import hashlib
import json
import os
import re
import stat
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from duda_razonable import ingesta as motor
from duda_razonable.contratos import validar_id_expediente

RUN = r"\d{8}T\d{6}Z-[0-9a-f]{32}"
ESTADOS = ("Pendientes", "Procesados", "Errores")
CUENTAS = ("capturados", "procesados_0", "procesados_1", "errores", "intervencion")
ID_DERIVADO = r"CARPETA-[0-9a-f]{64}"


def validar_nombre(nombre: object) -> None:
    """Exige un componente de carpeta seguro, no un ID lógico ni una ruta."""
    if (not isinstance(nombre, str) or not nombre or nombre in (".", "..")
            or nombre.endswith((".", " "))
            or any(ord(ch) < 32 or ch in '<>:"/\\|?*' for ch in nombre)
            or PureWindowsPath(nombre).is_reserved()):
        raise motor.Seguridad("nombre de carpeta inválido")


def id_carpeta(nombre: str) -> str:
    """Conserva IDs válidos; deriva los demás sin normalizar ni divulgar el nombre."""
    validar_nombre(nombre)
    try:
        validar_id_expediente(nombre)
    except ValueError:
        pass
    else:
        if not re.fullmatch(ID_DERIVADO, nombre, re.IGNORECASE):
            return nombre
    return "CARPETA-" + hashlib.sha256(nombre.encode("utf-8")).hexdigest()


def nombre_origen(tx: dict) -> str:
    """Recupera el nombre original, también en diarios anteriores sin ese campo."""
    return tx.get("nombre", tx["id"])


def destino_alterno(tx: dict) -> str:
    """Usa el ID acotado y la corrida para no desbordar un nombre largo."""
    return tx["id"] + "-" + tx["corrida"]


def turno() -> str:
    """Genera un nombre independiente de los identificadores documentales."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex


def unico(pares: list) -> dict:
    """Rechaza claves repetidas incluso en objetos anidados."""
    valores = dict(pares)
    if len(valores) != len(pares):
        raise motor.Seguridad("claves duplicadas")
    return valores


def ruta_segura(ruta: Path, nueva: bool = False) -> Path:
    """Aplica la frontera del motor también a la infraestructura privada."""
    canon = motor.comprobar_ruta(ruta, nueva)
    if canon != ruta:
        raise motor.Seguridad("alias de ruta")
    motor.fuera_clon(canon)
    return canon


def leer(ruta: Path) -> dict:
    """Lee un objeto privado limitado a 64 KiB, con verificación del descriptor."""
    ruta_segura(ruta)
    if ruta.lstat().st_size > 65536:
        raise motor.Seguridad("registro excesivo")
    valor = json.loads(motor.leer_artefacto(ruta, ruta.parent).decode("utf-8-sig"),
                       object_pairs_hook=unico)
    if not isinstance(valor, dict):
        raise motor.Seguridad("se requiere objeto JSON")
    return valor


def configurar(archivo: Path) -> tuple[Path, Path, dict]:
    """Valida JSON y topología antes de crear bloqueos o resultados."""
    return configurar_datos(leer(archivo), archivo)


def configurar_datos(datos: dict, archivo: Path | None = None) -> tuple[Path, Path, dict]:
    """Comparte las validaciones de configuración con F5 sin crear otro JSON."""
    if (set(datos) - {"entrada", "resultados", *motor.LIMITES}
            or any(type(datos.get(k)) is not str for k in ("entrada", "resultados"))):
        raise motor.Seguridad("configuración inválida")
    limites = {k: datos.get(k, v) for k, v in motor.LIMITES.items()}
    if any(type(v) is not int or v <= 0 for v in limites.values()):
        raise motor.Seguridad("límites inválidos")
    cola, base = (ruta_segura(Path(datos[k])) for k in ("entrada", "resultados"))
    if (motor.dentro(cola, base) or motor.dentro(base, cola) or (archivo is not None and motor.dentro(archivo, cola))
            or not base.is_dir() or not cola.is_dir()):
        raise motor.Seguridad("raíces incompatibles")
    for nombre in ESTADOS:
        ruta = ruta_segura(cola / nombre)
        if not ruta.is_dir() or os.path.ismount(ruta) or ruta.stat().st_dev != cola.stat().st_dev:
            raise motor.Seguridad("carpeta de estado incompatible")
    return cola, base, limites


@contextmanager
def trabajador(cola: Path):
    """Mantiene un bloqueo del SO sobre un archivo fijo; una caída libera el descriptor."""
    ruta = ruta_segura(cola / ".trabajador.lock", True)
    if motor.existe_marcador(ruta):
        info = ruta.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise motor.Seguridad("bloqueo inseguro")
    fd = os.open(ruta, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "r+b") as bloqueo:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(bloqueo.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def guardar(ruta: Path, valor: dict) -> None:
    """Reemplaza un registro de control completo mediante temporal en el mismo directorio."""
    ruta_segura(ruta, True)
    tmp = ruta.with_name("." + uuid4().hex + ".tmp")
    motor.escribir(tmp, valor)
    with tmp.open("r+b") as f:
        os.fsync(f.fileno())
    os.replace(tmp, ruta)


def sello(raiz: Path, limites: dict, volumen: int) -> str:
    """Verifica el árbol antes del movimiento y resume sus identidades sin leer contenido."""
    huella = hashlib.sha256()
    pila = [(raiz, 0)]
    entradas = 0
    while pila:
        ruta, nivel = pila.pop()
        motor.elemento_documental(ruta, raiz)
        info = ruta.lstat()
        if info.st_dev != volumen or os.path.ismount(ruta):
            raise motor.Seguridad("montaje en la copia")
        if stat.S_ISDIR(info.st_mode):
            if nivel > limites["max_profundidad"]:
                raise motor.Seguridad("profundidad no verificable")
            hijos = []
            for hijo in ruta.iterdir():
                entradas += 1
                if entradas > limites["max_entradas"]:
                    raise motor.Seguridad("árbol excede el límite")
                hijos.append(hijo)
            pila.extend((p, nivel + 1) for p in sorted(hijos, key=lambda p: p.name))
        elif ruta == raiz or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise motor.Seguridad("tipo de entrada inseguro")
        # El renombre cambia ctime de la raíz, pero conserva identidad y contenido.
        registro = [ruta.relative_to(raiz).as_posix(), info.st_dev, info.st_ino,
                    info.st_mode, info.st_size, info.st_mtime_ns]
        huella.update(json.dumps(registro).encode("ascii") + b"\n")
    return huella.hexdigest()


def trasladar(origen: Path, destino: Path) -> None:
    """Renombra sin reemplazo; falla cerrado si el sistema carece de la primitiva."""
    ruta_segura(destino, True)
    if origen.stat().st_dev != destino.parent.stat().st_dev:
        raise motor.Seguridad("volúmenes distintos")
    if os.name == "nt":
        os.rename(origen, destino)  # Windows rechaza un destino existente.
    elif sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        if not hasattr(libc, "renameat2"):
            raise motor.Seguridad("renombre exclusivo no disponible")
        if libc.renameat2(-100, os.fsencode(origen), -100, os.fsencode(destino), 1):
            raise OSError(ctypes.get_errno(), "renombre exclusivo fallido")
    else:
        raise motor.Seguridad("renombre exclusivo no disponible")


def verificar(salida: Path, tx: dict) -> tuple[int, str]:
    """Verifica las cuatro huellas y clasifica un inventario vacío como error de cola."""
    ruta_segura(salida)
    if {p.name for p in salida.iterdir()} != {*motor.ARTEFACTOS, "manifiesto.json"}:
        raise motor.Seguridad("inventario de artefactos inesperado")
    exp, digest = motor.cargar_anterior(salida / "privado.json", tx["procedencia"], tx["id"])
    if exp["schema_version"] != motor.VERSION:
        raise motor.Seguridad("versión de corrida inesperada")
    manifiesto = json.loads(motor.leer_artefacto(salida / "manifiesto.json", salida))
    if manifiesto["comparacion"] or manifiesto["limites"] != tx["limites"]:
        raise motor.Seguridad("corrida incompatible")
    # Un inventario íntegro no implica que exista documentación que evaluar.
    if not exp["documentos"]:
        return 2, digest
    return int(manifiesto["estado"] == "parcial"), digest


def validar_diario(tx: dict, cola: Path, base: Path) -> None:
    """Exige los campos y tipos exactos de la fase registrada antes de usar sus valores."""
    campos = {"fase", "cola", "base", "id", "lote", "corrida", "sello", "procedencia",
              "cuentas", "limites"}
    fase = tx.get("fase")
    if "nombre" in tx:
        campos.add("nombre")
    if fase == "trasladar":
        campos.update(("destino", "codigo", "manifiesto"))
    if fase not in ("inventariando", "trasladar") or set(tx) != campos:
        raise motor.Seguridad("estructura de diario inválida")
    if (not all(isinstance(tx[k], str) for k in
                ("cola", "base", "id", "lote", "corrida", "sello", "procedencia"))
            or tx["base"] != str(base) or tx["cola"] != str(cola)
            or not all(re.fullmatch(RUN, tx[k]) for k in ("lote", "corrida"))
            or not all(re.fullmatch(r"[0-9a-f]{64}", tx[k]) for k in ("sello", "procedencia"))
            or not isinstance(tx["cuentas"], dict) or set(tx["cuentas"]) != set(CUENTAS)
            or any(type(v) is not int or v < 0 for v in tx["cuentas"].values())
            or not isinstance(tx["limites"], dict)
            or set(tx["limites"]) != set(motor.LIMITES)
            or any(type(v) is not int or v <= 0 for v in tx["limites"].values())):
        raise motor.Seguridad("diario incompatible")
    validar_id_expediente(tx["id"])
    if "nombre" in tx:
        validar_nombre(tx["nombre"])
        if id_carpeta(tx["nombre"]) != tx["id"]:
            raise motor.Seguridad("nombre e identificador incompatibles")
    if fase == "trasladar":
        codigo, digest = tx["codigo"], tx["manifiesto"]
        if (type(codigo) is not int or codigo not in (0, 1, 2)
                or tx["destino"] not in (nombre_origen(tx), destino_alterno(tx))
                or (digest is None and codigo != 2)
                or (digest is not None and (not isinstance(digest, str)
                                           or not re.fullmatch(r"[0-9a-f]{64}", digest)))):
            raise motor.Seguridad("campos de traslado inválidos")


def finalizar(cola: Path, base: Path, tx: dict, resultado: tuple[int, str | None] | None = None) -> str:
    """Valida las evidencias y persiste un plan nuevo solo si el traslado es coherente."""
    validar_diario(tx, cola, base)
    lote = ruta_segura(base / tx["lote"])
    salida = lote / tx["corrida"]
    origen = cola / "Pendientes" / nombre_origen(tx)
    diario = cola / ".transaccion.json"
    recibo = lote / (tx["corrida"] + ".json")
    con_recibo = motor.existe_marcador(recibo)
    plan_nuevo = tx["fase"] == "inventariando"
    if plan_nuevo:
        # Tras una caída solo una salida completa permite inferir el paso siguiente.
        if con_recibo or not motor.existe_marcador(origen):
            raise motor.Seguridad("estado anterior al traslado contradictorio")
        codigo, digest = verificar(salida, tx) if resultado is None else resultado
        planificar(cola, tx, codigo, digest)
    codigo = tx["codigo"]
    if codigo == 2 and tx["manifiesto"] is None:
        # Error técnico sin inventario válido: no admitir una salida íntegra contradictoria.
        try:
            verificar(salida, tx)
        except (ValueError, KeyError, TypeError, FileNotFoundError, RecursionError):
            pass
        else:
            raise motor.Seguridad("una corrida válida contradice el error registrado")
    elif verificar(salida, tx) != (codigo, tx["manifiesto"]):
        raise motor.Seguridad("corrida alterada")
    estado = "Procesados" if codigo != 2 else "Errores"
    destino = ruta_segura(cola / estado / tx["destino"], True)
    presente = motor.existe_marcador(origen)
    if presente == motor.existe_marcador(destino):
        raise motor.Seguridad("traslado ambiguo")
    copia = origen if presente else destino
    if (sello(copia, tx["limites"], cola.stat().st_dev) != tx["sello"]
            or (presente and motor.procedencia(origen, tx["id"]) != tx["procedencia"])):
        raise motor.Seguridad("identidad de copia distinta")
    clave = ("procesados_0", "procesados_1", "errores")[codigo]
    registro = dict(id=tx["id"], origen=str(origen), destino=str(destino), salida=str(salida),
                    codigo=codigo, procedencia=tx["procedencia"], manifiesto=tx["manifiesto"])
    # Código 2 con huella válida solo puede corresponder a un inventario vacío.
    if codigo == 2 and tx["manifiesto"] is not None:
        registro["motivo"] = "expediente_sin_documentos"
    if con_recibo:
        if presente:
            raise motor.Seguridad("recibo anterior al traslado")
        existente = leer(recibo)
        if type(existente.get("codigo")) is not int or existente != registro:
            raise motor.Seguridad("recibo contradictorio")
    if plan_nuevo:
        guardar(diario, tx)
    if presente:
        trasladar(origen, destino)
    if not con_recibo:
        guardar(recibo, registro)
    cuentas = tx["cuentas"].copy()
    cuentas[clave] += 1
    guardar(lote / "resumen.json", dict(estado="en curso", **cuentas))
    diario.unlink()
    return clave


def planificar(cola: Path, tx: dict, codigo: int, digest: str | None) -> None:
    """Propone un destino en memoria; finalizar persiste el plan tras el cotejo."""
    padre = cola / ("Errores" if codigo == 2 else "Procesados")
    destino = nombre_origen(tx)
    if motor.existe_marcador(padre / destino):
        ruta_segura(padre / destino)
        destino = destino_alterno(tx)
    ruta_segura(padre / destino, True)
    if motor.existe_marcador(padre / destino):
        raise motor.Seguridad("colisión de destino")
    tx.update(fase="trasladar", destino=destino, codigo=codigo, manifiesto=digest)


def ejecutar(config: Path, selector: str | None) -> int:
    """Captura hijos directos, aísla incidencias locales y detiene ante un fallo global."""
    return ejecutar_configurado(*configurar(config), selector)


def ejecutar_configurado(cola: Path, base: Path, limites: dict, selector: str | None = None,
                         informe: dict | None = None) -> int:
    """Ejecuta el trabajador validado; expone solo recibos de traslados verificados."""
    informe = {} if informe is None else informe
    informe.update(recibos=[], recuperados=[])
    pendientes = cola / "Pendientes"
    diario = cola / ".transaccion.json"
    cuentas = dict.fromkeys(CUENTAS, 0)
    if selector is not None:
        validar_nombre(selector)
    with trabajador(cola):
        if motor.existe_marcador(diario):
            try:
                tx = leer(diario)
                finalizar(cola, base, tx)
                informe["recuperados"].append({"recibo": str(base / tx["lote"] / (tx["corrida"] + ".json")),
                                               "pendiente_e1": tx["codigo"] != 2})
                previo = base / tx["lote"] / "resumen.json"
                guardar(previo, leer(previo) | {"estado": "interrumpido; transacción resuelta"})
            except (KeyError, TypeError, ValueError, OSError, RecursionError):
                print("Ingesta detenida: recuperación bloqueada; intervención requerida.", file=sys.stderr)
                return 2
        casos = ([pendientes / selector] if selector is not None else
                 sorted(pendientes.iterdir(), key=lambda p: p.name))
        cuentas["capturados"] = len(casos)
        lote = base / turno()
        informe["lote"] = str(lote)
        lote.mkdir(mode=0o700)
        guardar(lote / "resumen.json", dict(estado="en curso", **cuentas))
        try:
            for caso in casos:
                corrida = turno()
                salida = lote / corrida
                try:
                    expediente = id_carpeta(caso.name)
                    if ruta_segura(caso).name != caso.name:
                        raise motor.Seguridad("nombre no canónico")
                    marca = sello(caso, limites, cola.stat().st_dev)
                except (ValueError, OSError):
                    cuentas["intervencion"] += 1
                    guardar(lote / (corrida + ".json"), dict(id=caso.name, causa="entrada no verificable"))
                    continue
                tx = dict(fase="inventariando", cola=str(cola), base=str(base), lote=lote.name,
                          corrida=corrida, id=expediente, nombre=caso.name, sello=marca, limites=limites,
                          procedencia=motor.procedencia(caso, expediente), cuentas=cuentas.copy())
                guardar(diario, tx)
                args = argparse.Namespace(documentos=caso, expediente=expediente, raiz=None,
                                          anterior=None, salida=salida)
                try:
                    motor.inventariar(args, limites)
                except motor.Seguridad:
                    guardar(lote / (corrida + ".json"), dict(id=expediente, nombre=caso.name, causa="seguridad del inventario"))
                    cuentas["intervencion"] += 1
                    diario.unlink()
                    continue
                except ValueError:
                    codigo, digest = 2, None
                else:
                    try:
                        codigo, digest = verificar(salida, tx)
                    except (ValueError, TypeError, KeyError, FileNotFoundError, RecursionError):
                        codigo, digest = 2, None
                cuentas[finalizar(cola, base, tx, (codigo, digest))] += 1
                # finalizar ya cotejó manifiesto, copia y recibo antes de quitar diario.
                recibo = lote / (corrida + ".json")
                registro = leer(recibo)
                informe["recibos"].append({"recibo": str(recibo), "registro": registro})
                print("Casos trasladados:", sum(cuentas[k] for k in ("procesados_0", "procesados_1", "errores")))
        except (ValueError, OSError):
            guardar(lote / "resumen.json", dict(estado="detenido", **cuentas))
            raise
        guardar(lote / "resumen.json", dict(estado="finalizado", **cuentas))
        print(json.dumps(cuentas))
        informe["cuentas"] = cuentas.copy()
    return int(any(cuentas[k] for k in ("procesados_1", "errores", "intervencion")))
