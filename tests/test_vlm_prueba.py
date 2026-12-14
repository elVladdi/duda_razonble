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
# VERSIÓN        : 0.1.0
#
# TAREA          : VLM-003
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
# =============================================================================
"""Pruebas focalizadas de VLM-003; no ejecutan Ollama ni datos reales."""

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
    """Ensaya el cliente con respuestas API simuladas y directorios temporales."""

    def setUp(self) -> None:
        """Prepara fuentes ficticias y configuración reutilizable fuera del clon."""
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
        """Registra solicitudes y entrega objetos ficticios de cuatro endpoints."""
        self.llamadas.append((ruta, datos, kwargs))
        return {"/api/version": {"version": "0.40.19"},
                "/api/tags": {"models": [self.ficha]},
                "/api/show": self.detalle, "/api/generate": self.respuesta}[ruta]

    def correr(self, config: dict) -> tuple[int, str, str]:
        """Ejecuta cliente con API simulada y captura consola para revisar privacidad."""
        out, err = io.StringIO(), io.StringIO()
        with patch.object(vlm, "api", side_effect=self.simular), redirect_stdout(out), redirect_stderr(err):
            codigo = vlm.ejecutar(config)
        for privado in (str(self.raiz), "ABC-01", "Tabla ficticia", "Ítem ficticio"):
            self.assertNotIn(privado, out.getvalue() + err.getvalue())
        return codigo, out.getvalue(), err.getvalue()

    def ultimo(self) -> tuple[Path, dict]:
        """Obtiene la única o última corrida creada durante esta prueba."""
        salida = sorted(self.resultados.iterdir())[-1]
        return salida, json.loads((salida / "resultado.json").read_text(encoding="utf-8"))

    def test_tres_modos_y_metricas(self) -> None:
        """Comprueba texto, imagen y ambos, parámetros, stop/length y respuesta íntegra."""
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
        """No inventa digest, métricas o condición de parada cuando faltan."""
        self.ficha.pop("digest")
        self.respuesta = {"response": RESPUESTA}
        self.assertEqual(self.correr(self.config)[0], 0)
        _, r = self.ultimo()
        self.assertIsNone(r["digest_modelo"])
        self.assertEqual(r["metadatos"], dict.fromkeys(vlm.METRICAS))
        self.assertEqual(r["metadatos_no_disponibles"], list(vlm.METRICAS))
        self.assertEqual(r["respuesta_api"], self.respuesta)

    def test_modelo_ausente_y_remoto(self) -> None:
        """Bloquea modelo ausente, etiquetas remotas y show remoto antes de generar."""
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
        """Verifica transporte directo, rechazo de redirección y diagnóstico HTTP."""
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
            """Simula respuesta HTTP fallida en la llamada de generación."""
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
        """Impide escritura en clon y destino existente; no envía entradas inválidas."""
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
        """Confirma F5 sin argumentos, configuración común y prompt exacto del encargo."""
        launch = json.loads((RAIZ / ".vscode/launch.json").read_text(encoding="utf-8"))
        f5, = launch["configurations"]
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
