# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : preparar_bundle.py
# COMPONENTE     : Portabilidad del entorno mínimo
# OBJETIVO       : Preparar un inventario transferible para Windows x64 ligado a un commit.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CODEX
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.1.0
#
# TAREA          : DEV-001A
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Clon limpio, destino nuevo, distribuciones fijadas y wheels del lock.
# SALIDAS        : Bundle con manifiesto JSON y dos huellas de confianza en consola.
# DEPENDENCIAS   : Git, Python 3.11, packaging del entorno y HTTPS a los proveedores oficiales.
# RESTRICCIONES  : Preparación online. Solo exporta rutas técnicas versionadas del commit.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Preparación atómica del bundle con licencias y huellas verificadas.
# =============================================================================
"""Ejecutar con el Python instalado: scripts/preparar_bundle.py --bundle DIR [--raiz DIR].

Devuelve 0 al publicar el directorio completo, o 1 ante un error de preparación.
Solo admite el destino inicial probado. Los bytes del código vienen del objeto
Git, sin carpetas de datos, resultados, configuración de usuario ni directorio .git.
"""

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import tomllib
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen
from zipfile import ZipFile

from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename

RUTAS = (
    "src",
    "scripts",
    "tests",
    "templates/header_python.txt",
    "pyproject.toml",
    "uv.lock",
    "README.md",
    "docs/portabilidad.md",
)
REPO = "https://github.com/elVladdi/duda_razonble"
LICENCIA_PROYECTO = (
    "Sin licencia de distribución elegida; uso según autorización del titular."
)


def huella(ruta: Path) -> str:
    """Calcula SHA-256 en streaming sin cargar una distribución completa en memoria."""
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def descargar(artefacto: dict, carpeta: Path) -> Path:
    """Descarga desde HTTPS y exige el hash fijado por el proyecto o por uv.lock."""
    url = urlsplit(artefacto["origen"])
    if url.scheme != "https" or url.hostname not in {
        "github.com",
        "files.pythonhosted.org",
    }:
        raise ValueError("Origen de descarga ajeno a las distribuciones admitidas")
    ruta = carpeta / artefacto["archivo"]
    if ruta.name != unquote(url.path.split("/")[-1]):
        raise ValueError("El nombre local difiere del publicado")
    with urlopen(url.geturl(), timeout=120) as respuesta, ruta.open("xb") as archivo:
        shutil.copyfileobj(respuesta, archivo)
    if huella(ruta) != artefacto["sha256"]:
        raise ValueError(f"SHA-256 incorrecto para {ruta.name}")
    return ruta


def licencia_wheel(ruta: Path) -> str:
    """Lee la licencia que declara el distribuidor en los metadatos ya verificados."""
    with ZipFile(ruta) as rueda:
        (nombre,) = (n for n in rueda.namelist() if n.endswith(".dist-info/METADATA"))
        meta = BytesParser().parsebytes(rueda.read(nombre), headersonly=True)
    licencia = meta.get("License-Expression") or meta.get("License")
    if licencia:
        return str(licencia).strip()
    clases = [
        x.split(" :: ")[-1]
        for x in meta.get_all("Classifier", [])
        if x.startswith("License ::") and x.count(" :: ") > 1
    ]
    if not clases:
        raise ValueError(f"Revisar manualmente la licencia de {ruta.name}")
    return " / ".join(clases)


def ruedas_fijadas(lock: dict) -> list[dict]:
    """Elige un wheel compatible por distribución externa del lock actual."""
    preferencias = {tag: i for i, tag in enumerate(sys_tags())}
    ruedas = []
    for paquete in lock["package"]:
        if paquete["source"] == {"editable": "."}:
            continue
        candidatos = []
        for item in paquete.get("wheels", []):
            nombre = unquote(urlsplit(item["url"]).path.split("/")[-1])
            tags = parse_wheel_filename(nombre)[3]
            orden = min(
                (preferencias[t] for t in tags if t in preferencias), default=None
            )
            if orden is not None:
                candidatos.append((orden, nombre, item))
        if not candidatos:
            raise ValueError(f"Falta wheel compatible para {paquete['name']}")
        _, nombre, item = min(candidatos, key=lambda x: (x[0], x[1]))
        ruedas.append(
            dict(
                archivo=nombre,
                version=paquete["version"],
                origen=item["url"],
                sha256=item["hash"].removeprefix("sha256:"),
            )
        )
    return ruedas


def preparar(raiz: Path, carpeta: Path) -> dict:
    """Exporta las fuentes del HEAD, reúne sus dependencias y devuelve el manifiesto."""
    if (sys.platform, platform.machine().lower(), platform.python_version()) != (
        "win32",
        "amd64",
        "3.11.18",
    ):
        raise ValueError("Preparar con CPython 3.11.18 de Windows x64")
    git = ["git", "-C", str(raiz)]
    sha = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output([*git, "status", "--porcelain"]):
        raise ValueError("Preparar desde un clon limpio del commit elegido")
    codigo = carpeta / "codigo.zip"
    subprocess.run(
        [*git, "archive", "--format=zip", "-o", codigo, sha, "--", *RUTAS], check=True
    )
    with ZipFile(codigo) as fuentes:
        fijados = json.loads(fuentes.read("scripts/distribuciones.json"))
        lock = tomllib.loads(fuentes.read("uv.lock").decode())
        proyecto = tomllib.loads(fuentes.read("pyproject.toml").decode())
        instalador = carpeta / "entorno.ps1"
        instalador.write_bytes(fuentes.read("scripts/entorno.ps1"))
        guia = carpeta / "portabilidad.md"
        guia.write_bytes(fuentes.read("docs/portabilidad.md"))
    if proyecto["build-system"]["requires"] != [
        "uv_build==" + fijados["backend"]["version"]
    ]:
        raise ValueError(
            "Actualizar las distribuciones del backend conforme a pyproject.toml"
        )
    items = list(fijados.values()) + ruedas_fijadas(lock)
    for item in items:
        ruta = descargar(item, carpeta)
        if ruta.suffix == ".whl":
            item["licencia"] = licencia_wheel(ruta)
    for ruta, sufijo in [
        (codigo, ""),
        (instalador, "/scripts/entorno.ps1"),
        (guia, "/docs/portabilidad.md"),
    ]:
        tipo = "blob" if sufijo else "tree"
        items.append(
            dict(
                archivo=ruta.name,
                origen=f"{REPO}/{tipo}/{sha}{sufijo}",
                version=sha,
                sha256=huella(ruta),
                licencia=LICENCIA_PROYECTO,
            )
        )
    return dict(
        formato=1,
        sistema="Windows",
        arquitectura="x86_64",
        plataforma="win_amd64",
        abi="cp311",
        commit=sha,
        paquete=proyecto["project"]["version"],
        artefactos=items,
    )


def main() -> int:
    """Publica un directorio nuevo solo después de verificar todos los artefactos."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--bundle", type=Path, required=True)
    args = cli.parse_args()
    destino = args.bundle.resolve()
    try:
        if destino.exists():
            raise ValueError("La ruta de bundle debe ser nueva")
        destino.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destino.parent) as temporal:
            carpeta = Path(temporal) / "bundle"
            carpeta.mkdir()
            manifiesto = preparar(args.raiz.resolve(), carpeta)
            ruta = carpeta / "manifiesto.json"
            ruta.write_text(
                json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            carpeta.rename(destino)
        print("Commit:", manifiesto["commit"])
        for nombre in ("manifiesto.json", "entorno.ps1"):
            print(nombre, huella(destino / nombre))
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Preparación interrumpida: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
