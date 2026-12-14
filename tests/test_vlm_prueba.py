# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : test_vlm_prueba.py
# COMPONENTE     : Pruebas del cliente experimental
# OBJETIVO       : Verificar solicitud, diagnóstico y fronteras del cliente.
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
# EXPERIMENTO    : P02
#
# ENTRADAS       : Fixtures mínimos, configuración y respuestas API simuladas.
# SALIDAS        : Aserciones de unittest y artefactos temporales.
# DEPENDENCIAS   : Python 3.11 estándar y cliente VLM-003.
# RESTRICCIONES  : Sin servidor real, red, modelos ni expedientes.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-14  0.1.0     CHATGPT   Verificación focalizada de VLM-003.
# 2026-12-14  0.1.0     CHATGPT   VLM-003A: alcance y contratos de pruebas documentados.
# 2026-12-14  0.1.1     CHATGPT   VLM-004: seleccionar perfil original entre varios.
# =============================================================================
"""Pruebas focalizadas del cliente VLM-003, sin ejecución de Ollama real.

Ejecutar desde el checkout: py -3.11 -m unittest discover -s tests -p
test_vlm_prueba.py -v (en una sola línea). unittest crea fixtures mínimos
en directorio temporal, sustituye api o HTTPConnection y verifica solicitudes,
diagnósticos, persistencia y configuración. No hay red, modelos ni expedientes.
Las firmas PNG/JPEG ficticias no son imágenes decodificables: solo prueban
la validación inicial. No medir calidad, rendimiento ni seguridad de Ollama.
La guía docs/vlm-direct/arquitectura-tecnica.md relaciona estas seis pruebas
con el pipeline; VLM-003A no cambia ninguna aserción ni escenario.
"""

import base64
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import vlm_prueba as vlm  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\nfixture"
JPEG = b"\xff\xd8\xfffixture"
TXT = "Ítem ficticio\nABC-01\n".encode("utf-8")
RESPUESTA = "Tabla ficticia\nABC-01\n"


class PruebasVLM(unittest.TestCase):
    """Agrupa seis escenarios de cliente y configuración bajo unittest.

    Cada caso recibe setUp y una raíz temporal propia, eliminada al terminar.
    El transporte de inferencia se simula; la escritura de resultados es real
    sobre fixtures ficticios. Las aserciones acreditan lógica, no el VLM.
    """

    def setUp(self) -> None:
        """Inicializa atributos de prueba y registra limpieza del directorio temporal.

        Crea TXT, firma PNG y raíz existente de resultados, config por defecto
        de texto, inventario/show/respuesta ficticios y lista de llamadas.
        unittest invoca este método antes de cada caso; retorna None.
        """
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name).resolve()
        self.texto = self.raiz / "texto.txt"
        self.imagen = self.raiz / "imagen.png"
        self.resultados = self.raiz / "resultados"
        self.texto.write_bytes(TXT)
        self.imagen.write_bytes(PNG)
        self.resultados.mkdir()
        self.config = {"modo": "texto", "texto": str(self.texto),
                       "imagen": str(self.imagen), "resultados": str(self.resultados),
                       "etiqueta": "P02-B4"}
        self.ficha = {"name": vlm.MODELO, "model": vlm.MODELO, "size": 123,
                      "digest": "a" * 64}
        self.detalle = {"model_info": {"general.architecture": "qwen"},
                        "capabilities": ["completion", "vision"]}
        self.respuesta = {"response": RESPUESTA, "done": True, "done_reason": "stop",
                          "prompt_eval_count": 321, "eval_count": 90,
                          "total_duration": 123456, "load_duration": 100,
                          "prompt_eval_duration": 200, "eval_duration": 300,
                          "context": [1, 2, 3], "thinking": "fixture"}
        self.llamadas = []

    def simular(self, ruta: str, datos: dict | None = None, **kwargs) -> dict:
        """Sustituye api para cuatro endpoints; registra (ruta, datos, kwargs).

        ruta: endpoint esperado; datos: payload dict o None; kwargs conserva
        opciones como timeout. Devuelve el dict ficticio actual (modificable
        por cada prueba). Propaga KeyError ante endpoint no previsto; no abre
        conexión. correr lo usa como side_effect del mock.
        """
        self.llamadas.append((ruta, datos, kwargs))
        return {"/api/version": {"version": "0.40.19"},
                "/api/tags": {"models": [self.ficha]},
                "/api/show": self.detalle, "/api/generate": self.respuesta}[ruta]

    def correr(self, config: dict) -> tuple[int, str, str]:
        """Invoca ejecutar(config) sustituyendo api y capturando stdout/stderr.

        config: dict del escenario. Devuelve (código, stdout, stderr) como
        int y dos str. Comprueba que consola no incluya las cadenas ficticias
        seleccionadas ni raíz temporal; propaga AssertionError si incumple.
        Escribe salidas reales temporales; no certifica privacidad general.
        """
        out, err = io.StringIO(), io.StringIO()
        with patch.object(vlm, "api", side_effect=self.simular), redirect_stdout(out), redirect_stderr(err):
            codigo = vlm.ejecutar(config)
        for privado in (str(self.raiz), "ABC-01", "Tabla ficticia", "Ítem ficticio"):
            self.assertNotIn(privado, out.getvalue() + err.getvalue())
        return codigo, out.getvalue(), err.getvalue()

    def ultimo(self) -> tuple[Path, dict]:
        """Devuelve (Path de corrida, dict JSON) del último nombre ordenado.

        Requiere al menos una corrida y resultado.json legible; los escenarios
        usan la misma etiqueta y nombres UTC. Propaga IndexError, OSError o
        ValueError si falta o no es válido. No selecciona corridas productivas.
        """
        salida = sorted(self.resultados.iterdir())[-1]
        return salida, json.loads((salida / "resultado.json").read_text(encoding="utf-8"))

    def test_tres_modos_y_metricas(self) -> None:
        """Comprueba tres consultas independientes con modo y parada simulados.

        Verifica endpoints, defaults, composición de prompt, base64 JPEG,
        ausencia de historial, respuesta.txt/JSON, huellas y métricas, tres
        carpetas y TXT intacto. No prueba el hash compuesto por aserción
        independiente ni decodificación de imagen o fidelidad del modelo.
        """
        prompt = (RAIZ / vlm.PROMPT).read_bytes().decode("utf-8-sig")
        for modo, razon in (("texto", "stop"), ("imagen", "length"), ("ambos", "stop")):
            with self.subTest(modo=modo):
                self.llamadas.clear()
                self.respuesta["done_reason"] = razon
                if modo == "imagen":
                    self.imagen.write_bytes(JPEG)
                codigo, out, _ = self.correr(self.config | {"modo": modo})
                self.assertEqual(codigo, 0)
                self.assertEqual([x[0] for x in self.llamadas],
                                 ["/api/version", "/api/tags", "/api/show", "/api/generate"])
                self.assertEqual(self.llamadas[2][1], {"model": vlm.MODELO})
                solicitud = self.llamadas[-1][1]
                self.assertEqual(solicitud["options"], vlm.OPCIONES)
                self.assertIs(solicitud["stream"], False)
                self.assertEqual(solicitud["prompt"], prompt + (
                    "\n\n" + TXT.decode() if modo in ("texto", "ambos") else ""))
                if modo in ("imagen", "ambos"):
                    self.assertEqual(solicitud["images"], [base64.b64encode(JPEG).decode()])
                else:
                    self.assertNotIn("images", solicitud)
                self.assertFalse({"context", "messages", "tools"} & solicitud.keys())
                salida, r = self.ultimo()
                self.assertEqual((salida / "respuesta.txt").read_bytes(), RESPUESTA.encode())
                self.assertEqual(r["respuesta_api"], self.respuesta)
                self.assertEqual(r["modo"], modo)
                self.assertEqual(r["opciones_solicitadas"], vlm.OPCIONES)
                self.assertEqual(r["ollama"], "0.40.19")
                self.assertEqual(r["digest_modelo"], "a" * 64)
                self.assertEqual(r["sha256_prompt"], hashlib.sha256((RAIZ / vlm.PROMPT).read_bytes()).hexdigest())
                self.assertEqual(r["sha256_texto"], hashlib.sha256(TXT).hexdigest()
                                 if modo in ("texto", "ambos") else None)
                self.assertEqual(r["sha256_imagen"], hashlib.sha256(JPEG).hexdigest()
                                 if modo in ("imagen", "ambos") else None)
                self.assertEqual(r["metadatos"], {k: self.respuesta[k] for k in vlm.METRICAS})
                self.assertEqual(r["metadatos_no_disponibles"], [])
                self.assertIn(razon, out)
        self.assertEqual(len(list(self.resultados.iterdir())), 3)
        self.assertEqual(self.texto.read_bytes(), TXT)

    def test_opcionales_ausentes(self) -> None:
        """Simula ausencia de digest y campos de diagnóstico en respuesta.

        Exige null/lista de ausencias, objeto íntegro y código 0 si response
        textual fue guardado. No confunde ausencia de done con finalización.
        """
        self.ficha.pop("digest")
        self.respuesta = {"response": RESPUESTA}
        self.assertEqual(self.correr(self.config)[0], 0)
        _, r = self.ultimo()
        self.assertIsNone(r["digest_modelo"])
        self.assertEqual(r["metadatos"], dict.fromkeys(vlm.METRICAS))
        self.assertEqual(r["metadatos_no_disponibles"], list(vlm.METRICAS))
        self.assertEqual(r["respuesta_api"], self.respuesta)

    def test_modelo_ausente_y_remoto(self) -> None:
        """Simula inventario sin modelo, indicadores remotos y falta de evidencia.

        Exige código 1 y JSON de error en preflight sin generate; una etiqueta
        cloud inválida devuelve 2 sin API. No verifica pesos ni aislamiento real.
        """
        for caso in ("ausente", "tags_remoto", "show_remoto", "sin_evidencia", "sin_pesos"):
            with self.subTest(caso=caso):
                self.llamadas.clear()
                self.ficha = {"name": vlm.MODELO, "size": 123}
                self.detalle = {"model_info": {"general.architecture": "qwen"}}
                if caso == "ausente":
                    self.ficha["name"] = "otro:local"
                elif caso == "tags_remoto":
                    self.ficha["remote_host"] = "host-ficticio"
                elif caso == "show_remoto":
                    self.detalle["remote_model"] = "otro:cloud"
                elif caso == "sin_evidencia":
                    self.detalle["model_info"] = {}
                else:
                    self.ficha["size"] = 0
                self.assertEqual(self.correr(self.config)[0], 1)
                self.assertNotIn("/api/generate", [x[0] for x in self.llamadas])
                salida, r = self.ultimo()
                self.assertEqual(r["error"]["etapa"], "verificar_modelo")
                self.assertFalse((salida / "respuesta.txt").exists())
        self.llamadas.clear()
        self.assertEqual(self.correr(self.config | {"modelo": "qwen:cloud"})[0], 2)
        self.assertEqual(self.llamadas, [])

    def test_http_loopback_y_fallo(self) -> None:
        """Sustituye HTTPConnection para inspeccionar el transporte de api.

        Exige constructor loopback, cierre, rechazo de 302 sin leer cuerpo y
        diagnóstico 503 en generación con código 1 y sin respuesta.txt.
        No establece conexión TCP ni prueba servidores reales.
        """
        conexion = Mock()
        respuesta = conexion.getresponse.return_value
        respuesta.status = 302
        with patch.object(vlm.http.client, "HTTPConnection", return_value=conexion) as ctor:
            with self.assertRaisesRegex(vlm.ErrorPrueba, "HTTP_302"):
                vlm.api("/api/version")
        ctor.assert_called_once_with("127.0.0.1", 11434, timeout=900)
        conexion.request.assert_called_once()
        conexion.close.assert_called_once()
        respuesta.read.assert_not_called()
        real_simular = self.simular

        def fallo(ruta: str, datos: dict | None = None, **kwargs) -> dict:
            """Delegación de preflight al simulador; en generate invoca api real
            con HTTPConnection simulado y status 503, que lanza ErrorPrueba.
            ruta/datos/kwargs reproducen los argumentos de api; retorna dict
            para preflight y no abre sockets.
            """
            if ruta == "/api/generate":
                respuesta.status = 503
                with patch.object(vlm.http.client, "HTTPConnection", return_value=conexion):
                    return self.api_real(ruta, datos, **kwargs)
            return real_simular(ruta, datos, **kwargs)

        self.api_real = vlm.api
        with patch.object(self, "simular", side_effect=fallo):
            self.assertEqual(self.correr(self.config)[0], 1)
        salida, r = self.ultimo()
        self.assertEqual(r["error"], {"etapa": "generar", "tipo": "ErrorPrueba", "causa": "HTTP_503"})
        self.assertFalse((salida / "respuesta.txt").exists())
        self.assertEqual(r["estado"], "error")

    def test_rutas_y_entradas_invalidas(self) -> None:
        """Ensaya destino en checkout, colisión, firma/UTF-8 y opción inválidos.

        Exige código 2, cero llamadas y archivo testigo intacto. No cubre todos
        los enlaces, unidades mapeadas, permisos o fallos de disco.
        """
        self.assertEqual(self.correr(self.config | {"resultados": str(RAIZ)})[0], 2)
        destino = self.resultados / "existente"
        destino.mkdir()
        testigo = destino / "respuesta.txt"
        testigo.write_bytes(b"intacto")
        with patch.object(vlm, "nueva_corrida", return_value="existente"):
            self.assertEqual(self.correr(self.config)[0], 2)
        self.assertEqual(testigo.read_bytes(), b"intacto")
        self.imagen.write_bytes(b"no es imagen")
        self.assertEqual(self.correr(self.config | {"modo": "imagen"})[0], 2)
        self.texto.write_bytes(b"\xff\xfe")
        self.assertEqual(self.correr(self.config)[0], 2)
        self.assertEqual(self.correr(self.config | {"opciones": {"num_ctx": 0}})[0], 2)
        self.assertEqual(self.llamadas, [])
        self.assertEqual(list(self.resultados.iterdir()), [destino])

    def test_configuracion_f5_y_prompt(self) -> None:
        """Lee launch.json, ejemplo público, encargo y prompt versionado.

        Verifica perfil sin args, defaults y texto literal, main([]) con config
        temporal y ejecutar simulado, e ignorado declarado de local. No abre
        VS Code ni depurador; no ejecuta inferencia.
        """
        launch = json.loads((RAIZ / ".vscode/launch.json").read_text(encoding="utf-8"))
        # VLM-004 añade otro perfil; comprobar el anterior por su identidad.
        f5, = [p for p in launch["configurations"] if p["name"] == "VLM-003 — prueba local"]
        self.assertEqual(f5["program"], "${workspaceFolder}/scripts/vlm_prueba.py")
        self.assertEqual(f5["cwd"], "${workspaceFolder}")
        self.assertNotIn("args", f5)
        ejemplo = json.loads((RAIZ / "configs/vlm.example.json").read_text(encoding="utf-8"))
        self.assertEqual(ejemplo["modo"], "texto")
        self.assertEqual(ejemplo["etiqueta"], "P02-B4")
        self.assertEqual(ejemplo["opciones"], vlm.OPCIONES)
        self.assertEqual(ejemplo["prompt"], vlm.PROMPT)
        encargo = (RAIZ / "agents/tasks/VLM-003/prompt.md").read_text(encoding="utf-8")
        esperado = encargo.split("## Prompt común P02 (sin datos ni rutas reales)\n", 1)[1].split(
            "\n## Registro de coordinación", 1)[0].strip()
        self.assertEqual((RAIZ / vlm.PROMPT).read_text(encoding="utf-8").strip(), esperado)
        local = self.raiz / "config.json"
        local.write_text(json.dumps(self.config), encoding="utf-8")
        with patch.object(vlm, "CONFIG", local), patch.object(vlm, "ejecutar", return_value=0) as ejecutar:
            self.assertEqual(vlm.main([]), 0)
            ejecutar.assert_called_once_with(self.config)
        self.assertIn("/local/", (RAIZ / ".gitignore").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
