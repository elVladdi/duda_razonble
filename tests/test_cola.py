# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_cola.py
# COMPONENTE     : Pruebas de cola
# OBJETIVO       : Verificar aislamiento, traslados y recuperación de caídas.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-09
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.3
#
# TAREA          : DEV-004
# REQUERIMIENTOS : RF-01–06,42,51 (parcial)
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Carpetas temporales con archivos mínimos ficticios.
# SALIDAS        : Aserciones sobre estado físico, integridad y privacidad.
# DEPENDENCIAS   : pytest, biblioteca estándar y paquete instalado.
# RESTRICCIONES  : Sin red ni expedientes reales.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-09  0.1.0     CODEX     Implementación de FUNC004-02, versión 2.
# 2026-12-09  0.1.1     CODEX     AUD004-03: regresiones de diario, recibos y preservación de evidencias.
# 2026-12-09  0.1.2     CHATGPT   FUNC004-03: nombres libres seguros, colisiones y recuperación.
# 2026-12-09  0.1.3     CHATGPT   FUNC004-04: regresiones de carpetas vacías y recuperación.
# =============================================================================
"""Pruebas del trabajador con copias temporales y el motor instalado."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from duda_razonable import cola, ingesta


@pytest.fixture
def entorno(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Prepara la infraestructura y configuración privada con BOM."""
    raiz, base = tmp_path / "entrada", tmp_path / "salidas"
    base.mkdir()
    for estado in cola.ESTADOS:
        (raiz / estado).mkdir(parents=True)
    config = base / "config.json"
    config.write_text(json.dumps(dict(entrada=str(raiz), resultados=str(base))), encoding="utf-8-sig")
    return raiz, base, config


def depositar(raiz: Path, nombre: str = "Ejemplo", archivo: str = "nota.txt") -> Path:
    """Deposita una copia de prueba con anidamiento arbitrario."""
    caso = raiz / "Pendientes" / nombre
    (caso / "nivel").mkdir(parents=True)
    (caso / "nivel" / archivo).write_bytes(b"contenido de prueba")
    return caso


def test_modulo_cli_lote(entorno, monkeypatch, capsys):
    """Procesa por variable permanente y por parámetro, incluidos reingreso e individual."""
    raiz, base, config = entorno
    depositar(raiz)
    otro = depositar(raiz, "Segundo", "nota.bin")
    monkeypatch.setenv("DUDA_RAZONABLE_CONFIG", str(config))
    p = subprocess.run([sys.executable, "-m", "duda_razonable.ingesta", "--expediente", "Ejemplo"],
                       capture_output=True)
    assert p.returncode == 0 and b"Ejemplo" not in p.stdout + p.stderr
    assert otro.exists()
    lote = subprocess.run([sys.executable, "-m", "duda_razonable.ingesta"], capture_output=True)
    assert lote.returncode == 1 and b"Segundo" not in lote.stdout + lote.stderr
    depositar(raiz)
    assert ingesta.main(["--lote", "--config", str(config)]) == 0
    destinos = list((raiz / "Procesados").glob("Ejemplo*"))
    assert len(destinos) == 2
    assert all((d / "nivel/nota.txt").read_bytes() == b"contenido de prueba" for d in destinos)
    assert len(list(base.glob("*/*/manifiesto.json"))) == 3
    assert not any(p for p in (raiz / "Pendientes").iterdir())
    assert ingesta.main([]) == 0
    assert "Ejemplo" not in capsys.readouterr().out


@pytest.mark.parametrize("cambio", ["duplicado", "tipo", "relativa", "solapada", "desconocida",
                                     "interior", "checkout", "excesiva"])
def test_config_invalida(entorno, cambio):
    """Las configuraciones ambiguas o inseguras fallan antes del bloqueo."""
    raiz, base, config = entorno
    datos = dict(entrada=str(raiz), resultados=str(base))
    if cambio == "duplicado":
        texto = '{"entrada":"a",' + json.dumps(datos)[1:]
    elif cambio == "excesiva":
        texto = " " * 65537
    else:
        if cambio == "interior":
            config = raiz / "config.json"
        datos.update({"tipo": {"max_bytes": True}, "relativa": {"entrada": "relativa"},
                      "checkout": {"entrada": str(Path.cwd())},
                      "solapada": {"resultados": str(raiz / "Errores")},
                      "desconocida": {"token": "x"}}.get(cambio, {}))
        texto = json.dumps(datos)
    config.write_text(texto)
    assert ingesta.main(["--config", str(config)]) == 2
    assert not (raiz / ".trabajador.lock").exists()


def test_conflictos_y_ayuda(entorno):
    """La ayuda y los conflictos no abren la configuración."""
    for args, codigo in [(["--help"], 0), (["--config", "x", "--max-total", "1"], 2),
                         (["--config", "x", "--documentos", "x"], 2),
                         (["--lote", "--expediente", "Caso"], 2)]:
        with pytest.raises(SystemExit) as fallo:
            ingesta.main(args)
        assert fallo.value.code == codigo


def test_aislados(entorno, monkeypatch):
    """Combina salidas 0, 1, 2 y una estructura insegura sin mover esta última."""
    raiz, base, config = entorno
    for nombre in ("A", "B", "C"):
        depositar(raiz, nombre)
    (raiz / "Pendientes/B/nivel/otro.bin").touch()
    (raiz / "Pendientes/archivo").touch()
    (depositar(raiz, "NoValido") / ".hg").mkdir()
    (depositar(raiz, "Repo") / ".git").mkdir()
    real = ingesta.inventariar

    def alterado(args, limites):
        """Daña un artefacto después de producir el manifiesto de la copia C."""
        valor = real(args, limites)
        if args.expediente == "C":
            (args.salida / "resumen.md").write_bytes(b"alterado")
        return valor

    monkeypatch.setattr(ingesta, "inventariar", alterado)
    assert cola.ejecutar(config, None) == 1
    assert (raiz / "Errores/C/nivel/nota.txt").is_file()
    resumen = json.loads(next(base.glob("*/resumen.json")).read_bytes())
    assert resumen == dict(estado="finalizado", capturados=6, procesados_0=1,
                           procesados_1=1, errores=1, intervencion=3)


def test_sin_barrido(entorno, monkeypatch):
    """Prohíbe enumerar estados históricos o abrir artefactos de una corrida anterior."""
    raiz, base, config = entorno
    depositar(raiz)
    assert cola.ejecutar(config, None) == 0
    historico, = [p for p in base.iterdir() if p.is_dir()]
    scan, listar, abrir = os.scandir, os.listdir, os.open

    def vigilar(path):
        """Falla si se enumeran raíces históricas o sus expedientes."""
        ruta = Path(path)
        assert ruta != base and not any(ruta.is_relative_to(p) for p in
                                         (raiz / "Procesados", raiz / "Errores", historico))

    def escanear(path):
        """Instrumenta el recorrido por scandir."""
        vigilar(path)
        return scan(path)

    def enumerar(path):
        """Instrumenta también Path.iterdir de Python 3.11."""
        vigilar(path)
        return listar(path)

    def vigilar_apertura(path, *args, **kwargs):
        """Falla si se leen archivos de la corrida previa."""
        assert not Path(path).is_relative_to(historico)
        return abrir(path, *args, **kwargs)

    monkeypatch.setattr(os, "scandir", escanear)
    monkeypatch.setattr(os, "listdir", enumerar)
    monkeypatch.setattr(os, "open", vigilar_apertura)
    depositar(raiz, "Nuevo")
    assert cola.ejecutar(config, None) == 0


@pytest.mark.parametrize("punto", ["antes", "salida", "renombre", "contradiccion"])
def test_caida(entorno, monkeypatch, punto):
    """Recupera solo una transacción inequívoca sin ejecutar dos veces el inventario."""
    raiz, base, config = entorno
    copia = depositar(raiz)
    motor = ingesta.inventariar
    mover = cola.trasladar

    def interrumpir(args, limites):
        """Simula terminación abrupta antes o después de escribir la corrida."""
        if punto != "antes":
            motor(args, limites)
        raise KeyboardInterrupt

    def tras_renombre(origen, destino):
        """Interrumpe tras el renombre y opcionalmente introduce un origen contradictorio."""
        mover(origen, destino)
        if punto == "contradiccion":
            copia.mkdir()
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        if punto in ("antes", "salida"):
            m.setattr(ingesta, "inventariar", interrumpir)
        else:
            m.setattr(cola, "trasladar", tras_renombre)
        with pytest.raises(KeyboardInterrupt):
            cola.ejecutar(config, None)
    assert (raiz / ".transaccion.json").exists()
    bloqueada = punto in ("antes", "contradiccion")
    assert ingesta.main(["--config", str(config)]) == (2 if bloqueada else 0)
    assert (raiz / ".transaccion.json").exists() == bloqueada
    assert len(list(base.glob("*/*/manifiesto.json"))) == int(punto != "antes")


@pytest.fixture
def traslado_activo(entorno, monkeypatch):
    """Interrumpe el motor real después de persistir el plan y antes de mover la copia."""
    raiz, base, config = entorno
    depositar(raiz)

    def interrumpir(origen, destino):
        """Conserva la copia en Pendientes y el plan registrado."""
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(cola, "trasladar", interrumpir)
        with pytest.raises(KeyboardInterrupt):
            cola.ejecutar(config, None)
    diario = raiz / ".transaccion.json"
    return raiz, base, config, diario, cola.leer(diario)


def exigir_bloqueo_intacto(config: Path, carpeta: Path) -> None:
    """Contrasta nombres, bytes y marcas de escritura tras el fallo por módulo."""
    def instantanea() -> dict:
        """Incluye las carpetas y permite identificar reescrituras del diario o del recibo."""
        return {p.relative_to(carpeta): (p.read_bytes(), p.stat().st_mtime_ns)
                if p.is_file() else None for p in carpeta.rglob("*")}

    antes = instantanea()
    proceso = subprocess.run([sys.executable, "-X", "utf8", "-m", "duda_razonable.ingesta",
                              "--config", config], capture_output=True, encoding="utf-8")
    assert proceso.returncode == 2
    assert proceso.stdout == ""
    assert proceso.stderr.strip() == "Ingesta detenida: recuperación bloqueada; intervención requerida."
    assert instantanea() == antes


@pytest.mark.parametrize(("campo", "valor"), [
    ("cuentas", list(cola.CUENTAS)), ("limites", list(ingesta.LIMITES)),
    ("codigo", False), ("manifiesto", 7), ("destino", "../ajeno"),
    ("procedencia", []), ("fase", "otra"), ("sello", None),
    ("fase", "inventariando"), ("adicional", 1),
])
def test_diario_malformado(traslado_activo, campo, valor):
    """Bloquea campos de tipo, contenido o fase incorrectos y claves ausentes o sobrantes."""
    raiz, _, config, diario, tx = traslado_activo
    if valor is None:
        del tx[campo]
    else:
        tx[campo] = valor
    cola.guardar(diario, tx)
    exigir_bloqueo_intacto(config, raiz.parent)


@pytest.mark.parametrize(("fase", "movido", "alteracion"), [
    ("inventariando", False, None), ("inventariando", False, "id"),
    ("trasladar", False, None), ("trasladar", False, "id"),
    ("trasladar", True, "id"), ("trasladar", True, "tipo"),
    ("trasladar", True, None),
])
def test_recibo_recuperacion(traslado_activo, fase, movido, alteracion):
    """Solo admite el recibo íntegro de una copia ya trasladada al destino exacto."""
    raiz, base, config, diario, tx = traslado_activo
    origen = raiz / "Pendientes" / tx["id"]
    destino = raiz / "Procesados" / tx["destino"]
    lote = base / tx["lote"]
    salida = lote / tx["corrida"]
    recibo = lote / (tx["corrida"] + ".json")
    registro = dict(id=tx["id"], origen=str(origen), destino=str(destino), salida=str(salida),
                    codigo=tx["codigo"], procedencia=tx["procedencia"], manifiesto=tx["manifiesto"])
    if fase == "inventariando":
        for clave in ("codigo", "destino", "manifiesto"):
            del tx[clave]
        cola.guardar(diario, tx | {"fase": fase})
    if movido:
        cola.trasladar(origen, destino)
    if alteracion == "id":
        registro["id"] = "Otro"
    elif alteracion == "tipo":
        registro["codigo"] = False  # JSON distingue false de 0.
    cola.guardar(recibo, registro)
    if not movido or alteracion:
        exigir_bloqueo_intacto(config, raiz.parent)
    else:
        antes = recibo.stat().st_mtime_ns
        assert ingesta.main(["--config", str(config)]) == 0
        assert not diario.exists() and not origen.exists() and destino.is_dir()
        assert cola.leer(recibo) == registro and recibo.stat().st_mtime_ns == antes
        assert cola.leer(lote / "resumen.json")["procesados_0"] == 1
        assert len(list(base.glob("*/*/manifiesto.json"))) == 1


def test_bloqueo_traslado_y_llegada(entorno, monkeypatch):
    """Rechaza otro trabajador; una llegada posterior espera y un fallo conserva el diario."""
    raiz, _, config = entorno
    with cola.trabajador(raiz):
        assert ingesta.main(["--config", str(config)]) == 2
    depositar(raiz)
    real = cola.trasladar

    def fallo(origen, destino):
        """Simula denegación de acceso en el instante del renombre."""
        raise PermissionError

    monkeypatch.setattr(cola, "trasladar", fallo)
    assert ingesta.main(["--config", str(config)]) == 2
    assert (raiz / "Pendientes/Ejemplo").is_dir()
    monkeypatch.setattr(cola, "trasladar", real)
    assert cola.ejecutar(config, None) == 0
    depositar(raiz, "Inicial")

    def llegada(origen, destino):
        """Deposita otra copia una vez que la captura de lote ya está cerrada."""
        depositar(raiz, "Tardia")
        real(origen, destino)

    monkeypatch.setattr(cola, "trasladar", llegada)
    assert cola.ejecutar(config, None) == 0
    assert (raiz / "Pendientes/Tardia").is_dir()


def test_enlace_duro_y_renombre_sin_reemplazo(entorno):
    """Un hardlink permanece en Pendientes y el renombre jamás pisa un destino vacío."""
    raiz, _, config = entorno
    caso = depositar(raiz)
    os.link(caso / "nivel/nota.txt", caso / "otra.txt")
    assert cola.ejecutar(config, None) == 1
    destino = raiz / "Procesados/Ejemplo"
    destino.mkdir()
    with pytest.raises(OSError):
        cola.trasladar(caso, destino)
    assert caso.exists() and list(destino.iterdir()) == []


def test_sustitucion_entre_inventario_y_traslado(entorno, monkeypatch):
    """Una modificación posterior al inventario bloquea el renombre y conserva evidencia."""
    raiz, _, config = entorno
    caso = depositar(raiz)
    real = cola.planificar

    def mutacion(*args):
        """Añade contenido después de fijar el destino."""
        real(*args)
        (caso / "nuevo.txt").touch()

    monkeypatch.setattr(cola, "planificar", mutacion)
    assert ingesta.main(["--config", str(config)]) == 2
    assert caso.exists() and (raiz / ".transaccion.json").is_file()


def test_destino_inseguro(entorno, monkeypatch):
    """Una carpeta de estado que pasa a ser montaje impide iniciar el lote."""
    raiz, _, config = entorno
    caso = depositar(raiz)
    original = os.path.ismount
    monkeypatch.setattr(os.path, "ismount", lambda p: p == raiz / "Errores" or original(p))
    assert ingesta.main(["--config", str(config)]) == 2
    assert caso.exists() and not (raiz / ".trabajador.lock").exists()


def test_nombres_de_carpetas(entorno, capsys):
    """Admite espacios y tildes, conserva nombres, IDs existentes y reingresos."""
    raiz, base, config = entorno
    nombres = ("Caso A", "Caso_A", "Caso Á", "Caso.A", "L" * 140)
    for nombre in nombres:
        depositar(raiz, nombre)
    # El selector recibe el nombre literal de la carpeta, no el hash interno.
    assert ingesta.main(["--config", str(config), "--expediente", "Caso A"]) == 0
    assert (raiz / "Procesados" / "Caso A").is_dir()
    assert cola.ejecutar(config, None) == 0
    ids = {cola.id_carpeta(n) for n in nombres}
    assert len(ids) == len(nombres) and cola.id_carpeta("Caso_A") == "Caso_A"
    assert cola.id_carpeta(cola.id_carpeta("Caso A")) != cola.id_carpeta("Caso A")
    for nombre in nombres:
        assert (raiz / "Procesados" / nombre / "nivel/nota.txt").read_bytes() == b"contenido de prueba"
    recibos = [cola.leer(p) for p in base.glob("*/*.json") if p.name != "resumen.json"]
    assert {r["id"] for r in recibos} == ids
    assert {Path(r["origen"]).name for r in recibos} == set(nombres)
    for nombre in ("Caso A", "L" * 140):
        depositar(raiz, nombre)
    assert cola.ejecutar(config, None) == 0
    for nombre in ("Caso A", "L" * 140):
        assert len(list((raiz / "Procesados").glob(cola.id_carpeta(nombre) + "-*"))) == 1
        assert (raiz / "Procesados" / nombre).is_dir()
    assert not list((raiz / "Pendientes").iterdir())
    salida = capsys.readouterr().out
    assert not any(n in salida for n in nombres)


@pytest.mark.parametrize("nombre", ["../fuera", "a/b", r"a\b", "C:ajeno", ".", "CON", "a."])
def test_selector_nombre_inseguro(entorno, nombre):
    """Impide interpretar un selector como ruta, alias o dispositivo."""
    raiz, _, config = entorno
    copia = depositar(raiz)
    assert ingesta.main(["--config", str(config), "--expediente", nombre]) == 2
    assert copia.is_dir() and not (raiz / ".transaccion.json").exists()


@pytest.mark.parametrize("punto", ["salida", "renombre"])
def test_recuperar_nombre_original(entorno, monkeypatch, punto):
    """Recupera la carpeta con nombre libre antes o después del renombre."""
    raiz, base, config = entorno
    nombre = "Expediente Á 01"
    copia = depositar(raiz, nombre)
    motor, mover = ingesta.inventariar, cola.trasladar

    def tras_salida(args, limites):
        """Interrumpe con inventario válido y diario en fase inventariando."""
        motor(args, limites)
        raise KeyboardInterrupt

    def tras_renombre(origen, destino):
        """Interrumpe después de mover la copia sin publicar recibo."""
        mover(origen, destino)
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        if punto == "salida":
            m.setattr(ingesta, "inventariar", tras_salida)
        else:
            m.setattr(cola, "trasladar", tras_renombre)
        with pytest.raises(KeyboardInterrupt):
            cola.ejecutar(config, None)
    diario = raiz / ".transaccion.json"
    tx = cola.leer(diario)
    assert tx["nombre"] == nombre and tx["id"] == cola.id_carpeta(nombre)
    assert ingesta.main(["--config", str(config)]) == 0
    assert not copia.exists() and not diario.exists()
    assert (raiz / "Procesados" / nombre / "nivel/nota.txt").is_file()
    assert len(list(base.glob("*/*/manifiesto.json"))) == 1


@pytest.mark.parametrize("nombre", ["../Otro", "Otra carpeta", ["Ejemplo"]])
def test_diario_nombre_incompatible(traslado_activo, nombre):
    """Rechaza nombres inválidos o que no corresponden al ID antes del traslado."""
    raiz, _, config, diario, tx = traslado_activo
    cola.guardar(diario, tx | {"nombre": nombre})
    exigir_bloqueo_intacto(config, raiz.parent)


def test_diario_anterior_sin_nombre(traslado_activo):
    """Recupera un diario anterior que usaba el ID como nombre de carpeta."""
    raiz, _, config, diario, tx = traslado_activo
    del tx["nombre"]
    cola.guardar(diario, tx)
    assert ingesta.main(["--config", str(config)]) == 0
    assert (raiz / "Procesados/Ejemplo/nivel/nota.txt").is_file()
    assert not diario.exists()


def test_expedientes_vacios(entorno, capsys):
    """Separa vacíos, subcarpetas vacías, documentación y árboles inseguros."""
    raiz, base, config = entorno
    (raiz / "Pendientes/Vacio").mkdir()
    (raiz / "Pendientes/Vacio anidado/nivel/subnivel").mkdir(parents=True)
    (raiz / "Pendientes/Inseguro/.git").mkdir(parents=True)
    depositar(raiz, "Con documentos")
    assert cola.ejecutar(config, None) == 1
    assert (raiz / "Errores/Vacio").is_dir()
    assert (raiz / "Errores/Vacio anidado/nivel/subnivel").is_dir()
    assert (raiz / "Procesados/Con documentos/nivel/nota.txt").is_file()
    assert (raiz / "Pendientes/Inseguro/.git").is_dir()
    lote, = [p for p in base.iterdir() if p.is_dir()]
    assert cola.leer(lote / "resumen.json") == dict(
        estado="finalizado", capturados=4, procesados_0=1,
        procesados_1=0, errores=2, intervencion=1)
    recibos = [cola.leer(p) for p in lote.glob("*.json") if p.name != "resumen.json"]
    vacios = [r for r in recibos if r.get("motivo") == "expediente_sin_documentos"]
    assert len(vacios) == 2
    for recibo in vacios:
        salida = Path(recibo["salida"])
        assert recibo["codigo"] == 2
        assert recibo["manifiesto"] == ingesta.huella_archivo(salida / "manifiesto.json")
        assert cola.leer(salida / "privado.json")["documentos"] == []
        assert {p.name for p in salida.iterdir()} == {*ingesta.ARTEFACTOS, "manifiesto.json"}
    salida = capsys.readouterr().out
    assert "Vacio" not in salida and "Con documentos" not in salida


@pytest.mark.parametrize("punto", ["salida", "renombre", "recibo"])
def test_recuperar_expediente_vacio(entorno, monkeypatch, punto):
    """Recupera el rechazo de un vacío sin repetir el inventario ni perder el motivo."""
    raiz, base, config = entorno
    origen = raiz / "Pendientes/Caso vacio"
    origen.mkdir()
    motor, mover, guardar = ingesta.inventariar, cola.trasladar, cola.guardar

    def tras_salida(args, limites):
        """Interrumpe después de crear un inventario íntegro sin documentos."""
        motor(args, limites)
        raise KeyboardInterrupt

    def tras_renombre(origen, destino):
        """Interrumpe una vez trasladada la copia a Errores."""
        mover(origen, destino)
        raise KeyboardInterrupt

    def tras_recibo(ruta, valor):
        """Interrumpe después de guardar el recibo y antes de retirar el diario."""
        guardar(ruta, valor)
        if valor.get("motivo") == "expediente_sin_documentos":
            raise KeyboardInterrupt

    with monkeypatch.context() as m:
        if punto == "salida":
            m.setattr(ingesta, "inventariar", tras_salida)
        elif punto == "renombre":
            m.setattr(cola, "trasladar", tras_renombre)
        else:
            m.setattr(cola, "guardar", tras_recibo)
        with pytest.raises(KeyboardInterrupt):
            cola.ejecutar(config, None)
    diario = raiz / ".transaccion.json"
    tx = cola.leer(diario)
    lote = base / tx["lote"]
    # El nuevo lote está vacío; el error recuperado pertenece al lote original.
    assert ingesta.main(["--config", str(config)]) == 0
    assert not diario.exists() and not origen.exists()
    assert (raiz / "Errores/Caso vacio").is_dir()
    recibo = cola.leer(lote / (tx["corrida"] + ".json"))
    assert recibo["motivo"] == "expediente_sin_documentos" and recibo["codigo"] == 2
    assert cola.leer(lote / "resumen.json")["errores"] == 1
    assert len(list(base.glob("*/*/manifiesto.json"))) == 1


def test_vacio_recibo_contradictorio(entorno, monkeypatch):
    """Un recibo prematuro de un vacío bloquea el renombre y conserva las evidencias."""
    raiz, base, config = entorno
    origen = raiz / "Pendientes/Vacio"
    origen.mkdir()

    def interrumpir(origen, destino):
        """Detiene el trabajador antes de mover el expediente vacío."""
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(cola, "trasladar", interrumpir)
        with pytest.raises(KeyboardInterrupt):
            cola.ejecutar(config, None)
    tx = cola.leer(raiz / ".transaccion.json")
    lote = base / tx["lote"]
    recibo = lote / (tx["corrida"] + ".json")
    cola.guardar(recibo, dict(id=tx["id"], origen=str(origen),
                              destino=str(raiz / "Errores" / tx["destino"]),
                              salida=str(lote / tx["corrida"]), codigo=2,
                              procedencia=tx["procedencia"], manifiesto=tx["manifiesto"],
                              motivo="expediente_sin_documentos"))
    exigir_bloqueo_intacto(config, raiz.parent)
