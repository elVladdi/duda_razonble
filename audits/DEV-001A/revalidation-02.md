# DEV-001A — Revalidación focalizada 02

Fecha: 2026-12-07. Auditor independiente designado: ChatGPT/GPT-6.2, en rol de auditoría separado de coordinación (que realizó la corrección manual con la misma familia de herramienta); no Claude. Actividad 1.2 habilitante; RF/E No aplica.

**Veredicto: conforme. AUD1A-01 y AUD-05 cerrados en el alcance mínimo Windows x64; DEV-001A técnicamente apto para aprobación humana.**

## 1. Alcance e identidad

Se leyó audit-02-prompt.md, correction-01-prompt.md, correction-01-response.md, el hallazgo AUD1A-01 del informe histórico (blob 212d9061f6e7a9bc0e80a76ac9c3564a0d8b8222, idéntico al del commit auditor 1be1ad77269c3de020614a06d0f3be4aefe302f7), coordinator-review-02/03, PROTOCOL.md y CODING_STANDARDS.md. Se revisaron exclusivamente delta, identidad y logs. No se repitió ninguna prueba ni instalación.

- Código humano previamente validado: c5415468c31d2db25ea3d9a8338e92b250b54113.
- Base de corrección: 30df09fbda090d99b866994acaf869fc8a43343a.
- Candidato corregido: 5631781f8799dcb46c5b15b8ada10fe09d061580.
- Head de coordinación/PR #4: 7730ab6235b82fc9b8c6b9364566ed7e32e5f861.
- Comparación base→corrección: un commit, solo ci.yml (36 adiciones, 4 eliminaciones) y correction-01-response.md (5 adiciones). Candidato humano→corrección: exclusivamente workflow y nueve Markdown; corrección→head: solo STATUS.md, audit-02-prompt.md y coordinator-review-03.md. No hay cambios al contenido exportable del bundle.

Árboles recursivos no truncados confirman los mismos blobs en los tres SHA (humano, corregido y head): entorno.ps1 076f91330a2f77a722b2a3da98a4ea417f6dc0c1; preparar_bundle.py 68f3e25b85da892c4f5179705e14feab7d1a0207; test_portabilidad.py 2adeedc5ce25e1c2bd494c264be0d7518279e339; distribuciones.json 3345d1ae85c518988e93c4c3332480e3ba05768b; pyproject.toml de67e88831ca95c8ac7c26b03e9d66c972482e1a; uv.lock c3cb1f1443c569ada68f21696471cc443f93f5fe. También idénticos diagnóstico, guía, verificador, script integrado, paquete y tests anteriores. Workflow corregido blob b5e334e00f182b5f3edfc322c84eb0389c1c29dc en candidato y head.

## 2. AUD1A-01

ci.yml:8–29 identifica CHATGPT como ejecutor real, conserva historial CODEX y añade 0.2.1. La autorización excepcional de dirección consta expresamente en correction-01-response.md y coordinator-review-03.md; no se extiende a otros archivos/tareas. Estándar conforme por inspección del YAML. No se altera la asignación de los módulos Python.

ci.yml:106–122 reproduce el tránsito pwsh→Python→powershell.exe mediante sonda informativa; imprime versión, disponibilidad y código sin publicar rutas privadas. :124–145 ejecuta pytest, documentación e integrado en shell Windows PowerShell nativo, PSModulePath limitado a módulos oficiales de PSHOME, verifica versión 5.1 y Get-FileHash de Microsoft.PowerShell.Utility, y comprueba LASTEXITCODE explícitamente tras cada ejecución. El código 1 de la sonda es informativo, no un bypass de las pruebas. Permanecen checkout exacto, permisos mínimos, acciones por SHA, instalación locked, caché nueva y hashes finales; no hay continue-on-error ni exclusión de tests.

Se recuperó test_portabilidad.py:74–128: las cuatro parametrizaciones falta, corrupción, manifiesto alterado y archivo extra invocan el instalador real con powershell.exe y exigen código no cero, diagnóstico específico y destino inexistente. Única condición de skip preexistente: plataforma no Windows. No hay cambio de aserciones, mocks añadidos, xfail ni filtrado. Las 54 pruebas aprobadas sin skips en Windows acreditan las cuatro negativas por identidad de la suite, no por log individual nominal.

## 3. CI verificada directamente

[Run 47874530675](https://github.com/elVladdi/duda_razonble/actions/runs/47874530675) / [job 146822546269](https://github.com/elVladdi/duda_razonble/actions/runs/47874530675/job/146822546269), intento 1, pull_request, completed/success, todos los pasos conformes. Metadata, logs y definición efectiva recuperados directamente. 17:05:46–17:06:23 UTC. Checkout 5631781f8799dcb46c5b15b8ada10fe09d061580; workflow efectivo 4c7ecb079eba8af0cfc58af0b6358e18686f1e74, blob idéntico b5e334e00f182b5f3edfc322c84eb0389c1c29dc.

| Evidencia de logs | Resultado |
|---|---|
| Sonda 17:06:08 UTC | Windows PowerShell 5.1.26100.33822; Get-FileHash False; Utility True; ruta nativa incluida True; código 1. |
| Preflight nativo | PowerShell 5.1.26100.33822; SHA-256 disponible. |
| Entorno | Windows X64, imagen win25-vs2026 20261129.326.1; venv/caché/instalación gestionada ausentes al inicio; uv 0.13.13, CPython 3.11.18, pip check 8 paquetes, Ruff 0.17.6, pytest 9.2.0, importación 0.1.0. |
| Calidad 17:06:12–15 | Ruff conforme; 54 passed in 3.27s; documentación 9 archivos; integrado Ruff conforme, 54 passed in 2.14s, 9 archivos. |
| Integridad 17:06:16 | SHA-256 inicial/final TOML B58FE8761CF5C4C33740169ED2A81A49C92D4ED9F4B627641D748FB1F4C5BEEF; lock 1BB8529CBBF7CC45C92423023E0B32FF477E24783209A9DAA14C1EE70411B1D6; Git limpio. |

La sonda confirma el síntoma original, incluso con Utility y ruta nativa presentes. No demuestra la causa raíz exacta de la autocarga. La configuración nativa sí resuelve el fallo observado sin cambiar los controles.

Además, se consultó el run ya existente del head documental, no se disparó otro: [47875142054 / job 146824687887](https://github.com/elVladdi/duda_razonble/actions/runs/47875142054/job/146824687887), intento 1, completed/success, todos los pasos satisfactorios. Logs: checkout 7730ab6235b82fc9b8c6b9364566ed7e32e5f861, workflow efectivo cc233cde8a88f2f49276b650b319a6c84eed37af, blob b5e334e00f182b5f3edfc322c84eb0389c1c29dc comprobado directamente; preflight nativo conforme; 54 passed in 3.37s y 9 archivos; integrado 54 passed in 2.36s y 9 archivos; Ruff, versiones e integridad final conformes, mismos hashes y Git limpio.

**AUD1A-01 (alta): cerrado.** La evidencia real de ambas ejecuciones supera las cuatro negativas anteriormente fallidas y los controles finales; no se identifica nuevo defecto material.

## 4. AUD-05 y decisión

**AUD-05 (baja histórica): cerrado para el mecanismo y entorno mínimo Windows x64.** Se conserva la prueba humana previa de instalación y restauración con desconexión declarada, 54 pruebas y nueve archivos, vinculada al código c541546. La corrección solo modifica CI, fuera del conjunto de rutas exportadas, por lo que no exige repetir instalación/bundle. No se atribuye al auditor ejecución presencial, no se recalculan hashes de binarios del bundle ni se verifica retrospectivamente el registro PyPI del backend; son limitaciones ya registradas, sin evidencia nueva de defecto. No se certifica laboratorio, Linux, GPU, modelos futuros ni portabilidad universal. Laboratorio requiere diagnóstico y validación específicos.

Mejora de privacidad (excluir explícitamente privado.json y artefactos locales; salidas autorizadas fuera del clon) permanece como deuda no bloqueante antes de ingesta real, según coordinación 02. No se observa exposición nueva en el delta. Cero hallazgos materiales nuevos; cero bloqueos técnicos en alcance. Recomendar aprobación humana de DEV-001A; no declarar aprobación o integración.

Entrega exclusivamente audits/DEV-001A/revalidation-02.md y agents/tasks/DEV-001A/audit-02-response.md, rama audit/DEV-001A-review-02 desde 7730ab6235b82fc9b8c6b9364566ed7e32e5f861. No modificar código, dev, main, PR #4 ni iniciar DEV-002.
