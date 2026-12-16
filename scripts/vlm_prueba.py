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
    
    # Prepara una conexión HTTP con el servidor local de Ollama (puerto 11434), con un tiempo de espera de 15 minutos.
    conexion = http.client.HTTPConnection("127.0.0.1", 11434, timeout=900)
   
    try:
        # Convierte los datos a JSON codificado en UTF-8.
        # Si no hay datos, el cuerpo de la solicitud será None.
        cuerpo = None if datos is None else json.dumps(
            datos, ensure_ascii=False
        ).encode("utf-8")

        # Envía una solicitud HTTP al endpoint indicado.
        # Utiliza GET si no hay datos y POST en caso contrario.
        # Especifica que el contenido enviado es JSON UTF-8.
        conexion.request(
            "GET" if datos is None else "POST", ruta, body=cuerpo,
            headers={"Content-Type": "application/json; charset=utf-8"},
        )

        # Obtiene la respuesta HTTP del servidor.
        respuesta = conexion.getresponse()

        # Verifica que el servidor responda con HTTP 200.
        # Si recibe otro código, genera una excepción.
        if respuesta.status != 200:
            raise RuntimeError(f"HTTP {respuesta.status}")

        # Lee la respuesta y convierte el JSON a un objeto Python.
        resultado = json.loads(respuesta.read())

        # Valida que la respuesta sea un diccionario
        # y que no contenga la clave "error".
        if not isinstance(resultado, dict) or "error" in resultado:
            raise RuntimeError("Respuesta API inválida o error de Ollama")

        # Devuelve el resultado validado al código que llamó la función.
        return resultado

    finally:
        # Cierra la conexión HTTP, incluso si ocurre una excepción.
        conexion.close()


def huella(datos: bytes) -> str:
    """
    Calcula la huella digital SHA-256 de los datos recibidos.

    Parámetros:
        datos (bytes): Contenido binario de un archivo.

    Retorna:
        str: Hash SHA-256 de 64 caracteres hexadecimales.
    """

    # Calcula el hash SHA-256 de los datos binarios recibidos.
    # hexdigest() convierte el hash en una cadena hexadecimal.
    return hashlib.sha256(datos).hexdigest()


def main() -> int:
    """
    Prepara una consulta al modelo VLM mediante Ollama.
    Valida los archivos y parámetros de entrada, ejecuta
    la inferencia y conserva los resultados fuera del repositorio.
    Devuelve 0 si finaliza correctamente y 1 si ocurre un error.
    """

    # ---------------------------------------------------------
    # 1. CONFIGURACIÓN DE ARGUMENTOS DE EJECUCIÓN
    # Define los archivos de entrada y salida, el modelo VLM
    # y los parámetros de inferencia configurables desde la
    # consola o mediante launch.json de VS Code.
    # ---------------------------------------------------------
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

    # ---------------------------------------------------------
    # 2. VALIDACIÓN DE PARÁMETROS DE EJECUCIÓN
    # Verifica que se proporcione al menos un archivo de texto
    # o imagen, que los parámetros numéricos sean válidos
    # y que no se seleccionen modelos identificados como cloud.
    # Exige una carpeta de salida nueva y fuera del repositorio.
    # ---------------------------------------------------------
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
        # -----------------------------------------------------
        # 3. LECTURA Y VALIDACIÓN DE ARCHIVOS DE ENTRADA
        # Lee los archivos en formato binario para conservar
        # sus bytes originales y calcular posteriormente SHA-256.
        # Rechaza textos vacíos e imágenes que no presenten
        # las firmas binarias correspondientes a PNG o JPEG.
        # -----------------------------------------------------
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

        # -----------------------------------------------------
        # 4. CONSTRUCCIÓN DE LAS INSTRUCCIONES PARA EL MODELO
        # Convierte el prompt de bytes a texto UTF-8.
        # Si existe un archivo de texto adicional, incorpora
        # su contenido al prompt, separado por dos saltos
        # de línea, formando una única instrucción.
        # -----------------------------------------------------
        instruccion = prompt.decode("utf-8-sig")
        if texto is not None:
            instruccion += "\n\n" + texto.decode("utf-8-sig")

        # -----------------------------------------------------
        # 5. VERIFICACIÓN DEL MODELO LOCAL EN OLLAMA
        # Consulta el inventario de modelos disponibles.
        # Comprueba que el modelo solicitado exista y rechaza
        # aquellos identificados mediante campos de conexión
        # remota. Obtiene la versión del servidor Ollama
        # para incorporarla al registro de trazabilidad.
        # -----------------------------------------------------
        modelos = api("/api/tags")["models"]
        modelo = next(
            (m for m in modelos if m.get("name") == args.modelo
             or m.get("model") == args.modelo), None
        )
        if not modelo or modelo.get("remote_model") or modelo.get("remote_host"):
            raise ValueError("Modelo local no encontrado")
        version = api("/api/version").get("version")

        # -----------------------------------------------------
        # 6. CONFIGURACIÓN DE LOS PARÁMETROS DE INFERENCIA
        # Define temperatura, semilla, ventana de contexto
        # y límite de tokens generados.
        # Construye la solicitud para la API de Ollama.
        # Si existe una imagen, la incorpora en Base64.
        # Desactiva streaming para recibir un único JSON.
        # -----------------------------------------------------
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

        # -----------------------------------------------------
        # 7. CREACIÓN DEL DIRECTORIO Y REGISTRO DE TRAZABILIDAD
        # Crea una carpeta exclusiva para esta ejecución.
        # Registra fecha UTC, versiones, modelo, configuración
        # y huellas SHA-256 de los archivos utilizados.
        # Las huellas identifican el contenido original sin
        # almacenar los documentos dentro del registro.
        # -----------------------------------------------------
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

        # -----------------------------------------------------
        # 8. EJECUCIÓN DE LA INFERENCIA CON OLLAMA
        # Envía la solicitud al endpoint /api/generate.
        # Si ocurre una excepción, registra únicamente
        # su tipo para evitar almacenar mensajes que puedan
        # contener información sensible de los documentos.
        # Conserva el registro del error antes de propagarlo.
        # -----------------------------------------------------
        try:
            registro["respuesta_api"] = api("/api/generate", solicitud)
        except Exception as error:
            registro["error_tipo"] = type(error).__name__
            (salida / "resultado.json").write_text(
                json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            raise

        # -----------------------------------------------------
        # 9. ALMACENAMIENTO DE LOS RESULTADOS
        # Guarda resultado.json con la trazabilidad y la
        # respuesta completa devuelta por la API de Ollama.
        # Guarda respuesta.txt con el texto generado por
        # el modelo para facilitar su posterior revisión.
        # -----------------------------------------------------
        (salida / "resultado.json").write_text(
            json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        respuesta = registro["respuesta_api"]
        (salida / "respuesta.txt").write_text(
            respuesta.get("response", ""), encoding="utf-8"
        )

        # -----------------------------------------------------
        # 10. PRESENTACIÓN DE MÉTRICAS Y FINALIZACIÓN
        # Muestra el estado de finalización, cantidad de tokens
        # procesados y generados, y tiempos de ejecución
        # reportados por Ollama.
        # Devuelve 0 para indicar una ejecución exitosa.
        # -----------------------------------------------------
        for clave in ("done", "done_reason", "prompt_eval_count", "eval_count",
                      "total_duration", "eval_duration"):
            print(f"{clave}: {respuesta.get(clave)}")
        print("Resultado privado guardado.")
        return 0

    # ---------------------------------------------------------
    # 11. MANEJO GENERAL DE ERRORES
    # Captura las excepciones durante el procesamiento.
    # Muestra únicamente el nombre del tipo de error,
    # evitando exponer posibles datos sensibles.
    # Devuelve 1 para indicar que la ejecución falló.
    # ---------------------------------------------------------
    except Exception as error:
        print(f"Error de ejecución: {type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
