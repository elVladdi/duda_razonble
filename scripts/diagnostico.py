# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : diagnostico.py
# COMPONENTE     : Diagnóstico local de capacidades
# OBJETIVO       : Inventariar recursos observables y registrar declaraciones del operador.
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
# ENTRADAS       : Raíz para consultar disco, destino nuevo y declaraciones opcionales.
# SALIDAS        : Dos JSON locales, uno mínimo publicable y otro de detalle privado.
# DEPENDENCIAS   : Biblioteca estándar; CIM en Windows, procfs en Linux y nvidia-smi si existe.
# RESTRICCIONES  : Consultas locales sin elevación ni sondeo de red. Solo escribe los dos informes.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Inventario local con separación explícita del detalle privado.
# =============================================================================
"""Ejecutar scripts/diagnostico.py --raiz DIR --salida DIR_NUEVO con Python 3.11.

La raíz debe existir; solo se consulta espacio y acceso. Los datos no observables
quedan explícitos. El directorio de salida debe estar bajo control del operador.
Devuelve 0 con los dos informes y 1 ante un error de entrada o escritura.
"""

import argparse
import csv
import json
import os
import platform
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

DESCONOCIDO = "desconocido"


def consultar(argumentos: list[str]) -> str:
    """Recupera stdout de una consulta local acotada; oculta fallos y rutas privadas."""
    try:
        salida = subprocess.run(
            argumentos,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=12,
            check=True,
        )
        return salida.stdout.strip() or DESCONOCIDO
    except (OSError, subprocess.SubprocessError):
        return DESCONOCIDO


def hardware() -> dict:
    """Consulta modelos, memoria en bytes y controladores sin números de serie."""
    datos = dict(
        cpu=platform.processor() or DESCONOCIDO,
        nucleos_logicos=os.cpu_count(),
        ram_bytes=DESCONOCIDO,
        gpu=DESCONOCIDO,
        politica_powershell=DESCONOCIDO,
    )
    if sys.platform == "win32":
        consulta = (
            "$ErrorActionPreference='SilentlyContinue';"
            "[pscustomobject]@{cpu=(Get-CimInstance Win32_Processor | "
            "Select-Object -First 1 -ExpandProperty Name);"
            "ram=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;"
            "gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion);"
            "politica=(Get-ExecutionPolicy).ToString()} | ConvertTo-Json -Depth 3 -Compress"
        )
        try:
            cim = json.loads(
                consultar(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-NonInteractive",
                        "-Command",
                        consulta,
                    ]
                )
            )
        except ValueError:
            cim = {}
        datos.update(
            cpu=cim.get("cpu") or datos["cpu"],
            ram_bytes=cim.get("ram") or DESCONOCIDO,
            politica_powershell=cim.get("politica") or DESCONOCIDO,
        )
        if cim.get("gpu"):
            # AdapterRAM es de 32 bits y puede truncar tarjetas de 4 GiB o más.
            datos["gpu"] = [
                dict(
                    modelo=g.get("Name") or DESCONOCIDO,
                    driver=g.get("DriverVersion") or DESCONOCIDO,
                    vram_mib=DESCONOCIDO,
                )
                for g in cim["gpu"]
            ]
    elif sys.platform.startswith("linux"):
        try:
            datos["ram_bytes"] = os.sysconf("SC_PHYS_PAGES") * os.sysconf(
                "SC_PAGE_SIZE"
            )
            info = Path("/proc/cpuinfo").read_text(errors="replace").splitlines()
            datos["cpu"] = next(
                (
                    s.partition(":")[2].strip()
                    for s in info
                    if s.startswith("model name")
                ),
                datos["cpu"],
            )
        except (ValueError, OSError):
            pass
        if shutil.which("lspci"):
            lineas = consultar(["lspci", "-nnk"]).splitlines()
            tarjetas = []
            tarjeta = None
            for linea in lineas:
                if not linea[:1].isspace():
                    tarjeta = None
                    if any(
                        k in linea
                        for k in (
                            "VGA compatible controller",
                            "3D controller",
                            "Display controller",
                        )
                    ):
                        tarjeta = dict(
                            modelo=linea, driver=DESCONOCIDO, vram_mib=DESCONOCIDO
                        )
                        tarjetas.append(tarjeta)
                elif tarjeta and linea.strip().startswith("Kernel driver in use:"):
                    tarjeta["driver"] = linea.split(":", 1)[1].strip()
            datos["gpu"] = tarjetas or DESCONOCIDO
    if shutil.which("nvidia-smi"):
        salida = consultar(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ]
        )
        # Conservar las integradas que enumere CIM/lspci junto al detalle de NVIDIA.
        datos["nvidia"] = [
            dict(modelo=n.strip(), vram_mib=m.strip(), driver=d.strip())
            for n, m, d in (r for r in csv.reader(salida.splitlines()) if len(r) == 3)
        ] or DESCONOCIDO
    return datos


def informes(raiz: Path, red: str, permisos: str) -> tuple[dict, dict]:
    """Separa la lista pública permitida de capacidades, rutas y permisos locales."""
    uv = shutil.which("uv")
    # El instalador portable conserva uv junto al directorio del entorno virtual.
    hermano = Path(sys.prefix).parent / ("uv.exe" if os.name == "nt" else "uv")
    if hermano.is_file():
        uv = str(hermano)
    herramientas = {
        "uv": consultar([uv, "--version"]) if uv else DESCONOCIDO,
        "git": consultar(["git", "--version"]),
    }
    for nombre in ("pytest", "ruff", "duda-razonable"):
        try:
            herramientas[nombre] = version(nombre)
        except PackageNotFoundError:
            herramientas[nombre] = DESCONOCIDO
    publico = dict(
        sistema=platform.system(),
        arquitectura=platform.machine() or DESCONOCIDO,
        python=platform.python_version(),
    )
    privado = dict(
        **publico,
        version_so=platform.version(),
        hardware=hardware(),
        herramientas=herramientas,
        raiz=str(raiz),
        disco_libre_bytes=shutil.disk_usage(raiz).free,
        lectura_observable=os.access(raiz, os.R_OK),
        escritura_observable=os.access(raiz, os.W_OK),
        red_declarada=red,
        permisos_declarados=permisos,
    )
    return publico, privado


def main() -> int:
    """Valida las rutas y escribe los informes en un directorio nuevo del operador."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raiz", type=Path, default=Path.cwd())
    cli.add_argument("--salida", type=Path, required=True)
    cli.add_argument(
        "--red", choices=["permitida", "restringida", DESCONOCIDO], default=DESCONOCIDO
    )
    cli.add_argument(
        "--permisos",
        choices=["autorizados", "restringidos", DESCONOCIDO],
        default=DESCONOCIDO,
    )
    args = cli.parse_args()
    try:
        raiz = args.raiz.resolve(strict=True)
        if not raiz.is_dir():
            raise ValueError("La raíz debe ser un directorio")
        publico, privado = informes(raiz, args.red, args.permisos)
        args.salida.mkdir(parents=True, exist_ok=False, mode=0o700)
        for nombre, datos in (("publicable", publico), ("privado", privado)):
            (args.salida / f"{nombre}.json").write_text(
                json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        print("Diagnóstico guardado: publicable.json y privado.json.")
        return 0
    except (ValueError, OSError) as error:
        print(f"Error de diagnóstico: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
