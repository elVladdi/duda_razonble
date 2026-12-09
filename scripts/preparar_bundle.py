# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : preparar_bundle.py
# COMPONENTE     : Portabilidad del entorno mínimo
# OBJETIVO       : Preparar un inventario transferible para Windows x64 ligado a un commit.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.3.1
#
# TAREA          : DEV-004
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
# 2026-12-07  0.2.0     CHATGPT   AUD003-01: exportación explícita e identidad del código instalado.
# 2026-12-07  0.2.1     CHATGPT   FUNC004-01: incorporar esquema 2.1.0 al bundle técnico.
# 2026-12-09  0.3.0     CODEX     Incluir la cola, sus pruebas y ejemplo en el bundle verificado.
# 2026-12-09  0.3.1     CHATGPT   DEV-005: incorporar fuentes y pruebas del lector al bundle.
# =============================================================================
"""Ejecutar con el Python instalado: scripts/preparar_bundle.py --bundle DIR [--raiz DIR].

Devuelve 0 al publicar el directorio completo, o 1 ante un error de preparación.
Solo admite el destino inicial probado. Los bytes del código vienen del objeto
Git, sin carpetas de datos, resultados, configuración de usuario ni directorio .git.
"""

import argparse
import hashlib
import importlib
import json
import platform
import shutil
import subprocess
import sys
import sysconfig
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
    "src/README.md",
    "src/duda_razonable/__init__.py",
    "src/duda_razonable/contratos.py",
    "src/duda_razonable/ingesta.py",
    "src/duda_razonable/cola.py",
    "src/duda_razonable/lectura.py",
    "src/duda_razonable/lectura_base.py",
    "src/duda_razonable/lectura_office.py",
    "src/duda_razonable/lectura_pdf.py",
    "tests/test_lectura.py",
    "scripts/README.md",
    "scripts/check.py",
    "scripts/check_documentation.py",
    "scripts/diagnostico.py",
    "scripts/distribuciones.json",
    "scripts/entorno.ps1",
    "scripts/preparar_bundle.py",
    "tests/README.md",
    "tests/test_calidad.py",
    "tests/test_paquete.py",
    "tests/test_portabilidad.py",
    "tests/test_contratos.py",
    "tests/test_ingesta.py",
    "templates/header_python.txt",
    "pyproject.toml",
    "uv.lock",
    "README.md",
    "docs/portabilidad.md",
    "docs/ingesta-local.md",
    "schemas/README.md",
    "schemas/expediente-1.0.0.json",
    "schemas/expediente-2.0.0.json",
    "schemas/expediente-2.1.0.json",
    "configs/README.md",
    "configs/ingesta.example.json",
    "configs/cola.example.json",
    "tests/test_cola.py",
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


def exportar_codigo(raiz: Path, codigo: Path, sha: str) -> None:
    """Exporta exclusivamente archivos técnicos regulares del commit indicado."""
    git = ["git", "-C", str(raiz)]
    if codigo.resolve().is_relative_to(raiz.resolve()):
        raise ValueError("El archivo exportado debe quedar fuera del checkout")
    arbol = subprocess.check_output([*git, "ls-tree", "-r", "-z", sha, "--", *RUTAS])
    entradas = {}
    for registro in arbol.split(b"\0"):
        if registro:
            meta, nombre = registro.split(b"\t", 1)
            entradas[nombre.decode("utf-8")] = meta.split()[0]
    if set(entradas) != set(RUTAS) or any(m not in (b"100644", b"100755") for m in entradas.values()):
        raise ValueError("Falta archivo técnico o hay un enlace en el commit")
    subprocess.run(
        [*git, "archive", "--format=zip", "-o", codigo, sha, "--", *RUTAS], check=True
    )
    with ZipFile(codigo) as fuentes:
        if (fuentes.comment.decode("ascii") != sha
                or {n for n in fuentes.namelist() if not n.endswith("/")} != set(RUTAS)):
            raise ValueError("Archive no corresponde a la lista positiva o al SHA")


def verificar_instalado(raiz: Path, sha: str, bundle: Path | None,
                        hash_manifiesto: str | None) -> None:
    """Contrasta módulos importados con fuentes verificadas por Git o bundle.

    En modo editable exige el origen exacto del checkout limpio; en modo
    restaurado exige el manifiesto confiable, archive y módulos no editables.
    No descarga ni modifica nada.
    """
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("SHA esperado inválido")
    if bundle is None:
        git = ["git", "-C", str(raiz)]
        if (subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip() != sha
                or subprocess.check_output([*git, "status", "--porcelain"])):
            raise ValueError("Checkout distinto o sucio")
        for nombre in ("__init__", "contratos", "ingesta", "cola", "lectura",
                       "lectura_base", "lectura_office", "lectura_pdf"):
            modulo = importlib.import_module("duda_razonable" + ("" if nombre == "__init__" else "." + nombre))
            esperado = raiz / "src" / "duda_razonable" / (nombre + ".py")
            if Path(modulo.__file__).resolve() != esperado.resolve():
                raise ValueError("Importación no corresponde al editable")
            # Git comprueba el contenido lógico incluso con conversión CRLF.
            blob = subprocess.check_output([*git, "show", f"{sha}:src/duda_razonable/{nombre}.py"])
            if esperado.read_bytes().replace(b"\r\n", b"\n") != blob.replace(b"\r\n", b"\n"):
                raise ValueError("Fuente importada distinta del commit")
            print("Módulo verificado:", nombre, huella(esperado))
    else:
        ruta_m = bundle / "manifiesto.json"
        if not hash_manifiesto or huella(ruta_m) != hash_manifiesto.lower():
            raise ValueError("Manifiesto no verificado")
        m = json.loads(ruta_m.read_text(encoding="utf-8"))
        if m["commit"] != sha:
            raise ValueError("Commit distinto en manifiesto")
        items = [x for x in m["artefactos"] if x["archivo"] == "codigo.zip"]
        codigo = bundle / "codigo.zip"
        if len(items) != 1 or huella(codigo) != items[0]["sha256"]:
            raise ValueError("Archive no verificado")
        with ZipFile(codigo) as fuentes:
            if fuentes.comment.decode("ascii") != sha:
                raise ValueError("SHA de archive distinto")
            for ruta in RUTAS:
                if (raiz / ruta).read_bytes() != fuentes.read(ruta):
                    raise ValueError("Fuente restaurada distinta del archive")
            for nombre in ("__init__", "contratos", "ingesta", "cola", "lectura",
                       "lectura_base", "lectura_office", "lectura_pdf"):
                modulo = importlib.import_module("duda_razonable" + ("" if nombre == "__init__" else "." + nombre))
                instalado = Path(sysconfig.get_path("purelib")) / "duda_razonable" / (nombre + ".py")
                if (Path(modulo.__file__).resolve() != instalado.resolve()
                        or instalado.read_bytes() != fuentes.read("src/duda_razonable/" + nombre + ".py")):
                    raise ValueError("Paquete instalado distinto del archive")
                print("Módulo verificado:", nombre, huella(instalado))
    print("Identidad del código verificada:", sha)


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
    exportar_codigo(raiz, codigo, sha)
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
    cli.add_argument("--bundle", type=Path)
    cli.add_argument("--verificar-instalado", action="store_true")
    cli.add_argument("--sha")
    cli.add_argument("--hash-manifiesto")
    args = cli.parse_args()
    try:
        raiz = args.raiz.resolve()
        if args.verificar_instalado:
            verificar_instalado(raiz, args.sha or "", args.bundle, args.hash_manifiesto)
            return 0
        if args.bundle is None:
            raise ValueError("Indique destino del bundle")
        destino = args.bundle.resolve()
        if destino.is_relative_to(raiz) or raiz.is_relative_to(destino):
            raise ValueError("El bundle debe quedar fuera del checkout")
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
