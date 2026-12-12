# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : artefactos.py
# COMPONENTE     : Organización privada de resultados MVP
# OBJETIVO       : Conservar nombres, categorías, correspondencia e integridad.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-12
# ÚLTIMA REVISIÓN: 2026-12-12
# VERSIÓN        : 0.1.0
# TAREA          : MVP-02 corrección 04
# REQUERIMIENTOS : RF-06–16,47 (parcial)
# EXPERIMENTO    : E1–E4
# ENTRADAS       : Rutas relativas de fuente y raíz privada nueva.
# SALIDAS        : Inventario determinista, pares MD/JSON y huellas.
# DEPENDENCIAS   : Biblioteca estándar, validación existente de cola/ingesta.
# RESTRICCIONES  : Sin enlaces, sobrescritura, rutas externas ni datos en consola.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-12  0.1.0     CHATGPT   Contrato de árbol organizado.
# =============================================================================
"""Contrato aditivo de artefactos; no migra corridas numeradas."""

import hashlib
import os
import unicodedata
from pathlib import Path

from duda_razonable import cola, ingesta

ESQUEMA = "organizado-1"
CATEGORIAS = ("Comercial", "Financiera", "Contable", "Sin_clasificar")


def partes_relativas(nombre: str) -> tuple[str, ...]:
    """Valida componentes independientes de plataforma; no admite alias ni traversal."""
    if not isinstance(nombre, str) or not nombre or "\\" in nombre:
        raise ValueError("ruta relativa inválida")
    partes = tuple(nombre.split("/"))
    for parte in partes:
        cola.validar_nombre(parte)
        if parte.casefold() in ingesta.METADATOS_VCS:
            raise ValueError("componente reservado")
    return partes


def clave(nombre: str) -> str:
    """Evita equivalencias conservadoras de Windows y Unicode."""
    return unicodedata.normalize("NFC", nombre).casefold()


def categoria(nombre: str) -> tuple[str, list, list, list]:
    """Solo carpetas explícitas; primera categoría física, asociaciones únicas."""
    partes = partes_relativas(nombre)
    declaradas, evidencia, restantes = [], [], []
    for n, parte in enumerate(partes[:-1]):
        forma = "".join(c for c in unicodedata.normalize("NFD", parte.casefold())
                        if not unicodedata.combining(c))
        c = next((x for x in CATEGORIAS[:3] if x.casefold() == forma), None)
        if c:
            if c not in declaradas:
                declaradas.append(c)
            evidencia.append({"categoria": c, "carpeta": "/".join(partes[:n+1])})
        else:
            restantes.append(parte)
    return (declaradas[0] if declaradas else CATEGORIAS[-1],
            declaradas, evidencia, restantes + [partes[-1]])


def cabe(raiz: Path, relativo: str) -> bool:
    """Presupuesto conservador Windows antes de crear componentes."""
    largo = lambda s: len(s.encode("utf-16-le")) // 2
    return all(largo(p) <= 240 for p in relativo.split("/")) and largo(str(raiz / relativo)) <= 240


def planificar(raiz: Path, archivos: list[str]) -> list[dict]:
    """Reserva pares y ancestros sin equivalencias; alternativa estable por ordinal."""
    if len(set(archivos)) != len(archivos):
        raise ValueError("fuentes repetidas")
    ocupados = {clave(c): (c, True) for c in CATEGORIAS}
    # La zona alternativa se reserva exclusivamente para colisiones.
    reservados = {clave(c + "/_alternos") for c in CATEGORIAS}
    resultado = []
    for ordinal, archivo in enumerate(archivos, 1):
        tipo, asociaciones, evidencia, componentes = categoria(archivo)
        preferida = "/".join([tipo, *componentes])
        def disponible(stem: str, alterno: bool = False) -> bool:
            """Comprueba ambos sufijos y ancestros antes de reservar."""
            p = stem.split("/")
            dirs = ["/".join(p[:i]) for i in range(1, len(p))]
            if not alterno and any(clave(d) in reservados for d in dirs):
                return False
            for d in dirs:
                previo = ocupados.get(clave(d))
                if previo is not None and previo != (d, True):
                    return False
            return all(cabe(raiz, stem + s) and clave(stem+s) not in ocupados
                       and clave(stem+s) not in reservados for s in (".json", ".md"))
        stem, motivo = preferida, None
        if not disponible(stem):
            motivo = "colision_o_longitud"
            base = f"{tipo}/_alternos/{ordinal:06d}"
            stem = base + "-" + componentes[-1]
            if not disponible(stem, True):
                stem = base + "-" + hashlib.sha256(archivo.encode()).hexdigest()[:12]
            if not disponible(stem, True):
                raise ValueError("raíz de resultados demasiado larga o colisión")
        for i in range(1, len(stem.split("/"))):
            d = "/".join(stem.split("/")[:i])
            ocupados[clave(d)] = (d, True)
        for s in (".json", ".md"):
            ocupados[clave(stem+s)] = (stem+s, False)
        resultado.append(dict(archivo=archivo, ordinal=ordinal, tipo_evaluacion=tipo,
                              asociaciones_evaluacion=asociaciones, origen_evaluacion=evidencia,
                              json=stem+".json", md=stem+".md", ajuste_nombre=motivo))
    return resultado


def crear_carpetas(raiz: Path, inventario: list[dict]) -> None:
    """Crea únicamente ancestros planificados, bajo raíz nueva controlada."""
    dirs = set(CATEGORIAS)
    for d in inventario:
        p = partes_relativas(d["json"])
        dirs.update("/".join(p[:i]) for i in range(1, len(p)))
    for nombre in sorted(dirs, key=lambda d: (d.count("/"), d)):
        ruta = raiz / nombre
        ingesta.comprobar_ruta(ruta, nueva=True)
        ruta.mkdir(mode=0o700)
        ingesta.elemento_documental(ruta, raiz)


def digest(ruta: Path) -> str:
    """Identifica bytes recién escritos, sin cargar el archivo completo."""
    with ruta.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def escribir_par(raiz: Path, ficha: dict, objeto: dict, markdown) -> dict:
    """Escribe par exclusivo y devuelve huellas privadas de ambos artefactos."""
    objeto.update({k: ficha[k] for k in ("ordinal", "tipo_evaluacion",
                                        "asociaciones_evaluacion", "origen_evaluacion")})
    j, m = (raiz / ficha[k] for k in ("json", "md"))
    for ruta in (j, m):
        ingesta.comprobar_ruta(ruta, nueva=True)
    ingesta.escribir(j, objeto)
    with m.open("x", encoding="utf-8", errors="backslashreplace", newline="") as f:
        f.write(markdown(objeto))
    return {ficha["json"]: digest(j), ficha["md"]: digest(m)}


def validar_arbol(raiz: Path, resumen: dict, archivos: list[Path], etapa: str) -> list[dict]:
    """Comprueba esquema, asignación reproducible y conjunto exacto antes de leer."""
    fichas = resumen["inventario"]
    if not isinstance(fichas, list) or len(fichas) != resumen["archivos"]:
        raise ValueError("inventario incompatible")
    esperado = planificar(raiz, [f["archivo"] for f in fichas])
    if fichas != esperado:
        raise ValueError("correspondencia alterada")
    nombres = {p.relative_to(raiz).as_posix() for p in archivos}
    pares = {f[k] for f in fichas for k in ("json", "md")}
    extras = {"revision.md"} if etapa == "e1" else {"coincidencias.json"} if etapa == "e4" else set()
    if nombres != pares | extras | {"resumen.json"} or set(resumen["huellas"]) != pares | extras:
        raise ValueError("árbol incompleto o ajeno")
    dirs = set(CATEGORIAS)
    for nombre in pares:
        p = partes_relativas(nombre)
        dirs.update("/".join(p[:i]) for i in range(1, len(p)))
    reales = set()
    pila = [raiz]
    while pila:
        actual = pila.pop()
        for p in actual.iterdir():
            if p.is_dir():
                ingesta.elemento_documental(p, raiz)
                if p.stat().st_dev != raiz.stat().st_dev or os.path.ismount(p):
                    raise ValueError("montaje")
                reales.add(p.relative_to(raiz).as_posix())
                pila.append(p)
    if dirs != reales:
        raise ValueError("directorios no previstos")
    return fichas
