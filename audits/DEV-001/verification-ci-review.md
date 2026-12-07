# DEV-001 — Confirmación independiente de CI (AUD-03)

Fecha: 2026-12-07 · Auditor independiente: ChatGPT/GPT-6.2 (no Claude) · Actividad 1.2 · RF/E: No aplica.

**Veredicto: conforme; AUD-03 cerrado.** DEV-001 técnicamente apto para someterse a aprobación humana, no fusionado.

## Evidencia y alcance

Encargo audit-ci-prompt.md. Leídos PROTOCOL.md, verification-ci-prompt.md, verification-ci-response.md, coordinator-review-07.md y referencias de identidad/estados de revalidation-03.md. Consulta directa de GitHub (definiciones por SHA, API del run, job y logs completos, comparaciones y árboles Git), no repetición de pruebas ni auditoría de módulos. PR #2 abierta. Run [47859850227](https://github.com/elVladdi/duda_razonble/actions/runs/47859850227), intento 1, job [146770687814](https://github.com/elVladdi/duda_razonble/actions/runs/47859850227/job/146770687814), completed/success, todos los pasos satisfactorios (15:54:45–15:55:08 UTC).

| Criterio | Evidencia directa verificada |
|---|---|
| Identidad | Run head y checkout separado exacto: 14ebad5adc76ccee9f0e78e1e55f68daed92a606. Logs 15:54:50–57: SHA_ESPERADO coincide, PR_NUMERO=2, ascendencia/diff satisfactorios respecto a 923e14388789c43466935d019d4d5dca01a8aedf. Workflow efectivo 3f4d3b3ac9bf563f88c10a3806d63235c7c379c7, blob 68f86607db82142f10f2d07773db41fd20e4beb4 idéntico al del head, comprobado mediante recuperación directa de ambas definiciones. La asociación de PR en la metadata ya muestra head posterior; no se confunde con head_sha del run y checkout histórico. |
| Entorno limpio y versiones | Logs 15:54:49–15:55:01: Hosted Compute Agent, Windows Server 2025 x64, imagen win25-vs2026 20261129.326.1, Git 2.56.1.windows.1; repositorio inicializado vacío; venv, caché e instalación gestionada ausentes al inicio; UV_CACHE_DIR apunta a caché nueva, enable-cache=false; descarga uv 0.13.13 y CPython 3.11.18; uv sync --locked --python 3.11.18 crea .venv e instala ocho paquetes. Ruff 0.17.6, pytest 9.2.0 e importación duda_razonable 0.1.0 verificados mediante aserciones. |
| Controles | Logs 15:55:01–04: Ruff All checks passed!; pytest 47 passed in 0.32s; Documentación verificada en 6 archivos.; integrado Ruff conforme, 47 passed in 0.23s y 6 archivos. Todos pasos success; no se inventan códigos individuales no impresos. |
| Integridad | SHA-256 antes/después idénticos: pyproject.toml B58FE8761CF5C4C33740169ED2A81A49C92D4ED9F4B627641D748FB1F4C5BEEF; uv.lock 1BB8529CBBF7CC45C92423023E0B32FF477E24783209A9DAA14C1EE70411B1D6. Git diff --check y estado inicial/final limpio, logs 15:54:57 y 15:55:04. |
| Seguridad y YAML | ci.yml:1–27 encabezado adaptado, autor fijo, CODEX, fecha, tarea e historial coherentes; :29–54 pull_request interna hacia main, contents: read (logs confirman también metadata: read), timeout 15 min, checkout por SHA, persist-credentials false y eliminación de credenciales en logs. :86–95 acciones fijadas por SHA, action.yml recuperados en repos oficiales actions/checkout y astral-sh/setup-uv, logs confirman descarga de esos commits; uv checksum configurado, sin restauración de caché. :58–84,100–139 propagación de fallos nativos por PowerShell, aserciones/throw y pasos sin continue-on-error; entradas de evento mediante env, no interpoladas en shell. No se observan secretos de usuario, datos reales ni exposición de credenciales; token estándar enmascarado. No se reejecutaron negativas ni se descargó el binario para recalcular su checksum. |

## Delta y decisión

Comparaciones independientes: 923e143...14ebad5 solo workflow y ocho Markdown; e81470f...14ebad5 solo workflow y reporte; df2a5bc...14ebad5 solo reporte. Árboles no truncados: cinco fuentes Python, plantilla, TOML (blob de67e88831ca95c8ac7c26b03e9d66c972482e1a) y lock (c3cb1f1443c569ada68f21696471cc443f93f5fe) idénticos al candidato auditado. 14ebad5...6443fd90b20ed2049fae22f42dad64605fa238f6 modifica/añade 12 Markdown exclusivamente; código y workflow idénticos. Las directrices de eficiencia, validación progresiva, datos fuera de GitHub y acceso desacoplado son futuras, no reabren criterios históricos. No se repite ejecución por este delta documental.

AUD-03 resuelto por evidencia integral independiente real de Actions, no por dispensa. AUD-01/02/04 y AUD2-01/02 permanecen cerrados (6 cerrados en total); AUD-05 diferido. Sin nuevos defectos materiales ni bloqueos técnicos dentro del alcance. Limitación: evidencia Windows x64 con conectividad; no certifica offline, laboratorio, Linux/GPU ni seguridad exhaustiva. Mantener las versiones y expectativas del workflow actualizadas explícitamente en futuras tareas. Recomendar aprobación humana de gobierno y código antes de cualquier fusión. No modificar código/workflow/dev, no fusionar PR #2 ni iniciar DEV-001A.

Entrega exclusivamente en rama audit/DEV-001-ci desde 6443fd90b20ed2049fae22f42dad64605fa238f6, informe verification-ci-review.md y respuesta audit-ci-response.md; sin PR adicional.
