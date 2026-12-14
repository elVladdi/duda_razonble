# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : vlm_prueba.py
# COMPONENTE     : Cliente experimental local
# OBJETIVO       : Consultar Ollama sin historial y registrar diagnóstico reproducible.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-14
# ÚLTIMA REVISIÓN: 2026-12-14
# VERSIÓN        : 0.1.0
#
# TAREA          : VLM-003
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : P02
#
# ENTRADAS       : Configuración privada, prompt UTF-8 y TXT o PNG/JPEG.
# SALIDAS        : Respuesta íntegra, JSON privado y métricas sin contenido en consola.
# DEPENDENCIAS   : Python 3.11 estándar; Ollama local previamente preparado.
# RESTRICCIONES  : Loopback fijo, sin descargas, sin sobrescritura ni salida en checkout.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-14  0.1.0     CHATGPT   Primera iteración local de VLM-003.
# =============================================================================
"""Ejecuta F5 o python scripts/vlm_prueba.py [--config archivo.json].

Código 0: respuesta registrada (no certifica completitud). 1: fallo de ejecución.
2: configuración o entrada inválida. Los datos nunca se imprimen en consola.
"""

import argparse
import base64
import hashlib
import http.client
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

VERSION = "0.1.0"
RAIZ = Path(__file__).resolve().parents[1]
CONFIG = RAIZ / "local" / "vlm.json"
MODELO = "qwen3-vl:8b-instruct-q4_K_M"
PROMPT = "agents/tasks/VLM-003/p02-prompt.txt"
OPCIONES = {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 4096}
METRICAS = ("done", "done_reason", "prompt_eval_count", "eval_count", "total_duration",
            "load_duration", "prompt_eval_duration", "eval_duration")
MAX_BYTES = 32 * 1024**2
MAX_RESPUESTA = 64 * 1024**2


class ErrorPrueba(RuntimeError):
    """Error de diagnóstico controlado, sin texto o rutas de documentos."""


def api(ruta: str, datos: dict | None = None, *, segundos: int = 900) -> dict:
    """Conecta exclusivamente a Ollama loopback; no sigue redirecciones ni proxies."""
    conexion = http.client.HTTPConnection("127.0.0.1", 11434, timeout=segundos)
    try:
        cuerpo = None if datos is None else json.dumps(
            datos, ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
        conexion.request("GET" if datos is None else "POST", ruta, body=cuerpo,
                         headers={"Content-Type": "application/json; charset=utf-8"})
        respuesta = conexion.getresponse()
        if respuesta.status != 200:
            raise ErrorPrueba(f"HTTP_{respuesta.status}")
        bruto = respuesta.read(MAX_RESPUESTA + 1)
        if len(bruto) > MAX_RESPUESTA:
            raise ErrorPrueba("respuesta_excede_limite")
        resultado = json.loads(bruto)
        if not isinstance(resultado, dict) or "error" in resultado:
            raise ErrorPrueba("respuesta_api_invalida")
        return resultado
    finally:
        conexion.close()


def huella(datos: bytes) -> str:
    """Calcula SHA-256 de los bytes realmente empleados."""
    return hashlib.sha256(datos).hexdigest()


def ruta_local(valor: str, *, relativa: bool = False) -> Path:
    """Resuelve rutas locales; solo el prompt admite una ruta relativa al checkout."""
    if not isinstance(valor, str) or not valor or valor.startswith(("\\\\", "//")):
        raise ValueError("ruta inválida")
    ruta = Path(valor)
    if not ruta.is_absolute():
        if not relativa:
            raise ValueError("ruta absoluta requerida")
        ruta = RAIZ / ruta
    ruta = ruta.resolve(strict=True)
    if str(ruta).startswith(("\\\\", "//")):
        raise ValueError("ruta no local")
    return ruta


def leer(ruta: Path) -> bytes:
    """Lee una entrada regular con límite de memoria, sin modificarla."""
    if not ruta.is_file():
        raise ValueError("entrada no regular")
    with ruta.open("rb") as archivo:
        datos = archivo.read(MAX_BYTES + 1)
    if not datos or len(datos) > MAX_BYTES:
        raise ValueError("entrada vacía o excesiva")
    return datos


def preparar(config: dict) -> tuple[dict, dict, Path]:
    """Valida configuración y prepara solicitud nueva y registro sin historial."""
    permitidos = {"modo", "texto", "imagen", "prompt", "resultados", "etiqueta",
                  "modelo", "segundos", "opciones"}
    if not isinstance(config, dict) or set(config) - permitidos:
        raise ValueError("configuración inválida")
    modo = config["modo"]
    if modo not in ("texto", "imagen", "ambos"):
        raise ValueError("modo inválido")
    modelo = config.get("modelo", MODELO)
    if (not isinstance(modelo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+", modelo)
            or "cloud" in modelo.casefold()):
        raise ValueError("modelo local con etiqueta explícita requerido")
    etiqueta = config.get("etiqueta", "P02")
    if not isinstance(etiqueta, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", etiqueta):
        raise ValueError("etiqueta inválida")
    segundos = config.get("segundos", 900)
    if type(segundos) is not int or not 1 <= segundos <= 3600:
        raise ValueError("tiempo de espera inválido")
    ajustes = config.get("opciones", {})
    if not isinstance(ajustes, dict) or set(ajustes) - OPCIONES.keys():
        raise ValueError("opciones desconocidas")
    opciones = OPCIONES | ajustes
    for k in ("seed", "num_ctx", "num_predict"):
        if type(opciones[k]) is not int or opciones[k] < (0 if k == "seed" else 1):
            raise ValueError("opción entera inválida")
    temperatura = opciones["temperature"]
    if type(temperatura) not in (int, float) or not math.isfinite(temperatura) or not 0 <= temperatura <= 2:
        raise ValueError("temperatura inválida")
    resultados = ruta_local(config["resultados"])
    if not resultados.is_dir() or resultados.is_relative_to(RAIZ):
        raise ValueError("resultados deben estar fuera del checkout")
    # No permitir escribir dentro de otro clon por error.
    if any((p / ".git").exists() for p in (resultados, *resultados.parents)):
        raise ValueError("resultados dentro de un repositorio")
    prompt = leer(ruta_local(config.get("prompt", PROMPT), relativa=True))
    instruccion = prompt.decode("utf-8-sig")
    if not instruccion.strip():
        raise ValueError("prompt vacío")
    texto = imagen = None
    solicitud = {"model": modelo, "prompt": instruccion, "stream": False, "options": opciones}
    if modo in ("texto", "ambos"):
        texto = leer(ruta_local(config["texto"]))
        contenido = texto.decode("utf-8-sig")
        if not contenido.strip() or "\x00" in contenido:
            raise ValueError("texto inválido")
        solicitud["prompt"] += "\n\n" + contenido
    if modo in ("imagen", "ambos"):
        imagen = leer(ruta_local(config["imagen"]))
        if not imagen.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("firma PNG/JPEG requerida")
        solicitud["images"] = [base64.b64encode(imagen).decode("ascii")]
    registro = {
        "esquema": 1, "version_script": VERSION,
        "fecha_utc": datetime.now(timezone.utc).isoformat(), "etiqueta": etiqueta,
        "modo": modo, "ollama": None, "modelo": modelo, "digest_modelo": None,
        "opciones_solicitadas": opciones, "segundos_timeout_socket": segundos,
        "sha256_prompt": huella(prompt),
        "sha256_texto": huella(texto) if texto is not None else None,
        "sha256_imagen": huella(imagen) if imagen is not None else None,
        "sha256_prompt_enviado": huella(solicitud["prompt"].encode("utf-8")),
        "stream": False, "metadatos": dict.fromkeys(METRICAS),
        "metadatos_no_disponibles": list(METRICAS),
    }
    return solicitud, registro, resultados


def remoto(objeto: dict) -> bool:
    """Rechaza indicadores de delegación remota en metadatos de Ollama."""
    return any(objeto.get(k) for k in ("remote_model", "remote_host"))


def comprobar_modelo(registro: dict) -> None:
    """Exige evidencia de instalación local antes de enviar cualquier documento."""
    segundos = registro["segundos_timeout_socket"]
    modelo = registro["modelo"]
    registro["ollama"] = api("/api/version", segundos=segundos).get("version")
    inventario = api("/api/tags", segundos=segundos).get("models")
    if not isinstance(inventario, list):
        raise ErrorPrueba("inventario_modelos_invalido")
    candidatos = [m for m in inventario if isinstance(m, dict)
                  and modelo in (m.get("name"), m.get("model"))]
    if len(candidatos) != 1:
        raise ErrorPrueba("modelo_local_no_encontrado")
    ficha = candidatos[0]
    if remoto(ficha) or type(ficha.get("size")) is not int or ficha["size"] <= 0:
        raise ErrorPrueba("modelo_remoto_o_sin_evidencia_local")
    registro["digest_modelo"] = ficha.get("digest")
    # tags no basta para descartar una referencia remota; consultar show sin datos.
    detalle = api("/api/show", {"model": modelo}, segundos=segundos)
    if remoto(detalle) or not isinstance(detalle.get("model_info"), dict) or not detalle["model_info"]:
        raise ErrorPrueba("modelo_remoto_o_sin_evidencia_local")
    registro["verificacion_modelo"] = "tags_size_positivo_y_show_model_info_sin_indicadores_remotos"
    registro["capabilities"] = detalle.get("capabilities")


def nueva_corrida(etiqueta: str) -> str:
    """Genera un nombre único sin usar nombres de documentos."""
    return etiqueta + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + uuid4().hex


def escribir(ruta: Path, texto: str) -> None:
    """Escribe UTF-8 exclusivamente, sin sustituir artefactos previos."""
    with ruta.open("x", encoding="utf-8", newline="") as archivo:
        archivo.write(texto)


def ejecutar(config: dict) -> int:
    """Crea corrida privada, registra diagnóstico y devuelve código 0, 1 o 2."""
    try:
        solicitud, registro, raiz = preparar(config)
        salida = raiz / nueva_corrida(registro["etiqueta"])
        salida.mkdir(mode=0o700)
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        print("Configuración, entrada o destino inválido; no se realizó inferencia.", file=sys.stderr)
        return 2
    inicio = time.monotonic()
    etapa = "verificar_modelo"
    codigo = 1
    try:
        comprobar_modelo(registro)
        etapa = "generar"
        respuesta = api("/api/generate", solicitud, segundos=registro["segundos_timeout_socket"])
        registro["respuesta_api"] = respuesta
        registro["metadatos"] = {k: respuesta.get(k) for k in METRICAS}
        registro["metadatos_no_disponibles"] = [k for k in METRICAS if respuesta.get(k) is None]
        if not isinstance(respuesta.get("response"), str):
            raise ErrorPrueba("respuesta_textual_ausente")
        etapa = "guardar_texto"
        escribir(salida / "respuesta.txt", respuesta["response"])
        registro["estado"] = "respuesta_registrada"
        codigo = 0
    except (ErrorPrueba, OSError, ValueError, TypeError, http.client.HTTPException) as error:
        registro["estado"] = "error"
        registro["error"] = {"etapa": etapa, "tipo": type(error).__name__}
        if isinstance(error, ErrorPrueba):
            registro["error"]["causa"] = str(error)
        print(f"Error en {etapa}: {registro['error'].get('causa', type(error).__name__)}.",
              file=sys.stderr)
    registro["segundos_cliente"] = time.monotonic() - inicio
    try:
        escribir(salida / "resultado.json", json.dumps(registro, ensure_ascii=True,
                                                       indent=2, allow_nan=False) + "\n")
    except (OSError, ValueError, TypeError):
        print("No se pudo registrar el JSON privado.", file=sys.stderr)
        return 1
    if codigo == 0:
        # Solo campos numéricos/booleanos esperados y razones conocidas en consola.
        m = registro["metadatos"]
        razon = m["done_reason"] if m["done_reason"] in ("stop", "length") else None
        print("Respuesta registrada; no certifica completitud ni fidelidad.")
        print(json.dumps({k: v if type(v) in (int, bool) else None
                          for k, v in m.items() if k != "done_reason"} | {"done_reason": razon}))
    return codigo


class ParserSeguro(argparse.ArgumentParser):
    """No reproduce argumentos privados cuando la CLI contiene un error."""

    def error(self, message: str) -> None:
        """Termina con mensaje genérico sin divulgar rutas."""
        self.exit(2, "Argumentos inválidos. Consulte --help.\n")


def main(argv: list[str] | None = None) -> int:
    """Lee una configuración local reutilizable; F5 no solicita entradas."""
    cli = ParserSeguro(description=__doc__, allow_abbrev=False)
    cli.add_argument("--config", type=Path, default=CONFIG)
    args = cli.parse_args(argv)
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        print("No se pudo leer la configuración local.", file=sys.stderr)
        return 2
    return ejecutar(config)


if __name__ == "__main__":
    sys.exit(main())
