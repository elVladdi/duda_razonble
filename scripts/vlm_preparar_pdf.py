# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : vlm_preparar_pdf.py
# COMPONENTE     : Preparación experimental de PDF
# OBJETIVO       : Preparar páginas y enlazar opcionalmente una consulta VLM-003.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-14
# ÚLTIMA REVISIÓN: 2026-12-14
# VERSIÓN        : 0.1.1
#
# TAREA          : VLM-004
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : P03
#
# ENTRADAS       : JSON privado, PDF local absoluto, opciones de render y selección.
# SALIDAS        : TXT/PNG por página, manifiesto privado e inferencia opcional.
# DEPENDENCIAS   : Python 3.11, PyMuPDF 1.26.7 y cliente VLM-003.
# RESTRICCIONES  : Sin OCR, red propia, modificación de originales ni salida en repositorios.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-14  0.1.0     CHATGPT   Implementación inicial de VLM-004.
# 2026-12-14  0.1.1     CHATGPT   Diagnóstico explícito de PDF vacío o fuera de límite.
# =============================================================================
"""Preparación local VLM-004 (P03) antes del cliente VLM-003.

F5 «VLM-004 — preparar PDF» o python scripts/vlm_preparar_pdf.py
[--config archivo.json]. Lee local/vlm-pdf.json por defecto. Prepara todas
las páginas, TXT nativo con sort=True y PNG de página visible completa.
Python registra evidencia; solo si se solicita, el cliente auditado envía
una página al modelo. No clasifica, contrasta ni interpreta tablas.
Requiere PyMuPDF instalado localmente, sin instalación en ejecución.
Códigos 0: preparación completa y consulta registrada si se pidió;
1: fallo operativo o cobertura incompleta; 2: configuración/selección inválida.
Guía, contratos y límites: docs/vlm-direct/p03.md.
"""

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import vlm_prueba as vlm

VERSION = "0.1.1"
CONFIG = vlm.RAIZ / "local" / "vlm-pdf.json"
DPI = 150
MAX_PAGINAS = 100
MAX_PIXELES = 12_000_000
MAX_LADO = 6000
# Reutilizar límite de entrada del cliente para PDF y cada representación.
MAX_BYTES = vlm.MAX_BYTES
ERRORES = (OSError, ValueError, TypeError, RuntimeError, OverflowError, MemoryError)


class ErrorPreparacion(RuntimeError):
    """Causa diagnóstica controlada, nunca texto crudo del motor PDF."""


def causa(error: Exception) -> str:
    """Devuelve causa propia o nombre de excepción, sin datos del documento."""
    return str(error) if isinstance(error, ErrorPreparacion) else type(error).__name__


def configurar(config: dict) -> tuple[Path, Path, int, bool, int, dict]:
    """Valida parámetros de preparación antes de crear una corrida.

    config: objeto JSON conforme a p03.md; pdf y resultados absolutos,
    dpi entero entre 72 y 300, inferir bool explícito (default false),
    pagina entero 1-based (default 1), vlm dict de opciones del cliente.
    Devuelve PDF, raíz externa, dpi, decisión, página y copia de opciones.
    No abre PDF, crea archivos ni consulta Ollama. Propaga ValueError,
    KeyError, TypeError y errores de resolución de rutas. La existencia de
    la página se comprueba después de abrir el PDF; solo importa al inferir.
    """
    permitidos = {"pdf", "resultados", "dpi", "inferir", "pagina", "vlm"}
    if not isinstance(config, dict) or set(config) - permitidos:
        raise ValueError("configuración PDF inválida")
    pdf = vlm.ruta_local(config["pdf"])
    raiz = vlm.ruta_local(config["resultados"])
    if not pdf.is_file() or not raiz.is_dir() or raiz.is_relative_to(vlm.RAIZ):
        raise ValueError("fuente o destino inválido")
    # Misma frontera que VLM-003: tampoco escribir en otros clones detectados.
    if any((p / ".git").exists() for p in (raiz, *raiz.parents)):
        raise ValueError("destino dentro de repositorio")
    dpi = config.get("dpi", DPI)
    inferir = config.get("inferir", False)
    pagina = config.get("pagina", 1)
    opciones = config.get("vlm", {})
    if type(dpi) is not int or not 72 <= dpi <= 300:
        raise ValueError("dpi inválido")
    if type(inferir) is not bool or type(pagina) is not int or pagina < 1:
        raise ValueError("selección inválida")
    if not isinstance(opciones, dict) or set(opciones) - {
        "modo", "prompt", "modelo", "etiqueta", "segundos", "opciones"
    }:
        raise ValueError("configuración VLM inválida")
    if opciones.get("modo", "imagen") not in ("texto", "imagen", "ambos"):
        raise ValueError("modo VLM inválido")
    return pdf, raiz, dpi, inferir, pagina, opciones.copy()


def ficha_pagina(numero: int) -> dict:
    """Crea ficha 1-based pendiente, sin inventar dimensiones ni artefactos."""
    return {
        "pagina": numero, "dimensiones_pt": None, "rotacion_grados": None,
        "texto": {"estado": "no_procesado", "caracteres": None, "artefacto": None},
        "png": {"estado": "no_procesado", "dpi_efectivo": None,
                "dimensiones_px": None, "artefacto": None},
        "errores": [], "avisos_motor": 0,
    }


def artefacto(ruta: Path, datos: bytes) -> dict:
    """Describe bytes ya persistidos en la carpeta, sin incluir rutas absolutas."""
    return {"archivo": ruta.name, "bytes": len(datos), "sha256": vlm.huella(datos)}


def preparar_pagina(doc, fitz, ficha: dict, salida: Path, dpi: int) -> None:
    """Extrae y renderiza una página, actualizando su ficha independientemente.

    doc/fitz: documento y módulo PyMuPDF abiertos por preparar_documento.
    ficha: dict pendiente con número 1-based; salida: directorio exclusivo;
    dpi: resolución solicitada en píxeles por pulgada (72–300).
    Retorna None y modifica ficha in situ. Errores previstos se registran
    por etapa, sin impedir la otra representación ni las páginas siguientes.
    TXT conserva exactamente get_text("text", sort=True), incluso vacío;
    PNG representa page.rect (CropBox visible y rotación), RGB opaco, con
    anotaciones renderizables y sin recorte adicional. Límites de raster
    se comprueban antes de pedir pixmap; no constituyen sandbox de memoria.
    """
    numero = ficha["pagina"]
    prefijo = f"pagina-{numero:04d}"
    try:
        pagina = doc.load_page(numero - 1)
        rect = pagina.rect
        if not all(math.isfinite(v) for v in (rect.width, rect.height)):
            raise ErrorPreparacion("dimensiones_invalidas")
        ficha["dimensiones_pt"] = [rect.width, rect.height]
        ficha["rotacion_grados"] = pagina.rotation
    except ERRORES as error:
        ficha["texto"]["estado"] = ficha["png"]["estado"] = "error"
        ficha["errores"].append({"etapa": "cargar_pagina", "causa": causa(error)})
        return

    try:
        # Orden de lectura de PyMuPDF de P02, sin strip para el artefacto.
        # La comprobación de blancos solo determina estado, no suficiencia.
        texto = pagina.get_text("text", sort=True)
        ficha["texto"]["caracteres"] = len(texto)
        datos = texto.encode("utf-8")
        if len(datos) > MAX_BYTES:
            raise ErrorPreparacion("limite_bytes_texto")
        ruta = salida / (prefijo + ".txt")
        vlm.escribir(ruta, texto)
        ficha["texto"]["artefacto"] = artefacto(ruta, datos)
        ficha["texto"]["estado"] = "no_vacio" if texto.strip() else "vacio"
    except ERRORES as error:
        ficha["texto"]["estado"] = "error"
        ficha["errores"].append({"etapa": "extraer_texto", "causa": causa(error)})

    try:
        # Calcular envolvente entera en píxeles antes de reservar RGB (3 bytes/px).
        escala = dpi / 72
        if rect.width <= 0 or rect.height <= 0:
            raise ErrorPreparacion("dimensiones_invalidas")
        # Evita convertir coordenadas desmesuradas a IRect de enteros C.
        if max(rect.width, rect.height) * escala > MAX_LADO:
            raise ErrorPreparacion("limite_render")
        caja = (rect * fitz.Matrix(escala, escala)).irect
        if (min(caja.width, caja.height) <= 0 or
                max(caja.width, caja.height) > MAX_LADO or
                caja.width * caja.height > MAX_PIXELES):
            raise ErrorPreparacion("limite_render")
        pix = pagina.get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False, annots=True)
        ficha["png"]["dimensiones_px"] = [pix.width, pix.height]
        ficha["png"]["dpi_efectivo"] = [pix.xres, pix.yres]
        if (max(pix.width, pix.height) > MAX_LADO or
                pix.width * pix.height > MAX_PIXELES):
            raise ErrorPreparacion("limite_render")
        datos = pix.tobytes("png")
        if len(datos) > MAX_BYTES:
            raise ErrorPreparacion("limite_bytes_png")
        ruta = salida / (prefijo + ".png")
        with ruta.open("xb") as archivo:
            archivo.write(datos)
        ficha["png"]["artefacto"] = artefacto(ruta, datos)
        ficha["png"]["estado"] = "generado"
    except ERRORES as error:
        ficha["png"]["estado"] = "error"
        ficha["errores"].append({"etapa": "renderizar", "causa": causa(error)})


def avisos(fitz) -> int:
    """Consume mensajes del motor; conserva únicamente cantidad de líneas."""
    return len(fitz.TOOLS.mupdf_warnings(reset=True).splitlines())


def preparar_documento(pdf: Path, salida: Path, dpi: int, manifiesto: dict) -> None:
    """Procesa el PDF completo, en orden, desde bytes leídos una sola vez.

    Invocada por ejecutar con rutas resueltas y carpeta exclusiva. Actualiza
    manifiesto con identidad SHA-256 de bytes abiertos, versión de PyMuPDF,
    total de páginas, fichas y avisos. Rechaza PDF no válido, cifrado,
    reparado o fuera de límites sin procesar subconjuntos silenciosamente.
    Propaga ImportError por dependencia ausente y errores previstos de
    archivo/motor/límites; ejecutar conserva diagnóstico y cobertura.
    El motor se usa en un solo hilo; se restauran sus opciones de mensajes.
    No escribe el PDF original ni llama al cliente VLM.
    """
    import pymupdf as fitz

    manifiesto["pymupdf"] = fitz.VersionBind
    # Diagnosticar tamaño sin leer el archivo fuera de límite. leer conserva
    # la comprobación acotada de bytes reales; se requieren fuentes estables.
    tamano = pdf.stat().st_size
    if tamano > MAX_BYTES:
        raise ErrorPreparacion("limite_bytes_pdf")
    if tamano == 0:
        raise ErrorPreparacion("pdf_vacio")
    datos = vlm.leer(pdf)
    manifiesto["pdf"] = {"nombre": pdf.name, "bytes": len(datos),
                         "sha256": vlm.huella(datos)}
    if b"%PDF-" not in datos[:1024]:
        raise ErrorPreparacion("firma_pdf_invalida")
    # No permitir que mensajes del parser impriman contenido o rutas privadas.
    # Registrar cantidad de avisos, sin volcar mensajes crudos.
    errores_previos = fitz.TOOLS.mupdf_display_errors()
    avisos_previos = fitz.TOOLS.mupdf_display_warnings()
    fitz.TOOLS.mupdf_display_errors(False)
    fitz.TOOLS.mupdf_display_warnings(False)
    fitz.TOOLS.reset_mupdf_warnings()
    try:
        with fitz.open(stream=datos, filetype="pdf") as doc:
            manifiesto["total_paginas"] = doc.page_count
            if not doc.is_pdf:
                raise ErrorPreparacion("formato_no_pdf")
            if doc.needs_pass or doc.is_encrypted or doc.metadata.get("encryption"):
                raise ErrorPreparacion("pdf_cifrado")
            if doc.is_repaired:
                raise ErrorPreparacion("pdf_reparado_no_admitido")
            if not 1 <= doc.page_count <= MAX_PAGINAS:
                raise ErrorPreparacion("limite_o_ausencia_de_paginas")
            manifiesto["avisos_documento"] += avisos(fitz)
            # Reservar todas las fichas antes de procesar para identificar pendientes.
            manifiesto["paginas"] = [ficha_pagina(i) for i in range(1, doc.page_count + 1)]
            for ficha in manifiesto["paginas"]:
                preparar_pagina(doc, fitz, ficha, salida, dpi)
                ficha["avisos_motor"] = avisos(fitz)
    finally:
        manifiesto["avisos_documento"] += avisos(fitz)
        fitz.TOOLS.mupdf_display_errors(errores_previos)
        fitz.TOOLS.mupdf_display_warnings(avisos_previos)


def cobertura(manifiesto: dict) -> dict:
    """Resume cobertura mecánica, no contenido semántico ni fidelidad visual.

    Una página completa tiene TXT (vacío o no vacío) y PNG generado.
    Con total conocido, contabiliza pendientes incluso si se rechazó el
    documento antes de reservar fichas; representa ese rango sin materializar
    listas enormes. Total desconocido implica pendientes desconocidos.
    """
    paginas = manifiesto["paginas"]
    total = manifiesto["total_paginas"]
    completas = sum(p["texto"]["estado"] in ("vacio", "no_vacio") and
                    p["png"]["estado"] == "generado" for p in paginas)
    fallidas = sum(bool(p["errores"]) for p in paginas)
    intentadas = sum(p["texto"]["estado"] != "no_procesado" or
                     p["png"]["estado"] != "no_procesado" for p in paginas)
    return {
        "total": total, "intentadas": intentadas, "completas": completas,
        "con_error": fallidas, "pendientes": total - intentadas if total is not None else None,
        "rango_sin_fichas": [1, total] if total and not paginas else None,
        "completa": bool(total and completas == total and not manifiesto["error_documento"]),
    }


def inferir_pagina(manifiesto: dict, salida: Path, opciones: dict) -> int:
    """Enlaza una página preparada a ejecutar(config) de VLM-003, sin HTTP propio.

    Precondición: cobertura completa. manifiesto contiene selección 1-based;
    salida es raíz de esta corrida; opciones son configuración del cliente,
    sin rutas de entrada/salida elegibles por el usuario. Muta el registro
    inferencia con selección, estado, código y referencia relativa al único
    subdirectorio creado bajo inferencia/. No cambia modalidad ni usa otras
    páginas. Retorna 0, 1 o 2; errores previstos se traducen en ejecutar.
    Código 0 del cliente acredita registro, no exactitud ni finalización.
    """
    registro = manifiesto["inferencia"]
    numero = registro["pagina"]
    modo = registro["modo"]
    if numero > len(manifiesto["paginas"]):
        registro.update(estado="rechazada", causa="pagina_fuera_de_rango")
        return 2
    ficha = manifiesto["paginas"][numero - 1]
    if modo in ("texto", "ambos") and ficha["texto"]["estado"] == "vacio":
        registro.update(estado="rechazada", causa="texto_vacio_requiere_modo_imagen")
        return 2
    destino = salida / "inferencia"
    destino.mkdir(mode=0o700)
    config = opciones | {"modo": modo, "resultados": str(destino)}
    # El cliente recibe únicamente los artefactos de esta página. El manifiesto
    # vincula sus huellas, no afirma transmisión efectiva ni fidelidad.
    for modalidad, clave in (("texto", "texto"), ("imagen", "png")):
        if modo in (modalidad, "ambos"):
            evidencia = ficha[clave]["artefacto"]
            config[modalidad] = str(salida / evidencia["archivo"])
            registro["entradas"][modalidad] = evidencia
    registro["estado"] = "invocando_cliente"
    codigo = vlm.ejecutar(config)
    registro["codigo_cliente"] = codigo
    corridas = list(destino.iterdir())
    if len(corridas) == 1 and corridas[0].is_dir():
        corrida = corridas[0]
        registro["corrida"] = corrida.relative_to(salida).as_posix()
        if (corrida / "resultado.json").is_file():
            registro["resultado"] = (corrida / "resultado.json").relative_to(salida).as_posix()
        if (corrida / "respuesta.txt").is_file():
            registro["respuesta"] = (corrida / "respuesta.txt").relative_to(salida).as_posix()
    if codigo == 0 and registro["resultado"] and registro["respuesta"]:
        registro["estado"] = "respuesta_registrada"
        return 0
    registro["estado"] = "error_cliente"
    if codigo == 0:
        registro["causa"] = "artefactos_cliente_no_acreditados"
        return 1
    return codigo


def ejecutar(config: dict) -> int:
    """Coordina preparación completa, inferencia opcional y manifiesto privado.

    config: dict leído por main. Crea una corrida P03-UTC-uuid exclusiva;
    guarda manifiesto.json aun ante fallos previstos de dependencia/PDF,
    extracción/render o cliente, si es posible escribir. Devuelve 0 solo
    con cobertura completa y resultado de consulta registrado si se pidió;
    1 por fallo operativo/cobertura incompleta y 2 por config o selección
    inválida. Si falla la escritura final, retorna 1. No garantiza registro
    ante interrupción abrupta ni aislamiento de memoria del parser.
    """
    try:
        pdf, raiz, dpi, solicitar, pagina, opciones = configurar(config)
        salida = raiz / vlm.nueva_corrida("P03")
        salida.mkdir(mode=0o700)
    except (*ERRORES, KeyError):
        print("Configuración o destino PDF inválido.", file=sys.stderr)
        return 2
    manifiesto = {
        "esquema": 1, "version_script": VERSION,
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "pymupdf": None, "pdf": None, "total_paginas": None,
        "render": {"dpi_solicitado": dpi, "colores": "RGB", "alpha": False,
                   "anotaciones": True, "region": "pagina_visible_completa"},
        "extraccion": {"formato": "text", "sort": True, "codificacion": "utf-8"},
        "limites": {"bytes_pdf_y_artefacto": MAX_BYTES, "paginas": MAX_PAGINAS,
                    "pixeles_por_pagina": MAX_PIXELES, "lado_px": MAX_LADO},
        "paginas": [], "avisos_documento": 0, "error_documento": None,
        "inferencia": {"solicitada": solicitar, "pagina": pagina,
                       "modo": opciones.get("modo", "imagen"), "estado": "no_solicitada",
                       "entradas": {}, "codigo_cliente": None, "corrida": None,
                       "resultado": None, "respuesta": None},
    }
    try:
        preparar_documento(pdf, salida, dpi, manifiesto)
    except ImportError:
        manifiesto["error_documento"] = "dependencia_pymupdf_no_disponible"
    except ERRORES as error:
        manifiesto["error_documento"] = causa(error)
    manifiesto["cobertura"] = cobertura(manifiesto)
    completa = manifiesto["cobertura"]["completa"]
    manifiesto["estado_preparacion"] = "completa" if completa else "incompleta"
    codigo = 0 if completa else 1
    if solicitar:
        if not completa:
            manifiesto["inferencia"]["estado"] = "bloqueada_preparacion"
        else:
            try:
                codigo = inferir_pagina(manifiesto, salida, opciones)
            except ERRORES as error:
                manifiesto["inferencia"].update(estado="error_cliente", causa=causa(error))
                codigo = 1
    manifiesto["codigo_salida"] = codigo
    try:
        vlm.escribir(salida / "manifiesto.json", json.dumps(
            manifiesto, ensure_ascii=True, indent=2, allow_nan=False) + "\n")
    except ERRORES:
        print("No se pudo escribir el manifiesto privado.", file=sys.stderr)
        return 1
    print(json.dumps({"cobertura": manifiesto["cobertura"],
                      "estado_preparacion": manifiesto["estado_preparacion"],
                      "estado_inferencia": manifiesto["inferencia"]["estado"],
                      "codigo": codigo}))
    return codigo


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada F5/CLI: lee JSON UTF-8-sig y delega a ejecutar.

    argv=None usa sys.argv; --config Path relativo al cwd o absoluto.
    Sin argumentos lee CONFIG. Retorna 2 por lectura/parseo inválido o el
    código de ejecutar; argparse puede terminar por ayuda/error. No pregunta
    ni instala dependencias. No imprime contenido ni rutas de configuración.
    """
    cli = vlm.ParserSeguro(description=__doc__, allow_abbrev=False)
    cli.add_argument("--config", type=Path, default=CONFIG)
    args = cli.parse_args(argv)
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        print("No se pudo leer la configuración PDF.", file=sys.stderr)
        return 2
    return ejecutar(config)


if __name__ == "__main__":
    sys.exit(main())
