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
# TAREA          : VLM-004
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
# 2026-12-14  0.1.0     CHATGPT   VLM-003A: documentación técnica sin cambio de versión ejecutable.
# 2026-12-14  0.1.0     CHATGPT   VLM-004: precisiones documentales de auditoría, sin cambio funcional.
# =============================================================================
"""Cliente de una consulta experimental a Ollama local (VLM-003/P02).

Es el punto de entrada compartido por F5 y CLI: main lee la configuración,
ejecutar coordina preparar, comprobación del modelo, inferencia y persistencia.
Python valida, transporta y registra evidencia; el VLM genera la respuesta
textual. No prepara PDF, ejecuta OCR, clasifica, contrasta ni evalúa exactitud.
Entradas: JSON privado, prompt UTF-8 y un TXT y/o una imagen PNG/JPEG.
Salidas: nueva carpeta externa con respuesta.txt y resultado.json; diagnóstico
sin contenido documental en consola. Requiere Python 3.11 estándar, Ollama y
modelo local previamente preparados; operación autorizada y desconectada.

Ejecutar F5 o python scripts/vlm_prueba.py [--config archivo.json].
Código 0: respuesta registrada (no certifica completitud). 1: fallo de ejecución.
2: argumentos, configuración, entrada o destino inválidos. Guía operativa:
docs/vlm-direct/p02.md; arquitectura, contratos y puntos de extensión:
docs/vlm-direct/arquitectura-tecnica.md.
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

# Identidad instrumental y valores solicitados; no representan opciones efectivas.
VERSION = "0.1.0"
RAIZ = Path(__file__).resolve().parents[1]
CONFIG = RAIZ / "local" / "vlm.json"
MODELO = "qwen3-vl:8b-instruct-q4_K_M"
PROMPT = "agents/tasks/VLM-003/p02-prompt.txt"
OPCIONES = {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 4096}
METRICAS = ("done", "done_reason", "prompt_eval_count", "eval_count", "total_duration",
            "load_duration", "prompt_eval_duration", "eval_duration")
# Límites por entrada y cuerpo HTTP en bytes; acotan lecturas, no RAM total.
MAX_BYTES = 32 * 1024**2
MAX_RESPUESTA = 64 * 1024**2


class ErrorPrueba(RuntimeError):
    """Error de diagnóstico controlado, sin texto o rutas de documentos.

    api y comprobar_modelo lo lanzan ante condiciones conocidas; ejecutar
    registra su mensaje como causa segura. No construirlo con mensajes crudos
    del servidor ni datos documentales: su texto puede aparecer en consola.
    """


def api(ruta: str, datos: dict | None = None, *, segundos: int = 900) -> dict:
    """Envía una solicitud HTTP a Ollama y devuelve su objeto JSON deserializado.

    Invocada por comprobar_modelo (preflight) y ejecutar (inferencia).
    ruta: endpoint relativo fijo elegido por el invocador, no URL documental.
    datos: None selecciona GET; dict selecciona POST con JSON UTF-8.
    segundos: timeout de socket en segundos, no plazo total de la consulta.
    Devuelve dict sin clave error; no valida todo su esquema. Propaga ErrorPrueba
    para estado HTTP distinto de 200, cuerpo mayor a 64 MiB u objeto inválido;
    errores de conexión/lectura (OSError, HTTPException), serialización
    (TypeError, ValueError) y decodificación JSON (ValueError).
    Efecto: conexión directa a 127.0.0.1:11434, cerrada en finally; no sigue
    redirecciones ni usa proxies. Requiere servidor local confiable preparado.
    """
    conexion = http.client.HTTPConnection("127.0.0.1", 11434, timeout=segundos)
    try:
        # Serializar el dict sin NaN; datos=None identifica el GET de preflight.
        # Para generate el JSON contiene el prompt y, si aplica, imagen base64.
        cuerpo = None if datos is None else json.dumps(
            datos, ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
        # ENVÍO HTTP: aquí sale el POST /api/generate al servidor loopback
        # cuando ejecutar invoca api con solicitud. No hay herramientas ni URL externa.
        conexion.request("GET" if datos is None else "POST", ruta, body=cuerpo,
                         headers={"Content-Type": "application/json; charset=utf-8"})
        # RECEPCIÓN: getresponse obtiene estado/cabeceras; no seguir un 3xx ni
        # consumir el cuerpo de error, que podría contener información reservada.
        respuesta = conexion.getresponse()
        if respuesta.status != 200:
            raise ErrorPrueba(f"HTTP_{respuesta.status}")
        # Leer hasta un byte adicional para detectar exceso; deserializar el
        # objeto completo solo si cabe. Se conserva su contenido, no el formato HTTP.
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
    """Devuelve SHA-256 hexadecimal (64 caracteres) de datos, un objeto bytes.

    preparar lo usa sobre las entradas originales y el prompt compuesto UTF-8;
    no sobre el JSON serializado. No lee archivos ni publica huellas.
    """
    return hashlib.sha256(datos).hexdigest()


def ruta_local(valor: str, *, relativa: bool = False) -> Path:
    """Resuelve una ruta existente para preparar, sin abrirla ni crearla.

    valor: cadena no vacía; relativa=False exige absoluta. Solo el prompt usa
    relativa=True, que resuelve las rutas relativas desde RAIZ del checkout,
    no desde la ubicación del JSON. Devuelve Path canónico existente.
    Propaga ValueError ante formato/UNC no admitido y errores de resolución
    (OSError y, según plataforma, RuntimeError por bucles de enlaces).
    No verifica que toda unidad mapeada sea local ni que exista autorización;
    preparar valida el tipo y la ubicación del destino posteriormente.
    """
    if not isinstance(valor, str) or not valor or valor.startswith(("\\\\", "//")):
        raise ValueError("ruta inválida")
    ruta = Path(valor)
    if not ruta.is_absolute():
        if not relativa:
            raise ValueError("ruta absoluta requerida")
        ruta = RAIZ / ruta
    # Resolver enlaces antes de que preparar compruebe el destino fuera de Git.
    ruta = ruta.resolve(strict=True)
    if str(ruta).startswith(("\\\\", "//")):
        raise ValueError("ruta no local")
    return ruta


def leer(ruta: Path) -> bytes:
    """Lee en modo binario un archivo existente, sin modificarlo.

    ruta: Path resuelto por ruta_local. Devuelve bytes no vacíos (hasta 32 MiB).
    Propaga ValueError para entrada no regular, vacía o excesiva, y OSError
    ante fallo de acceso/lectura. preparar decodifica o valida la firma después.
    Requiere fuentes estables, autorizadas y sin escritores concurrentes.
    """
    if not ruta.is_file():
        raise ValueError("entrada no regular")
    with ruta.open("rb") as archivo:
        datos = archivo.read(MAX_BYTES + 1)
    if not datos or len(datos) > MAX_BYTES:
        raise ValueError("entrada vacía o excesiva")
    return datos


def preparar(config: dict) -> tuple[dict, dict, Path]:
    """Valida el JSON privado y construye los datos de una única consulta.

    config: dict con modo, resultados, rutas según modo y opciones admitidas;
    consultar el contrato de configuración en arquitectura-tecnica.md. No
    modifica el dict recibido ni lee las rutas de las modalidades no elegidas.
    Devuelve (solicitud, registro, resultados): payload dict para generate,
    registro dict inicial con identidad, opciones y huellas, y Path de una raíz
    existente fuera del checkout. No crea corridas ni contacta con Ollama.
    Propaga ValueError por validación o UTF-8 inválido, KeyError por campo
    obligatorio ausente, OSError de archivos/rutas y TypeError u OverflowError
    en conversiones/operaciones inválidas; otros fallos de resolución pueden
    propagarse. ejecutar transforma los errores previstos en código 2.
    Precondición: archivos locales autorizados y estables; una imagen por firma
    PNG/JPEG no implica decodificación válida. No introduce historial ni tools.
    """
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
    # Superponer únicamente las opciones admitidas; no variar parámetros por modo.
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
    # Cargar la instrucción común desde archivo; la huella usa bytes crudos y
    # el prompt para el VLM se decodifica sin BOM (si existe).
    prompt = leer(ruta_local(config.get("prompt", PROMPT), relativa=True))
    instruccion = prompt.decode("utf-8-sig")
    if not instruccion.strip():
        raise ValueError("prompt vacío")
    texto = imagen = None
    # Contrato de generate, sin historial: un objeto nuevo por corrida.
    solicitud = {"model": modelo, "prompt": instruccion, "stream": False, "options": opciones}
    if modo in ("texto", "ambos"):
        texto = leer(ruta_local(config["texto"]))
        contenido = texto.decode("utf-8-sig")
        if not contenido.strip() or "\x00" in contenido:
            raise ValueError("texto inválido")
        # Texto nativo se añade literalmente al prompt; no resumir ni corregir.
        solicitud["prompt"] += "\n\n" + contenido
    if modo in ("imagen", "ambos"):
        imagen = leer(ruta_local(config["imagen"]))
        if not imagen.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("firma PNG/JPEG requerida")
        # Ollama espera una lista de cadenas base64, no rutas de imágenes.
        # Solo se valida firma; conservar bytes para la huella antes de codificar.
        solicitud["images"] = [base64.b64encode(imagen).decode("ascii")]
    # Registro inicial: identidad y SHA-256 de fuentes efectivamente leídas.
    # sha256_prompt_enviado acredita contenido preparado tras decodificar/
    # concatenar antes de preflight; no prueba transmisión efectiva.
    # null y metadatos_no_disponibles no presuponen valores de inferencia.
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
    """Indica si el dict recibido tiene remote_model o remote_host no vacíos.

    comprobar_modelo lo aplica a tags y show. Devuelve bool por presencia
    de indicadores truthy, no prueba que el servidor esté desconectado.
    """
    return any(objeto.get(k) for k in ("remote_model", "remote_host"))


def comprobar_modelo(registro: dict) -> None:
    """Comprueba la instalación del modelo antes de permitir la inferencia.

    registro: dict mutable preparado por preparar, con modelo y timeout en
    segundos. Invocada por ejecutar después de crear la carpeta de corrida.
    Consulta version y tags mediante GET y show mediante POST con solo modelo.
    Actualiza in situ ollama, digest_modelo si está disponible, capabilities y
    verificacion_modelo al superar el preflight; retorna None. Una excepción
    puede dejar metadatos parciales en el registro.
    Propaga ErrorPrueba por inventario inválido, coincidencia no única o
    evidencia remota/insuficiente, además de errores de api. No descarga pesos
    ni envía el documento en estas llamadas. Requiere servidor local estable;
    tamaño y model_info son evidencia declarada, no autenticación de pesos.
    """
    segundos = registro["segundos_timeout_socket"]
    modelo = registro["modelo"]
    registro["ollama"] = api("/api/version", segundos=segundos).get("version")
    inventario = api("/api/tags", segundos=segundos).get("models")
    if not isinstance(inventario, list):
        raise ErrorPrueba("inventario_modelos_invalido")
    # Coincidencia única de etiqueta; tamaño positivo no prueba identidad de pesos.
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
    """Devuelve etiqueta + UTC (microsegundos) + UUID aleatorio hexadecimal.

    etiqueta: cadena ya validada por preparar, no nombre de fuente. ejecutar
    usa el resultado como nombre de carpeta; la exclusividad real corresponde
    a mkdir sin exist_ok. No crea archivos ni comprueba colisiones por sí sola.
    """
    return etiqueta + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + uuid4().hex


def escribir(ruta: Path, texto: str) -> None:
    """Crea un archivo de texto UTF-8 sin traducir saltos de línea ni sobrescribir.

    ruta: Path con padre ya creado por ejecutar; texto: str a persistir.
    Retorna None. Propaga OSError (incluye FileExistsError) o UnicodeError de
    codificación. Efecto: escritura en modo x; un fallo puede dejar archivo
    parcial. ejecutar la usa para respuesta.txt y resultado.json privados.
    """
    with ruta.open("x", encoding="utf-8", newline="") as archivo:
        archivo.write(texto)


def ejecutar(config: dict) -> int:
    """Orquesta una consulta desde configuración hasta artefactos y diagnóstico.

    config: dict leído por main; preparar valida y construye payload y registro.
    Crea carpeta exclusiva en la raíz externa, comprueba modelo local, llama
    a generate una sola vez y guarda la respuesta textual y el JSON de evidencia.
    Devuelve 0 si guarda ambos, incluso con done falso/ausente o con
    done_reason=length; 1 ante
    fallos previstos de API/modelo/persistencia, 2 si preparación o creación
    de carpeta falla. No evalúa exactitud ni completitud.
    Los bloques except delimitan los errores previstos; excepciones no
    contempladas (por ejemplo RuntimeError de resolución de enlaces,
    interrupción o falta de memoria) pueden propagarse. Tras crear corrida,
    intenta conservar JSON de diagnóstico ante fallo previsto. Si guardar
    JSON falla, retorna 1 incluso si respuesta.txt ya existe.
    Efectos: lectura local, cuatro llamadas API en éxito, escrituras privadas
    y consola filtrada. segundos_cliente es tiempo monotónico desde después de
    preparar y mkdir hasta antes del JSON final, no duración total ni ns.
    Requiere entorno autorizado, servidor confiable, sin red para datos reales
    y directorios/ACL estables; no ejecutar desde pruebas con datos reales.
    """
    try:
        solicitud, registro, raiz = preparar(config)
        salida = raiz / nueva_corrida(registro["etiqueta"])
        # Reservar destino antes de la red; mkdir exclusivo impide pisar corridas.
        # 0o700 es modo solicitado, no garantía de ACL en Windows.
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
        # INFERENCIA: único envío de datos al VLM; api serializa, realiza POST
        # y devuelve el objeto recibido. No reenviar context ni thinking.
        respuesta = api("/api/generate", solicitud, segundos=registro["segundos_timeout_socket"])
        # Preservar el objeto íntegro, incluidos campos no previstos, para cotejo.
        # No convertir done_reason en una conclusión de completitud documental.
        registro["respuesta_api"] = respuesta
        registro["metadatos"] = {k: respuesta.get(k) for k in METRICAS}
        registro["metadatos_no_disponibles"] = [k for k in METRICAS if respuesta.get(k) is None]
        if not isinstance(respuesta.get("response"), str):
            raise ErrorPrueba("respuesta_textual_ausente")
        etapa = "guardar_texto"
        # Persistir primero el texto exacto, sin interpretar tablas o cálculos.
        escribir(salida / "respuesta.txt", respuesta["response"])
        registro["estado"] = "respuesta_registrada"
        codigo = 0
    except (ErrorPrueba, OSError, ValueError, TypeError, http.client.HTTPException) as error:
        # Registrar etapa y tipo controlados; nunca copiar la excepción cruda.
        registro["estado"] = "error"
        registro["error"] = {"etapa": etapa, "tipo": type(error).__name__}
        if isinstance(error, ErrorPrueba):
            registro["error"]["causa"] = str(error)
        print(f"Error en {etapa}: {registro['error'].get('causa', type(error).__name__)}.",
              file=sys.stderr)
    # Tiempo monotónico cliente: excluye preparación, mkdir y escritura JSON final.
    registro["segundos_cliente"] = time.monotonic() - inicio
    try:
        # Intentar JSON incluso en fallo previsto; si falla, no declarar éxito.
        # El JSON reserializado preserva datos, no bytes/espaciado de la respuesta HTTP.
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
    """Analizador argparse usado por main para evitar eco de argumentos inválidos.

    Conserva el comportamiento normal de --help; el mensaje de error es
    genérico. No constituye un filtro de toda posible excepción del proceso.
    """

    def error(self, message: str) -> None:
        """Recibe message (str) de argparse y lo descarta deliberadamente.

        No retorna: self.exit provoca SystemExit(2) con diagnóstico genérico
        en stderr, sin repetir argumentos que puedan contener rutas privadas.
        """
        self.exit(2, "Argumentos inválidos. Consulte --help.\n")


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada común de F5, CLI y pruebas de configuración.

    argv: lista de argumentos sin el nombre del script; None usa sys.argv.
    --config admite Path y por defecto usa RAIZ/local/vlm.json; una ruta CLI
    relativa se interpreta desde el cwd. Lee JSON UTF-8 con BOM permitido.
    Devuelve 2 si falla lectura/parseo previstos o el código devuelto por
    ejecutar. argparse puede lanzar SystemExit(0) por --help o SystemExit(2)
    por argumentos inválidos; no intercepta excepciones ajenas a sus except.
    No solicita datos interactivos ni escribe configuración. El bloque
    __main__ convierte el retorno en código de salida de proceso.
    """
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
