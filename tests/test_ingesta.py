# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_ingesta.py
# COMPONENTE     : Ingesta documental local
# OBJETIVO       : Verificar aislamiento, estados, integridad y actualización.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.2.1
# TAREA          : DEV-004
# REQUERIMIENTOS : RF-01–06,42,51 (parcial)
# EXPERIMENTO    : No aplica
# ENTRADAS       : Archivos mínimos temporales.
# SALIDAS        : Aserciones de CLI y adaptador.
# DEPENDENCIAS   : Biblioteca estándar Python 3.11; pytest para pruebas.
# RESTRICCIONES  : Solo carpetas externas autorizadas, sin red ni extracción.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CHATGPT   Implementación inicial.
# 2026-12-07  0.1.1     CHATGPT   Pruebas de módulo ejecutable y copia restaurada.
# 2026-12-07  0.2.0     CHATGPT   Regresiones de checkout transitivo y comparación histórica.
# 2026-12-07  0.2.1     CHATGPT   Casos de manifiesto con campos ausentes e incompatibles.
# =============================================================================
"""Pruebas de ingesta con archivos ficticios mínimos y sin datos reales."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from duda_razonable import ingesta


def estructura(tmp_path: Path) -> tuple[Path, Path]:
    """Prepara dos carpetas temporales aisladas, no expedientes de evaluación."""
    raiz = tmp_path / "entrada"
    docs = raiz / "EXP-001" / "documentos"
    docs.mkdir(parents=True)
    otro = raiz / "EXP-002" / "documentos"
    otro.mkdir(parents=True)
    (otro / "otro.txt").write_bytes(b"otro")
    return raiz, docs


def correr(raiz: Path, salida: Path, *extra: str, expediente: str = "EXP-001") -> int:
    """Invoca la CLI sin subproceso con parámetros explícitos."""
    return ingesta.main(["--raiz", str(raiz), "--expediente", expediente,
                         "--salida", str(salida), *extra])


def leer(salida: Path, nombre: str = "privado.json") -> dict:
    """Lee salida de prueba local."""
    return json.loads((salida / nombre).read_text(encoding="utf-8"))


def test_inventario(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """Conserva duplicados, originales, orden, estados y confidencialidad de consola."""
    raiz, docs = estructura(tmp_path)
    (docs / "sub").mkdir()
    originales = {"a.txt": b"abc", "sub/b.txt": b"abc", "c.pdf": b"mal",
                  "d.pdf": b"%PDF-1.7", "e.xyz": b"?", "f.zip": b"PK\x03\x04"}
    for nombre, datos in originales.items():
        (docs / nombre).write_bytes(datos)
    salida = tmp_path / "salida"
    assert correr(raiz, salida) == 1
    exp = leer(salida)
    assert [d["ruta"] for d in exp["documentos"]] == sorted(originales)
    assert len(exp["duplicados"]) == 1
    assert all(d["id"] != d["archivo_id"] for d in exp["documentos"])
    assert leer(salida, "manifiesto.json")["escritura_finalizada"] is True
    estados = {d["ruta"]: d["estado"] for d in exp["documentos"]}
    assert estados["c.pdf"] == "firma_invalida"
    assert estados["d.pdf"] == "inventariado"
    assert estados["e.xyz"] == estados["f.zip"] == "no_soportado"
    assert all((docs / k).read_bytes() == v for k, v in originales.items())
    consola = capsys.readouterr().out
    assert "a.txt" not in consola and str(raiz) not in consola
    assert exp["documentos"][0]["sha256"] not in consola
    salida2 = tmp_path / "salida2"
    assert correr(raiz, salida2) == 1
    assert leer(salida2) == exp


def test_cambios(tmp_path: Path) -> None:
    """Distingue modificación, alta, baja y coincidencia sin sobrescribir históricos."""
    raiz, docs = estructura(tmp_path)
    for nombre in ("a", "b", "c"):
        (docs / f"{nombre}.txt").write_bytes(b"antes")
    s1 = tmp_path / "s1"
    assert correr(raiz, s1) == 0
    antes = (s1 / "privado.json").read_bytes()
    (docs / "a.txt").write_bytes(b"despues")
    (docs / "b.txt").unlink()
    (docs / "d.txt").write_bytes(b"nuevo")
    s2 = tmp_path / "s2"
    assert correr(raiz, s2, "--anterior", str(s1 / "privado.json")) == 0
    cambios = leer(s2, "cambios-privado.json")
    assert {k: len(v) for k, v in cambios.items()} == {
        "nuevo": 1, "retirado": 1, "modificado": 1, "igual": 1, "indeterminado": 0}
    assert (s1 / "privado.json").read_bytes() == antes
    assert correr(raiz, tmp_path / "s3", "--anterior", str(s1 / "privado.json"),
                  expediente="EXP-002") == 2


@pytest.mark.parametrize("id_exp", ["../EXP-002", "EXP-001/../EXP-002", "EXP-005", "C:EXP-001"])
def test_id(tmp_path: Path, id_exp: str) -> None:
    """Rechaza identificadores manipulados antes de crear salida."""
    raiz, _ = estructura(tmp_path)
    salida = tmp_path / "s"
    assert correr(raiz, salida, expediente=id_exp) == 2
    assert not salida.exists()


def test_salida(tmp_path: Path) -> None:
    """Rechaza colisiones, salida interna, ascensos y rutas bajo clon."""
    raiz, docs = estructura(tmp_path)
    clon = tmp_path / "clon"
    clon.mkdir()
    (clon / ".git").mkdir()
    for salida in (docs / "s", raiz, tmp_path, clon / "s", docs / ".." / "s"):
        assert correr(raiz, salida) == 2
    assert not (docs / "s").exists()
    assert not (clon / "s").exists()


def test_enlace(tmp_path: Path) -> None:
    """Rechaza enlaces donde el sistema permita crearlos."""
    raiz, docs = estructura(tmp_path)
    enlace = docs / "enlace"
    try:
        enlace.symlink_to(raiz / "EXP-002" / "documentos", target_is_directory=True)
    except OSError:
        pytest.skip("plataforma sin permiso para symlink")
    salida = tmp_path / "s"
    assert correr(raiz, salida) == 2
    assert not salida.exists()


@pytest.mark.skipif(os.name != "nt", reason="junction específica de Windows")
def test_junction(tmp_path: Path) -> None:
    """Rechaza junction de Windows sin seguirla."""
    raiz, docs = estructura(tmp_path)
    enlace = docs / "junction"
    resultado = subprocess.run(["cmd", "/c", "mklink", "/J", str(enlace),
                                str(raiz / "EXP-002" / "documentos")],
                               capture_output=True)
    if resultado.returncode:
        pytest.skip("no se pudo crear junction")
    try:
        assert correr(raiz, tmp_path / "s") == 2
    finally:
        enlace.rmdir()


def test_lectura_fallida(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Una apertura fallida conserva el registro y permite procesar los demás."""
    raiz, docs = estructura(tmp_path)
    (docs / "a.txt").write_bytes(b"a")
    (docs / "b.txt").write_bytes(b"b")
    abrir = os.open

    def fallo(ruta: Path, *args: object, **kwargs: object) -> int:
        """Simula permiso denegado solo para una ocurrencia."""
        if Path(ruta).name == "a.txt":
            raise PermissionError
        return abrir(ruta, *args, **kwargs)

    monkeypatch.setattr(os, "open", fallo)
    salida = tmp_path / "s"
    assert correr(raiz, salida) == 1
    assert [d["estado"] for d in leer(salida)["documentos"]] == ["no_legible", "inventariado"]


def test_limites(tmp_path: Path) -> None:
    """Registra tamaño excesivo y falla cerrado ante límite de recorrido."""
    raiz, docs = estructura(tmp_path)
    (docs / "a.txt").write_bytes(b"abc")
    (docs / "b.txt").write_bytes(b"x")
    salida = tmp_path / "s"
    assert correr(raiz, salida, "--max-bytes", "1") == 1
    assert [d["estado"] for d in leer(salida)["documentos"]] == ["limite", "inventariado"]
    assert correr(raiz, tmp_path / "s2", "--max-entradas", "1") == 2
    assert not (tmp_path / "s2").exists()


def test_hardlink(tmp_path: Path) -> None:
    """Un enlace duro a otra ubicación falla cerrado."""
    raiz, docs = estructura(tmp_path)
    try:
        os.link(raiz / "EXP-002" / "documentos" / "otro.txt", docs / "hard.txt")
    except OSError:
        pytest.skip("plataforma sin enlaces duros")
    assert correr(raiz, tmp_path / "s") == 2


def test_clon_restaurado(tmp_path: Path) -> None:
    """Reconoce copia offline que carece de carpeta Git."""
    raiz, _ = estructura(tmp_path)
    clon = tmp_path / "codigo"
    (clon / "src" / "duda_razonable").mkdir(parents=True)
    (clon / "pyproject.toml").touch()
    assert correr(raiz, clon / "salida") == 2
    assert not (clon / "salida").exists()


def test_modulo_cli(tmp_path: Path) -> None:
    """Ejecuta el comando documentado sobre un archivo temporal mínimo."""
    raiz, docs = estructura(tmp_path)
    (docs / "a.txt").write_bytes(b"a")
    salida = tmp_path / "s"
    p = subprocess.run([sys.executable, "-m", "duda_razonable.ingesta",
                        "--raiz", str(raiz), "--expediente", "EXP-001",
                        "--salida", str(salida)], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert leer(salida)["documentos"][0]["estado"] == "inventariado"


@pytest.mark.parametrize("clase", ["git_dir", "git_file", "copia", "metadato"])
@pytest.mark.parametrize("anidado", [False, True])
def test_checkout_transitivo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                             clase: str, anidado: bool) -> None:
    """Rechaza checkout/copia/metadatos antes de abrir sus archivos."""
    raiz, docs = estructura(tmp_path)
    carpeta = docs / "interno" if anidado else docs
    carpeta.mkdir(exist_ok=True)
    (carpeta / "a.txt").write_bytes(b"tecnico")
    if clase == "git_dir":
        (carpeta / ".git").mkdir()
    elif clase == "git_file":
        (carpeta / ".git").write_text("gitdir: ejemplo", encoding="utf-8")
    elif clase == "copia":
        (carpeta / "src" / "duda_razonable").mkdir(parents=True)
        (carpeta / "pyproject.toml").touch()
    else:
        (carpeta / ".gitignore").touch()
    abrir = os.open

    def vigilar(ruta: Path, *args: object, **kwargs: object) -> int:
        """No permite lectura del árbol técnico durante el rechazo."""
        assert not Path(ruta).is_relative_to(carpeta)
        return abrir(ruta, *args, **kwargs)

    monkeypatch.setattr(os, "open", vigilar)
    salida = tmp_path / "s"
    assert correr(raiz, salida) == 2
    assert not salida.exists()


def test_fuera_canonico(tmp_path: Path) -> None:
    """Rechaza un elemento canónico ajeno al árbol permitido."""
    raiz, docs = estructura(tmp_path)
    with pytest.raises(ingesta.Seguridad):
        ingesta.elemento_documental(raiz / "EXP-002" / "documentos", docs)


@pytest.mark.parametrize("alteracion", ["sin_manifiesto", "incompleto", "alterado",
    "sin_resumen", "version", "procedencia", "metadatos", "manifest_enlace_duro",
    "artefacto_enlace_duro", "campo_ausente", "fecha_invalida", "enlace_historico"])
def test_anterior_invalido(tmp_path: Path, alteracion: str) -> None:
    """Exige finalización, integridad, origen, compatibilidad y rutas seguras."""
    raiz, docs = estructura(tmp_path)
    (docs / "a.txt").write_bytes(b"a")
    s1 = tmp_path / "s1"
    assert correr(raiz, s1) == 0
    m = s1 / "manifiesto.json"
    anterior = s1 / "privado.json"
    if alteracion == "sin_manifiesto":
        m.unlink()
    elif alteracion == "alterado":
        anterior.write_bytes(anterior.read_bytes() + b" ")
    elif alteracion == "sin_resumen":
        (s1 / "resumen.md").unlink()
    elif alteracion == "procedencia":
        otra = tmp_path / "otra"
        (otra / "EXP-001" / "documentos").mkdir(parents=True)
        raiz = otra
    elif alteracion in ("manifest_enlace_duro", "artefacto_enlace_duro"):
        archivo = m if alteracion == "manifest_enlace_duro" else s1 / "resumen.md"
        os.link(archivo, tmp_path / "enlace")
    else:
        datos = leer(s1, "manifiesto.json")
        if alteracion == "campo_ausente":
            del datos["limites"]
        else:
            clave, valor = {
                "incompleto": ("escritura_finalizada", False),
                "version": ("formato_manifiesto", 1),
                "metadatos": ("archivos", 999),
                "fecha_invalida": ("fecha_utc", "2026-12-07"),
                "enlace_historico": ("manifiesto_anterior_sha256", "a" * 64),
            }[alteracion]
            datos[clave] = valor
        m.write_text(json.dumps(datos), encoding="utf-8")
    salida = tmp_path / "s2"
    assert correr(raiz, salida, "--anterior", str(anterior)) == 2
    assert not salida.exists()


def test_anterior_parcial_finalizado(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """Una corrida parcial terminada permite comparación sin afirmar huella ausente."""
    raiz, docs = estructura(tmp_path)
    (docs / "a.txt").write_bytes(b"ab")
    s1, s2 = tmp_path / "s1", tmp_path / "s2"
    assert correr(raiz, s1, "--max-bytes", "1") == 1
    assert correr(raiz, s2, "--anterior", str(s1 / "privado.json")) == 0
    assert len(leer(s2, "cambios-privado.json")["indeterminado"]) == 1
    m = leer(s2, "manifiesto.json")
    publicable = (s2 / "resumen-publicable.json").read_text(encoding="utf-8")
    consola = capsys.readouterr().out
    for secreto in (m["procedencia_privada"], m["manifiesto_anterior_sha256"],
                    *m["artefactos_sha256"].values()):
        assert secreto not in publicable and secreto not in consola
