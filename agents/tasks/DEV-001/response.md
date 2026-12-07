# DEV-001 — Entrega del entorno de desarrollo

7 de diciembre de 2026 · Rol de desarrollo (Codex) · Primera entrega, versión del paquete `0.1.0`.

## Entrega para revisión

El paquete `duda_razonable` se instala desde un clon limpio con CPython 3.11.18 en Windows x86-64. La importación devolvió `0.1.0`, Ruff pasó y pytest ejecutó una prueba con éxito. La rama de entrega es `dev/DEV-001-bootstrap`. La base verificada fue `main` en `1bfcac083edd74a691171eafa465ccf6a5a4fa32` y el commit de implementación probado es `269a8dbefc746a3db3598ab881c0d6cc421d8847`.

La rama se publicó y se abrió la [PR #2 hacia `main`](https://github.com/elVladdi/duda_razonble/pull/2). El commit `8edadad387258f68464ee6da1aa39cfcd6775118` incorporó el reporte de pruebas. El registro de la PR en este archivo es un cambio documental posterior. Para obtener el SHA exacto de la entrega publicada, ejecutar `git ls-remote origin refs/heads/dev/DEV-001-bootstrap`.

La entrega corresponde a la actividad 1.2, habilitante de desarrollo. No se implementaron RF ni se ejecutaron experimentos E1–E9. La solicitud de auditoría independiente corresponde a coordinación y el cierre requiere aprobación humana.

## Asignación y referencias

Solicitud recibida:

> Asume el rol de agente de desarrollo del proyecto Evaluación Documental en Duda Razonable.
>
> Repositorio: [https://github.com/elVladdi/duda_razonble.git](https://github.com/elVladdi/duda_razonble.git)
>
> Lee las instrucciones del repositorio y ejecuta la tarea definida en:
>
> agents/tasks/DEV-001/prompt.md
>
> Cumple estrictamente el protocolo establecido. Registra tu respuesta completa en la ruta indicada en la tarea.

El alcance y los criterios están en [prompt.md](prompt.md). Se revisaron `AGENTS.md`, `PROTOCOL.md`, `SECURITY.md`, `README.md`, `ROADMAP.md`, `BACKLOG.md`, `TRACEABILITY.md`, `STATUS.md`, `DECISIONS.md` y `agents/roles/developer.md`. Tras obtener las referencias remotas, se comprobó que `main` estaba limpia, coincidía con `origin/main` y la rama de tarea aún no existía.

## Archivos y decisiones propuestas

| Archivo | Cambio y razón |
| --- | --- |
| `pyproject.toml` | Declara el paquete, el intervalo de Python `>=3.11,<3.12`, el grupo de desarrollo y la configuración de Ruff y pytest. La serie 3.11 sigue la propuesta ADR-007. La primera reproducción usa el parche 3.11.18. |
| `uv.lock` | Resolución real de uv 0.13.13 con versiones, marcadores de plataforma y hashes de las distribuciones de desarrollo. Las dos herramientas directas son pytest 9.2.0 y Ruff 0.17.6. `uv sync --locked` exige que la resolución coincida con el proyecto. El constructor `uv_build` está fijado a 0.13.13 en `pyproject.toml`. |
| `src/duda_razonable/__init__.py` | Expone la versión a partir de los metadatos de la distribución instalada. El paquete usa solo la biblioteca estándar. |
| `tests/test_paquete.py` | La prueba `test_importacion_y_version` importa el paquete y comprueba que la versión pública y la de la distribución coinciden con `0.1.0`. |
| `scripts/check.py` | Ejecuta Ruff y pytest con el intérprete del entorno y propaga el código de salida ante un fallo. |
| `README.md` | Añade los comandos de clonación, instalación en `.venv`, importación y verificación local. |
| `agents/tasks/DEV-001/response.md` | Registra la asignación, las decisiones, la evidencia de ejecución y los pendientes de revisión. |

Se propone mantener CPython 3.11 como referencia mientras se validan las dependencias de las tareas posteriores. La evidencia de compatibilidad de esta entrega cubre CPython 3.11.18 en Windows x86-64. El lock permite reproducir las versiones de las herramientas sin añadir dependencias de ejecución al paquete.

## Evidencia de ejecución

Se generó el lock con `uv lock --python 3.11.18 --default-index https://pypi.org/simple`. El resolvedor registró ocho paquetes contando el proyecto. En el primer entorno, `python -I -c "import duda_razonable; print(duda_razonable.__version__)"` imprimió `0.1.0` y `python scripts/check.py` terminó con `All checks passed!` y `1 passed in 0.05s`.

Se repitió la instalación en un clon Git independiente del commit de implementación, sin archivos sin seguimiento, con una caché nueva de paquetes y sin entorno virtual previo. Se reutilizaron únicamente el intérprete 3.11.18 y el ejecutable de uv. Comandos y resultados del clon:

| Comando | Resultado observado |
| --- | --- |
| `git rev-parse HEAD` | `269a8dbefc746a3db3598ab881c0d6cc421d8847` |
| `uv sync --locked --python 3.11.18` | Creó `.venv`, construyó el paquete editable e instaló ocho paquetes. Salida 0. |
| `uv run --locked python -c "import duda_razonable; print(duda_razonable.__version__)"` | `0.1.0`. Salida 0. |
| `uv run --locked python scripts/check.py` | `ruff check .` devolvió `All checks passed!` y `pytest -q` devolvió `1 passed in 0.02s`. Salida 0. |
| `uv run --locked python -m pytest --version` | `pytest 9.2.0`. |
| `git status --short` | Salida vacía antes y después de la reproducción. |

## Revisión de publicación y pendientes

Se revisaron el diff preparado, el inventario de archivos y las fuentes del lock. `git diff --cached --check` pasó y la búsqueda de patrones de credenciales y rutas personales en los archivos de implementación preparados no encontró coincidencias. El lock solo contiene referencias al paquete local (`.`), a PyPI y a su alojamiento público de distribuciones. En `data/` solo se rastrean dos archivos README. `git check-ignore -v` confirmó la exclusión de entornos, cachés, secretos, datos locales y artefactos de construcción. El diff entregado contiene código, configuración y documentación publicables. El `.gitignore` existente cubre los archivos generados.

La reproducción verificada se limita a Windows x86-64. La primera instalación requiere acceso a las distribuciones de herramientas. Se propone que una futura CI ejecute, para cada PR, `uv sync --locked --python 3.11.18` y `uv run --locked python scripts/check.py` en Windows y Linux, con permisos de lectura y sin secretos. En esta entrega las verificaciones son locales.

No se identificaron bloqueos técnicos en la instalación ni en las pruebas. La auditoría independiente y la aprobación humana están pendientes. Si coordinación solicita correcciones, la primera iteración se registrará en `agents/tasks/DEV-001/correction-01-prompt.md` y `correction-01-response.md`.
