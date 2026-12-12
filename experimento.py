# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : experimento.py
# COMPONENTE     : Entrada experimental F5
# OBJETIVO       : Ejecutar etapas locales con progreso y log incremental.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.4.0
# TAREA          : MVP-02
# REQUERIMIENTOS : RF-07–08,12–16,47 (parcial)
# EXPERIMENTO    : E1–E4
# ENTRADAS       : local/config.json y carpetas externas autorizadas.
# SALIDAS        : Resultados privados por etapa, código 0/1/2.
# DEPENDENCIAS   : Biblioteca estándar y entorno existente de E1.
# RESTRICCIONES  : Sin red, sin sobrescribir originales ni resultados.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CHATGPT   Entrada común de los bloques 01 y 02.
# 2026-12-12  0.2.0     CHATGPT   Corridas masivas por expediente y procedencia privada.
# 2026-12-12  0.3.0     CHATGPT   Progreso, log privado y opciones de fidelidad E1.
# 2026-12-12  0.4.0     CHATGPT   Árbol organizado e integración de cola.
# =============================================================================
"""Ejecutar desde VS Code F5 o python experimento.py; configuración local única."""

import hashlib
import json
import os
import re
import stat
import sys
import time
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from uuid import uuid4

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from duda_razonable import artefactos, clasificacion, cola, extraccion, ingesta, lectura, validacion  # noqa: E402


def huella(datos: bytes) -> str:
    """Identifica los bytes de un artefacto intermedio, sin publicarlos."""
    return hashlib.sha256(datos).hexdigest()


def cargar_carpeta(carpeta: Path, etapa: str, huellas_e1: dict | None = None) -> dict:
    """Lee esquemas histórico y organizado, con conjunto exacto y huellas verificadas."""
    raiz = ingesta.comprobar_ruta(carpeta)
    ingesta.fuera_clon(raiz)
    entradas = lectura.enumerar(raiz)
    nombres = {p.relative_to(raiz).as_posix() for p in entradas}
    if "resumen.json" not in nombres:
        raise ValueError("corrida incompleta")
    resumen = json.loads(lectura.copiar_bytes(raiz / "resumen.json", raiz, 64 * 1024**2))
    cantidad = resumen["archivos"]
    if type(cantidad) is not int or not 0 <= cantidad <= 999999:
        raise ValueError("recuento inválido")
    if etapa == "e1" and ("etapa" in resumen or "por_estado" not in resumen):
        raise ValueError("resumen E1 inválido")
    if etapa != "e1" and resumen.get("etapa") != etapa:
        raise ValueError("etapa incompatible")
    if resumen.get("esquema") == artefactos.ESQUEMA:
        fichas = artefactos.validar_arbol(raiz, resumen, entradas, etapa)
        if huellas_e1 is not None and huellas_e1 != resumen["huellas"]:
            raise ValueError("huellas E1 incompatibles")
        # Solo abrir rutas enumeradas y validadas, nunca seguir rutas arbitrarias del JSON.
        rutas = {p.relative_to(raiz).as_posix(): p for p in entradas}
        json_documentos = {f["json"] for f in fichas}
        for nombre, digest in resumen["huellas"].items():
            if nombre not in json_documentos and huella(
                    lectura.copiar_bytes(rutas[nombre], raiz, 64 * 1024**2)) != digest:
                raise ValueError("artefacto modificado")
        resultado = {}
        for f in fichas:
            datos = lectura.copiar_bytes(rutas[f["json"]], raiz, 64 * 1024**2)
            objeto = json.loads(datos)
            if (not isinstance(objeto, dict) or objeto.get("archivo") != f["archivo"]
                    or any(objeto.get(k) != f[k] for k in ("ordinal", "tipo_evaluacion",
                                          "asociaciones_evaluacion", "origen_evaluacion"))
                    or (etapa != "e1" and objeto.get("etapa") != etapa)):
                raise ValueError("correspondencia documental incompatible")
            digest = huella(datos)
            if digest != resumen["huellas"][f["json"]]:
                raise ValueError("JSON modificado")
            resultado[f'{f["ordinal"]:06d}.json'] = (objeto, digest)
        return resultado
    if "esquema" in resumen or any(p.parent != raiz for p in entradas):
        raise ValueError("esquema desconocido")
    esperados = {f"{n:06d}.json" for n in range(1, cantidad + 1)}
    permitidos = esperados | {"resumen.json"}
    if etapa in ("e1", "e3"):
        permitidos |= {n.replace(".json", ".md") for n in esperados}
    if etapa == "e4":
        permitidos.add("coincidencias.json")
    if nombres != permitidos:
        raise ValueError("artefactos ausentes o ajenos")
    if huellas_e1 is not None and set(huellas_e1) != esperados:
        raise ValueError("inventario E1 de huellas incompatible")
    resultado = {}
    for nombre in sorted(esperados):
        datos = lectura.copiar_bytes(raiz / nombre, raiz, 64 * 1024**2)
        if etapa != "e1" and resumen["huellas"][nombre] != huella(datos):
            raise ValueError("artefacto modificado")
        objeto = json.loads(datos)
        if not isinstance(objeto, dict) or (etapa != "e1" and objeto.get("etapa") != etapa):
            raise ValueError("objeto inválido")
        digest = huella(datos)
        if huellas_e1 is not None and huellas_e1[nombre] != digest:
            raise ValueError("artefacto E1 modificado")
        resultado[nombre] = (objeto, digest)
    return resultado


def catalogo_valido(catalogo: dict) -> None:
    """Comprueba la configuración provisional sin ejecutar reglas del documento."""
    if not isinstance(catalogo, dict) or not catalogo:
        raise ValueError("catálogo inválido")
    for tipo, regla in catalogo.items():
        if (not isinstance(tipo, str) or not tipo.strip() or not isinstance(regla, dict)
                or not isinstance(regla.get("indicadores"), list) or not regla["indicadores"]
                or any(not isinstance(x, str) or not x.strip() for x in regla["indicadores"])
                or not isinstance(regla.get("campos"), list) or not regla["campos"]
                or any(x not in extraccion.CAMPOS for x in regla["campos"])):
            raise ValueError("catálogo inválido")


def markdown_etapa(resultado: dict) -> str:
    """Representación privada inerte para E2/E4, sin interpretar contenido."""
    contenido = json.dumps(resultado, ensure_ascii=False, indent=2)
    cerca = chr(96) * max(3, 1 + max((len(m) for m in re.findall(r"`+", contenido)), default=0))
    return "# Resultado experimental\n\n" + cerca + "\n" + contenido + "\n" + cerca + "\n"


def etapa02(etapa: str, entradas: dict, salida: Path, catalogo: dict,
            huellas_e1: dict | None = None, *, organizado: bool = False) -> int:
    """Ejecuta una etapa con las protecciones de ruta de ingesta/lectura existentes."""
    for carpeta in entradas.values():
        ingesta.preparar(None, "MVP", salida, None, documentos=carpeta)
    salida = ingesta.comprobar_ruta(salida, nueva=True)
    fuentes = {k: cargar_carpeta(v, k, huellas_e1 if k == "e1" else None)
               for k, v in entradas.items()}
    catalogo_sha = huella(json.dumps(catalogo, sort_keys=True, ensure_ascii=True).encode())
    resultados = {}
    if etapa == "e2":
        for nombre, (objeto, digest) in fuentes["e1"].items():
            r = clasificacion.clasificar(objeto, catalogo)
            resultados[nombre] = r | {"etapa": "e2", "version": "0.1.0", "e1_sha256": digest,
                                       "catalogo_sha256": catalogo_sha}
    elif etapa == "e3":
        if fuentes["e1"].keys() != fuentes["e2"].keys():
            raise ValueError("corridas no correspondientes")
        for nombre, (objeto, digest) in fuentes["e1"].items():
            e2, digest_e2 = fuentes["e2"][nombre]
            if e2["e1_sha256"] != digest or e2["catalogo_sha256"] != catalogo_sha:
                raise ValueError("E2 no corresponde a E1 o al catálogo")
            indices = [i for s in e2["segmentos"] for i in s["bloques"]]
            if sorted(indices) != list(range(len(objeto["bloques"]))):
                raise ValueError("segmentación incompleta")
            r = extraccion.extraer(objeto, e2, catalogo)
            resultados[nombre] = r | {"etapa": "e3", "version": "0.1.0",
                                       "e1_sha256": digest, "e2_sha256": digest_e2}
    elif etapa == "e4":
        for nombre, (objeto, digest) in fuentes["e3"].items():
            resultados[nombre] = validacion.validar(objeto) | {"etapa": "e4", "e3_sha256": digest}
    else:
        raise ValueError("etapa inválida")
    # Validar todo antes de emitir; nunca sobrescribir una corrida anterior.
    for carpeta in entradas.values():
        ingesta.preparar(None, "MVP", salida, None, documentos=carpeta)
    salida.mkdir(mode=0o700)
    huellas = {}
    inventario = artefactos.planificar(salida, [r["archivo"] for r in resultados.values()]) if organizado else []
    if organizado:
        artefactos.crear_carpetas(salida, inventario)
    for n, (nombre, resultado) in enumerate(resultados.items()):
        if organizado:
            huellas.update(artefactos.escribir_par(salida, inventario[n], resultado,
                extraccion.markdown if etapa == "e3" else markdown_etapa))
            continue
        ruta = salida / nombre
        ingesta.escribir(ruta, resultado)
        huellas[nombre] = huella(ruta.read_bytes())
        if etapa == "e3":
            with ruta.with_suffix(".md").open("x", encoding="utf-8", errors="backslashreplace") as f:
                f.write(extraccion.markdown(resultado))
    if etapa == "e4":
        ingesta.escribir(salida / "coincidencias.json", validacion.coincidencias(list(resultados.values())))
    resumen = {"etapa": etapa, "archivos": len(resultados), "huellas": huellas, "revision": "pendiente"}
    if organizado:
        if etapa == "e4":
            huellas["coincidencias.json"] = artefactos.digest(salida / "coincidencias.json")
        resumen.update(esquema=artefactos.ESQUEMA, inventario=inventario)
    ingesta.escribir(salida / "resumen.json", resumen)
    return int(any(r["estado_e1"] != "leido" or not r.get("segmentos", r.get("registros"))
                   or any(s.get("estado_tipo") != "propuesto" or s.get("estado_validacion") == "parcial"
                          or any(c["estado"] in ("ambiguo", "ilegible", "no_extraido")
                                 for c in s.get("campos", {}).values())
                          for s in r.get("segmentos", r.get("registros", [])))
                   for r in resultados.values()))


ETAPAS = ("ingesta", "e1", "e2", "e3", "e4", "bloque01", "bloque02", "cola", "integral")
PATRON_CORRIDA = re.compile(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}")
ERRORES_CASO = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError, OverflowError)


class SinInsumo(ValueError):
    """No existe una corrida finalizada necesaria para la etapa elegida."""


def nueva_corrida() -> str:
    """ID ordenable por fecha UTC y aleatorio para no sobrescribir otra corrida."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + uuid4().hex


def directorio(ruta: Path, raiz: Path, crear: bool = False) -> Path:
    """Valida una carpeta bajo su raíz; rechaza alias, enlaces y montajes."""
    if crear and not ingesta.existe_marcador(ruta):
        ingesta.comprobar_ruta(ruta, nueva=True)
        ingesta.fuera_clon(ruta)
        ruta.mkdir(mode=0o700, exist_ok=True)
    canon = ingesta.elemento_documental(ruta, raiz)
    if (not canon.is_dir() or canon.name != ruta.name or
            (canon != raiz and (canon.stat().st_dev != raiz.stat().st_dev or os.path.ismount(canon)))):
        raise ingesta.Seguridad("directorio inseguro")
    return canon


def opciones_lectura(config: dict, procesados: Path, resultados: Path) -> lectura.Opciones:
    """Valida una sola vez las opciones E1, sin instalar ni ejecutar recursos."""
    opciones = config.get("lectura", {})
    if not isinstance(opciones, dict):
        raise ValueError("opciones inválidas")
    ajustes = {}
    enteros = {"max_bytes", "max_descomprimido", "max_paginas", "max_pixeles",
               "segundos", "min_caracteres", "max_memoria_mb", "dpi_pdf", "dpi_min_pdf",
               "adorno_pt", "adorno_px"}
    for clave, valor in opciones.items():
        if clave not in enteros | {"tesseract", "tessdata", "idiomas", "codificacion", "modo_ocr_pdf", "fondo_pdf"}:
            raise ValueError("opción desconocida")
        if valor is None:
            continue
        if clave in enteros:
            if type(valor) is not int or valor < (0 if clave in ("min_caracteres", "adorno_pt", "adorno_px") else 1):
                raise ValueError("límite inválido")
        elif not isinstance(valor, str) or not valor:
            raise ValueError("opción inválida")
        elif clave == "idiomas" and not lectura.idiomas_validos(valor):
            raise ValueError("idiomas inválidos")
        elif clave in ("tesseract", "tessdata"):
            recurso = ingesta.comprobar_ruta(Path(valor), nueva=True)
            if any(ingesta.dentro(recurso, r) or ingesta.dentro(r, recurso)
                   for r in (procesados, resultados)):
                raise ingesta.Seguridad("recurso solapado")
            if clave == "tesseract" and os.name == "nt" and recurso.suffix.lower() != ".exe":
                raise ValueError("ejecutable OCR inválido")
        ajustes[clave] = recurso if clave in ("tesseract", "tessdata") else valor
    seleccion = lectura.Opciones(**ajustes)
    lectura.validar_opciones(seleccion)
    return seleccion


def leer_json(ruta: Path, raiz: Path) -> dict:
    """Lee un JSON privado regular mediante la comprobación acotada existente."""
    objeto = json.loads(lectura.copiar_bytes(ruta, raiz, 64 * 1024**2))
    if not isinstance(objeto, dict):
        raise ValueError("JSON inválido")
    return objeto


def corrida_final(base: Path, etapa: str, nombre: str, origen: str, codigo: str) -> tuple[Path, dict]:
    """Abre exclusivamente una corrida finalizada del mismo expediente y etapa."""
    if not isinstance(codigo, str) or not PATRON_CORRIDA.fullmatch(codigo):
        raise ValueError("identificador de corrida inválido")
    padre = base / etapa
    if not ingesta.existe_marcador(padre):
        raise SinInsumo("etapa sin corrida")
    directorio(padre, base)
    carpeta = padre / codigo
    if not ingesta.existe_marcador(carpeta):
        raise SinInsumo("corrida necesaria ausente")
    directorio(carpeta, base)
    if not ingesta.existe_marcador(carpeta / "corrida.json"):
        raise SinInsumo("corrida necesaria incompleta")
    marca = leer_json(carpeta / "corrida.json", carpeta)
    if (marca.get("corrida") != codigo or marca.get("etapa") != etapa
            or marca.get("expediente") != nombre or marca.get("origen") != origen
            or type(marca.get("codigo")) is not int or marca["codigo"] not in (0, 1)
            or not isinstance(marca.get("entradas"), dict)):
        raise ValueError("procedencia de corrida incompatible")
    datos = directorio(carpeta / "datos", base)
    resumen = "manifiesto.json" if etapa == "ingesta" else "resumen.json"
    if huella(lectura.copiar_bytes(datos / resumen, datos, 64 * 1024**2)) != marca.get("resumen_sha256"):
        raise ValueError("resumen de corrida modificado")
    if etapa == "e1" and not isinstance(marca.get("huellas_e1"), dict):
        raise ValueError("corrida E1 sin huellas")
    return datos, marca


def ultima(base: Path, etapa: str, nombre: str, origen: str) -> tuple[Path, dict]:
    """Selecciona la última finalizada; no sustituye una corrida finalizada dañada."""
    padre = base / etapa
    if not ingesta.existe_marcador(padre):
        raise SinInsumo("etapa sin corrida")
    directorio(padre, base)
    for candidata in sorted(padre.iterdir(), key=lambda p: p.name, reverse=True):
        if not PATRON_CORRIDA.fullmatch(candidata.name):
            continue
        directorio(candidata, base)
        if ingesta.existe_marcador(candidata / "corrida.json"):
            return corrida_final(base, etapa, nombre, origen, candidata.name)
    raise SinInsumo("etapa sin corrida finalizada")


def ejecutar_etapa(etapa: str, caso: Path, base: Path, corrida: str, origen: str,
                   catalogo: dict, args_lectura: lectura.Opciones | None, fuentes: dict,
                   progreso: Callable[[dict], None]) -> tuple[int, Path]:
    """Reutiliza los motores; publica una marca privada solo si terminan con 0/1."""
    padre = directorio(base / etapa, base, crear=True)
    destino = padre / corrida
    ingesta.comprobar_ruta(destino, nueva=True)
    destino.mkdir(mode=0o700)
    datos = destino / "datos"
    if etapa == "ingesta":
        codigo = ingesta.main(["--documentos", str(caso), "--expediente",
                               cola.id_carpeta(caso.name), "--salida", str(datos)])
    elif etapa == "e1":
        codigo = lectura.ejecutar(caso, datos, args_lectura, progreso=progreso, organizado=True)
    else:
        huellas_e1 = fuentes["e1"][1]["huellas_e1"] if "e1" in fuentes else None
        codigo = etapa02(etapa, {k: v[0] for k, v in fuentes.items()}, datos, catalogo, huellas_e1, organizado=True)
    if codigo not in (0, 1):
        raise ValueError("motor no finalizado")
    resumen = "manifiesto.json" if etapa == "ingesta" else "resumen.json"
    digest = huella(lectura.copiar_bytes(datos / resumen, datos, 64 * 1024**2))
    marca = {"corrida": corrida, "etapa": etapa, "expediente": caso.name, "origen": origen,
             "codigo": codigo, "entradas": {k: v[1]["corrida"] for k, v in fuentes.items()},
             "resumen_sha256": digest}
    if etapa == "e1":
        # El nuevo lector publica huellas de pares y revisión en el resumen.
        resumen_e1 = leer_json(datos / "resumen.json", datos)
        marca["huellas_e1"] = resumen_e1["huellas"]
    ingesta.escribir(destino / "corrida.json", marca)
    return codigo, datos


def procesar_caso(etapa: str, caso: Path, base: Path, corrida: str, catalogo: dict,
                  args_lectura: lectura.Opciones | None, registro: dict,
                  progreso: Callable[[dict], None], hasta: str = "e1") -> int:
    """Encadena solo etapas solicitadas y registra qué corridas fueron usadas."""
    origen = ingesta.procedencia(caso, cola.id_carpeta(caso.name))
    etapas = {"bloque01": ("ingesta", "e1"), "bloque02": ("e2", "e3", "e4")}.get(etapa, (etapa,))
    if etapa == "integral":
        etapas = ("e1", "e2", "e3", "e4")[:("e1", "e2", "e3", "e4").index(hasta)+1]
    codigos = []
    producidas = {}
    for actual in etapas:
        inicio = time.monotonic()
        progreso({"evento": "etapa_inicio", "etapa": actual})
        fuentes = {}
        if actual == "e2":
            fuentes["e1"] = producidas.get("e1") or ultima(base, "e1", caso.name, origen)
        elif actual == "e3":
            fuentes["e2"] = producidas.get("e2") or ultima(base, "e2", caso.name, origen)
            id_e1 = fuentes["e2"][1]["entradas"].get("e1")
            fuentes["e1"] = corrida_final(base, "e1", caso.name, origen, id_e1)
        elif actual == "e4":
            fuentes["e3"] = producidas.get("e3") or ultima(base, "e3", caso.name, origen)
        registro["etapas"][actual] = {"entradas": {k: v[1]["corrida"] for k, v in fuentes.items()}}
        def emitir(evento: dict) -> None:
            """Añade etapa a cada evento de documento del proceso padre."""
            progreso(evento | {"etapa": actual})

        codigo, _ = ejecutar_etapa(actual, caso, base, corrida, origen, catalogo, args_lectura, fuentes, emitir)
        producidas[actual] = corrida_final(base, actual, caso.name, origen, corrida)
        duracion = time.monotonic() - inicio
        registro["etapas"][actual].update(corrida=corrida, codigo=codigo, segundos=duracion)
        progreso({"evento": "etapa_fin", "etapa": actual, "codigo": codigo, "segundos": duracion})
        codigos.append(codigo)
    return max(codigos)


def ejecutar(config: dict, archivo_config: Path | None = None) -> int:
    """Valida raíces y opciones antes de iniciar un lote con progreso."""
    etapa = config["etapa"].lower()
    if etapa not in ETAPAS:
        raise ValueError("etapa inválida")
    # La raíz de cola anterior puede reutilizarse sin cambiar su operación.
    if "procesados" in config and "entrada" in config:
        raise ValueError("raíces alternativas ambiguas")
    if "procesados" in config:
        procesados = ingesta.comprobar_ruta(Path(config["procesados"]))
    else:
        entrada = ingesta.comprobar_ruta(Path(config["entrada"]))
        procesados = directorio(entrada / "Procesados", entrada)
    resultados = ingesta.comprobar_ruta(Path(config["resultados"]))
    for raiz in (procesados, resultados):
        directorio(raiz, raiz)
    if ingesta.dentro(procesados, resultados) or ingesta.dentro(resultados, procesados):
        raise ingesta.Seguridad("raíces solapadas")
    if ("entrada" in config and ingesta.dentro(resultados, entrada)) or (
            procesados.name.casefold() == "procesados" and ingesta.dentro(resultados, procesados.parent)):
        raise ingesta.Seguridad("resultados dentro de cola")
    hasta = config.get("hasta", "e1")
    if etapa == "integral" and hasta not in ("e1", "e2", "e3", "e4"):
        raise ValueError("etapa final inválida")
    usa_cola = etapa in ("cola", "integral")
    ajustes_cola = None
    if usa_cola:
        if "entrada" not in config:
            raise ValueError("cola requiere raíz entrada")
        datos_cola = {k: config[k] for k in ("entrada", "resultados", *ingesta.LIMITES) if k in config}
        ajustes_cola = cola.configurar_datos(datos_cola, archivo_config)
    usa_catalogo = etapa in ("e2", "e3", "bloque02") or (etapa == "integral" and hasta != "e1")
    catalogo = config["catalogo"] if usa_catalogo else {}
    if usa_catalogo:
        catalogo_valido(catalogo)
    args_lectura = opciones_lectura(config, entrada if usa_cola else procesados, resultados) if etapa in ("e1", "bloque01", "integral") else None
    # El espacio MVP es independiente de los resultados y estados de la cola.
    mvp = directorio(resultados / "MVP", resultados, crear=True)
    expedientes = directorio(mvp / "expedientes", resultados, crear=True)
    lotes = directorio(mvp / "lotes", resultados, crear=True)
    corrida = nueva_corrida()
    return ejecutar_lote(etapa, procesados, resultados, expedientes, lotes, corrida, catalogo, args_lectura,
                        ajustes_cola=ajustes_cola, hasta=hasta)


class FalloLog(OSError):
    """Impide continuar sin el log incremental solicitado."""


def ejecutar_lote(etapa: str, procesados: Path, resultados: Path, expedientes: Path,
                  lotes: Path, corrida: str, catalogo: dict, args_lectura: lectura.Opciones | None,
                  ajustes_cola: tuple | None = None, hasta: str = "e1") -> int:
    """Registra eventos cronológicos privados y muestra progreso fuera de redirecciones."""
    inicio_lote = time.monotonic()
    consola = sys.stderr
    conteos = dict(completados=0, parciales=0, omitidos=0, fallidos=0)
    registros = []
    candidatos = []
    for candidato in ([] if ajustes_cola else sorted(procesados.iterdir(), key=lambda p: p.name)):
        try:
            info = candidato.lstat()
        except OSError:
            candidatos.append(candidato)
            continue
        if not ingesta.es_enlace(info) and stat.S_ISREG(info.st_mode):
            continue
        candidatos.append(candidato)
    total = len(candidatos)
    ruta_log = lotes / (corrida + ".log")
    ingesta.comprobar_ruta(ruta_log, nueva=True)
    fd = os.open(ruta_log, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as log:
        def registrar(evento: dict) -> None:
            """Escribe y vacía un evento del padre; no recibe datos documentales."""
            try:
                log.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(),
                                      "segundos_lote": time.monotonic()-inicio_lote} | evento,
                                     ensure_ascii=True, allow_nan=False) + "\n")
                log.flush()
            except OSError:
                raise FalloLog("log no disponible") from None

        registrar({"evento": "lote_inicio", "etapa": etapa, "expedientes": total if not ajustes_cola else None})
        print(f"Lote {etapa}: inicio", file=consola, flush=True)
        informe_cola = {}
        codigo_cola = 0
        recibos = {}
        try:
            if ajustes_cola:
                inicio_cola = time.monotonic()
                registrar({"evento": "etapa_inicio", "etapa": "cola"})
                print("Cola: procesamiento inicial", file=consola, flush=True)
                try:
                    with open(os.devnull, "w") as silencio, redirect_stdout(silencio), redirect_stderr(silencio):
                        codigo_cola = cola.ejecutar_configurado(*ajustes_cola, informe=informe_cola)
                except ERRORES_CASO:
                    codigo_cola = 2
                registrar({"evento": "etapa_fin", "etapa": "cola", "codigo": codigo_cola,
                           "segundos": time.monotonic()-inicio_cola, "cuentas": informe_cola.get("cuentas", {}),
                           "recuperados": len(informe_cola.get("recuperados", []))})
                print(f"Cola: fin, código {codigo_cola}", file=consola, flush=True)
                if etapa == "integral" and codigo_cola != 2:
                    for item in informe_cola["recibos"]:
                        registro_recibo = item["registro"]
                        if registro_recibo["codigo"] not in (0, 1):
                            continue
                        destino = Path(registro_recibo["destino"])
                        if destino.parent != procesados or destino in candidatos:
                            raise ValueError("destino de recibo incompatible")
                        directorio(destino, procesados)
                        candidatos.append(destino)
                        recibos[destino] = item["recibo"]
                total = len(candidatos)
                registrar({"evento": "destinos_lote", "etapa": etapa, "expedientes": total})
            for ordinal, candidato in enumerate(candidatos, 1):
                inicio = time.monotonic()
                registro = {"expediente": candidato.name, "etapas": {}}
                if candidato in recibos:
                    registro["recibo_cola"] = recibos[candidato]
                contexto = {"expediente": ordinal, "expedientes": total}
                def progreso(evento: dict) -> None:
                    """Registra ordinales; imprime en el stream original del padre."""
                    registrar(contexto | evento)
                    tipo = evento["evento"]
                    if tipo in ("documento_inicio", "documento_fin"):
                        lectura.mostrar_progreso(evento, consola)
                    elif tipo == "etapa_inicio":
                        print(f'Expediente {ordinal}/{total}: {evento["etapa"]} en procesamiento',
                              file=consola, flush=True)
                    elif tipo == "etapa_fin":
                        print(f'Expediente {ordinal}/{total}: {evento["etapa"]} fin '
                              f'({evento["segundos"]:.1f}s, código {evento["codigo"]})',
                              file=consola, flush=True)

                registrar(contexto | {"evento": "expediente_inicio", "etapa": etapa})
                print(f"Expediente {ordinal}/{total}: inicio", file=consola, flush=True)
                try:
                    caso = directorio(candidato, procesados)
                    cola.validar_nombre(caso.name)
                    base = directorio(expedientes / caso.name, resultados, crear=True)
                    with open(os.devnull, "w") as silencio, redirect_stdout(silencio), redirect_stderr(silencio):
                        codigo = procesar_caso(etapa, caso, base, corrida, catalogo, args_lectura, registro, progreso, hasta)
                    estado = "parciales" if codigo else "completados"
                except (lectura.LimpiezaIncierta, FalloLog):
                    raise
                except SinInsumo:
                    estado = "omitidos"
                    registro["motivo"] = "sin_insumo_finalizado"
                except ERRORES_CASO + (SystemExit,):
                    estado = "fallidos"
                    registro["motivo"] = "seguridad_acceso_o_motor"
                duracion = time.monotonic() - inicio
                registro.update(estado=estado, segundos=duracion)
                registros.append(registro)
                conteos[estado] += 1
                registrar(contexto | {"evento": "expediente_fin", "etapa": etapa, "estado": estado,
                                      "causa": registro.get("motivo"), "segundos": duracion})
                print(f"Expediente {ordinal}/{total}: {estado}; {duracion:.1f}s",
                      file=consola, flush=True)
            duracion = time.monotonic() - inicio_lote
            ingesta.escribir(lotes / (corrida + ".json"), {"corrida": corrida, "etapa": etapa,
                              "conteos": conteos, "expedientes": registros, "segundos_lote": duracion,
                              "cola": informe_cola, "codigo_cola": codigo_cola})
        except (ERRORES_CASO + (SystemExit, KeyboardInterrupt)):
            registrar({"evento": "lote_interrumpido", "etapa": etapa,
                       "causa": "interrupcion_o_fallo_global", "conteos": conteos})
            print("Lote interrumpido", file=consola, flush=True)
            raise
        registrar({"evento": "lote_fin", "etapa": etapa, "conteos": conteos,
                   "segundos": time.monotonic()-inicio_lote})
        print(f"Lote {etapa}: fin; {time.monotonic()-inicio_lote:.1f}s", file=consola, flush=True)
        if ajustes_cola and informe_cola.get("recuperados"):
            print("Cola: recuperación registrada; revisar pendientes de E1 por separado.",
                  file=consola, flush=True)
    print(json.dumps(conteos), flush=True)
    return max(codigo_cola, int(any(conteos[k] for k in ("parciales", "omitidos", "fallidos"))))


def main() -> int:
    """Carga configuración privada y evita imprimir excepciones con rutas o datos."""
    try:
        config = json.loads((RAIZ / "local" / "config.json").read_text(encoding="utf-8"))
        return ejecutar(config, RAIZ / "local" / "config.json")
    except ERRORES_CASO + (LookupError,):
        print("Experimento detenido: revise configuración, rutas y artefactos locales.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
