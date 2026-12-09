# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : experimento.py
# COMPONENTE     : Entrada experimental F5
# OBJETIVO       : Ejecutar etapas locales por configuración, sin modificar E1.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.0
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
# =============================================================================
"""Ejecutar desde VS Code F5 o python experimento.py; configuración local única."""

import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from duda_razonable import clasificacion, extraccion, ingesta, lectura, validacion  # noqa: E402


def huella(datos: bytes) -> str:
    """Identifica los bytes de un artefacto intermedio, sin publicarlos."""
    return hashlib.sha256(datos).hexdigest()


def cargar_carpeta(carpeta: Path, etapa: str) -> dict:
    """Lee solo una corrida finalizada, numerada y acotada; no sigue rutas del JSON."""
    raiz = ingesta.comprobar_ruta(carpeta)
    ingesta.fuera_clon(raiz)
    entradas = lectura.enumerar(raiz)
    nombres = {p.name for p in entradas}
    if any(p.parent != raiz for p in entradas) or "resumen.json" not in nombres:
        raise ValueError("corrida incompleta")
    resumen = json.loads(lectura.copiar_bytes(raiz / "resumen.json", raiz, 64 * 1024**2))
    cantidad = resumen["archivos"]
    if type(cantidad) is not int or not 0 <= cantidad <= 999999:
        raise ValueError("recuento inválido")
    if etapa == "e1" and ("etapa" in resumen or "por_estado" not in resumen):
        raise ValueError("resumen E1 inválido")
    if etapa != "e1" and resumen.get("etapa") != etapa:
        raise ValueError("etapa incompatible")
    esperados = {f"{n:06d}.json" for n in range(1, cantidad + 1)}
    permitidos = esperados | {"resumen.json"}
    if etapa in ("e1", "e3"):
        permitidos |= {n.replace(".json", ".md") for n in esperados}
    if etapa == "e4":
        permitidos.add("coincidencias.json")
    if nombres != permitidos:
        raise ValueError("artefactos ausentes o ajenos")
    resultado = {}
    for nombre in sorted(esperados):
        datos = lectura.copiar_bytes(raiz / nombre, raiz, 64 * 1024**2)
        if etapa != "e1" and resumen["huellas"][nombre] != huella(datos):
            raise ValueError("artefacto modificado")
        objeto = json.loads(datos)
        if not isinstance(objeto, dict) or (etapa != "e1" and objeto.get("etapa") != etapa):
            raise ValueError("objeto inválido")
        resultado[nombre] = (objeto, huella(datos))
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


def etapa02(etapa: str, entradas: dict, salida: Path, catalogo: dict) -> int:
    """Ejecuta una etapa con las protecciones de ruta de ingesta/lectura existentes."""
    for carpeta in entradas.values():
        ingesta.preparar(None, "MVP", salida, None, documentos=carpeta)
    salida = ingesta.comprobar_ruta(salida, nueva=True)
    fuentes = {k: cargar_carpeta(v, k) for k, v in entradas.items()}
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
    for nombre, resultado in resultados.items():
        ruta = salida / nombre
        ingesta.escribir(ruta, resultado)
        huellas[nombre] = huella(ruta.read_bytes())
        if etapa == "e3":
            with ruta.with_suffix(".md").open("x", encoding="utf-8", errors="backslashreplace") as f:
                f.write(extraccion.markdown(resultado))
    if etapa == "e4":
        ingesta.escribir(salida / "coincidencias.json", validacion.coincidencias(list(resultados.values())))
    ingesta.escribir(salida / "resumen.json", {"etapa": etapa, "archivos": len(resultados),
                                              "huellas": huellas, "revision": "pendiente"})
    print(json.dumps({"etapa": etapa, "archivos": len(resultados), "revision": "pendiente"}))
    return int(any(r["estado_e1"] != "leido" or not r.get("segmentos", r.get("registros"))
                   or any(s.get("estado_tipo") != "propuesto" or s.get("estado_validacion") == "parcial"
                          or any(c["estado"] in ("ambiguo", "ilegible", "no_extraido")
                                 for c in s.get("campos", {}).values())
                          for s in r.get("segmentos", r.get("registros", [])))
                   for r in resultados.values()))


def ejecutar(config: dict) -> int:
    """Selecciona una etapa o un bloque; las salidas son nuevas en cada ejecución."""
    etapa = config["etapa"].lower()
    salida = Path(config["salida"])
    if etapa in ("ingesta", "e1", "bloque01"):
        documentos = Path(config["documentos"])
        if etapa == "bloque01":
            ingesta.preparar(None, "MVP", salida, None, documentos=documentos)
            salida.mkdir(mode=0o700)
        if etapa in ("ingesta", "bloque01"):
            destino = salida / "ingesta" if etapa == "bloque01" else salida
            codigo = ingesta.main(["--documentos", str(documentos), "--expediente",
                                   config["expediente"], "--salida", str(destino)])
            if codigo == 2 or etapa == "ingesta":
                return codigo
        else:
            codigo = 0
        destino = salida / "e1" if etapa == "bloque01" else salida
        args = ["--documentos", str(documentos), "--salida", str(destino)]
        for clave, valor in config.get("lectura", {}).items():
            if clave not in ("tesseract", "tessdata", "idiomas", "max_bytes", "max_descomprimido",
                             "max_paginas", "max_pixeles", "segundos", "min_caracteres",
                             "codificacion", "max_memoria_mb"):
                raise ValueError("opción de lectura no admitida")
            if valor is not None:
                args.extend(["--" + clave.replace("_", "-"), str(valor)])
        return max(codigo, lectura.main(args))
    catalogo = config["catalogo"] if etapa != "e4" else {}
    if etapa != "e4":
        catalogo_valido(catalogo)
    if etapa == "bloque02":
        e1 = Path(config["e1"])
        ingesta.preparar(None, "MVP", salida, None, documentos=e1)
        salida.mkdir(mode=0o700)
        a = etapa02("e2", {"e1": e1}, salida / "e2", catalogo)
        b = etapa02("e3", {"e1": e1, "e2": salida / "e2"}, salida / "e3", catalogo)
        c = etapa02("e4", {"e3": salida / "e3"}, salida / "e4", {})
        return max(a, b, c)
    claves = {"e2": ("e1",), "e3": ("e1", "e2"), "e4": ("e3",)}[etapa]
    return etapa02(etapa, {k: Path(config[k]) for k in claves}, salida, catalogo)


def main() -> int:
    """Carga configuración privada y evita imprimir excepciones con rutas o datos."""
    try:
        config = json.loads((RAIZ / "local" / "config.json").read_text(encoding="utf-8"))
        return ejecutar(config)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
        print("Experimento detenido: revise configuración, rutas y artefactos locales.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
