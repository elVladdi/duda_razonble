# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : vlm_prueba.py
# COMPONENTE     : Experimentación multimodal local
# OBJETIVO       : Ejecutar una consulta reproducible y registrar su diagnóstico.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-14
# ÚLTIMA REVISIÓN: 2026-12-14
# VERSIÓN        : 0.1.0
# TAREA          : VLM-003
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : P02-A, P02-B y P02-C
#
# ENTRADAS       : Prompt UTF-8, texto o imagen local, parámetros y destino nuevo.
# SALIDAS        : JSON privado con respuesta, identidad, huellas y métricas.
# DEPENDENCIAS   : Python 3.11 estándar y Ollama local con modelo descargado.
# RESTRICCIONES  : Sin Internet para datos reales; no escribe dentro del repositorio.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-14  0.1.0     CHATGPT   Cliente local para pruebas de texto e imagen.
# =============================================================================
"""Ejecutar desde el clon: python scripts/vlm_prueba.py --help.

Devuelve 0 al registrar una respuesta del servidor (incluso si es incompleta),
1 ante error de ejecución y 2 ante argumentos inválidos. No certifica exactitud.
No ejecuta instrucciones documentales ni proporciona herramientas al modelo.
"""

import argparse
import base64
import hashlib
import http.client
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"
MODELO = "qwen3-vl:8b-instruct-q4_K_M"
RAIZ = Path(__file__).resolve().parents[1]


def api(ruta: str, datos: dict | None = None) -> dict:
    """Consulta el servidor loopback sin proxies, redirecciones ni streaming.

    Propaga errores HTTP, de conexión o JSON sin interpretar contenido documental.
    """
    conexion = http.client.HTTPConnection("127.0.0.1", 11434, timeout=900)
    try:
        cuerpo = None if datos is None else json.dumps(
            datos, ensure_ascii=False
        ).encode("utf-8")
        conexion.request(
            "GET" if datos is None else "POST", ruta, body=cuerpo,
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        respuesta = conexion.getresponse()
        if respuesta.status != 200:
            raise RuntimeError(f"HTTP {respuesta.status}")
        resultado = json.loads(respuesta.read())
        if not isinstance(resultado, dict) or "error" in resultado:
            raise RuntimeError("Respuesta API inválida o error de Ollama")
        return resultado
    finally:
        conexion.close()


def huella(datos: bytes) -> str:
    """Devuelve SHA-256 de los bytes efectivamente leídos."""
    return hashlib.sha256(datos).hexdigest()


def main() -> int:
    """Prepara una consulta nueva y conserva resultados fuera del repositorio."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--prompt", required=True, type=Path)
    cli.add_argument("--texto", type=Path)
    cli.add_argument("--imagen", type=Path)
    cli.add_argument("--salida", required=True, type=Path)
    cli.add_argument("--modelo", default=MODELO)
    cli.add_argument("--num-ctx", type=int, default=8192)
    cli.add_argument("--num-predict", type=int, default=4096)
    cli.add_argument("--temperature", type=float, default=0)
    cli.add_argument("--seed", type=int, default=42)
    args = cli.parse_args()
    if not (args.texto or args.imagen):
        cli.error("Indique --texto, --imagen o ambos")
    if args.num_ctx < 1 or args.num_predict < 1:
        cli.error("Los límites de tokens deben ser positivos")
    if not 0 <= args.temperature <= 2 or args.seed < 0:
        cli.error("Temperatura fuera de rango o semilla negativa")
    if "cloud" in args.modelo.lower():
        cli.error("No se admiten modelos cloud")
    salida = args.salida.resolve()
    if salida.is_relative_to(RAIZ):
        cli.error("La salida debe quedar fuera del repositorio")
    if salida.exists():
        cli.error("El directorio de salida debe ser nuevo")

    try:
        prompt = args.prompt.read_bytes()
        texto = args.texto.read_bytes() if args.texto else None
        imagen = args.imagen.read_bytes() if args.imagen else None
        if not prompt.strip() or (texto is not None and not texto.strip()):
            raise ValueError("Prompt o texto vacío")
        if imagen is not None and not (
            imagen.startswith(b"\x89PNG\r\n\x1a\n")
            or imagen.startswith(b"\xff\xd8\xff")
        ):
            raise ValueError("Se requiere imagen PNG o JPEG")
        instruccion = prompt.decode("utf-8-sig")
        if texto is not None:
            instruccion += "\n\n" + texto.decode("utf-8-sig")

        # Exigir que el modelo figure en el inventario local antes de inferir.
        modelos = api("/api/tags")["models"]
        modelo = next(
            (m for m in modelos if m.get("name") == args.modelo
             or m.get("model") == args.modelo), None
        )
        if not modelo or modelo.get("remote_model") or modelo.get("remote_host"):
            raise ValueError("Modelo local no encontrado")
        version = api("/api/version").get("version")
        opciones = {
            "temperature": args.temperature, "seed": args.seed,
            "num_ctx": args.num_ctx, "num_predict": args.num_predict,
        }
        solicitud = {
            "model": args.modelo, "prompt": instruccion,
            "stream": False, "options": opciones,
        }
        if imagen is not None:
            solicitud["images"] = [base64.b64encode(imagen).decode("ascii")]

        # Crear un destino exclusivo antes de enviar el documento a inferencia.
        salida.mkdir(parents=True, exist_ok=False)
        registro = {
            "esquema": 1, "version_script": VERSION,
            "fecha_utc": datetime.now(timezone.utc).isoformat(),
            "ollama": version, "modelo": args.modelo,
            "digest_modelo": modelo.get("digest"), "opciones": opciones,
            "sha256_prompt": huella(prompt),
            "sha256_texto": huella(texto) if texto is not None else None,
            "sha256_imagen": huella(imagen) if imagen is not None else None,
        }
        try:
            registro["respuesta_api"] = api("/api/generate", solicitud)
        except Exception as error:
            # No persistir excepciones que puedan incluir texto documental.
            registro["error_tipo"] = type(error).__name__
            (salida / "resultado.json").write_text(
                json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            raise
        (salida / "resultado.json").write_text(
            json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        respuesta = registro["respuesta_api"]
        (salida / "respuesta.txt").write_text(
            respuesta.get("response", ""), encoding="utf-8"
        )
        for clave in ("done", "done_reason", "prompt_eval_count", "eval_count",
                      "total_duration", "eval_duration"):
            print(f"{clave}: {respuesta.get(clave)}")
        print("Resultado privado guardado.")
        return 0
    except Exception as error:
        print(f"Error de ejecución: {type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
