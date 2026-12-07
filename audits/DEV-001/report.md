# DEV-001 — Informe de auditoría independiente 01

Fecha: 2026-12-07. Rol: agente auditor independiente (ChatGPT/GPT-6.2, equivalente autorizado al rol Claude; no se atribuye la ejecución a Claude). Actividad 1.2, habilitante; RF y E: No aplica.

## 1. Objeto, referencias y alcance

- Repositorio: elVladdi/duda_razonble. PR [#2](https://github.com/elVladdi/duda_razonble/pull/2), abierta hacia main, no fusionada al consultar.
- Base original: `1bfcac083edd74a691171eafa465ccf6a5a4fa32`.
- SHA auditado: `c2a68b9f5adf9260c0855aca7c7db0dad0e35423`.
- SHA de implementación probado según Codex: `269a8dbefc746a3db3598ab881c0d6cc421d8847`. La comparación independiente entre este y el SHA auditado muestra exclusivamente la incorporación de response.md; el código y lock no cambiaron.
- Head de coordinación y base de rama auditora: `665544cf6d0c9bce760b5578e84ee937f9d50b1b`. No se sustituye el SHA auditado por este head.
- Se leyeron AGENTS.md, PROTOCOL.md, SECURITY.md, CODING_STANDARDS.md, templates/header_python.txt, agents/roles/auditor.md, README.md, ROADMAP.md, BACKLOG.md, TRACEABILITY.md, STATUS.md, DECISIONS.md, prompt.md, response.md, audit-prompt.md y coordinator-review-01.md. También AGENTS.md y PROTOCOL.md originales en el SHA auditado.
- Se consultaron comparación GitHub base...SHA, parches disponibles para los siete archivos, contenido completo de esos archivos, árbol recursivo no truncado, metadatos PR, y comparación entre entrega y head de coordinación. No se modificó el código ni se inició DEV-001A.

## 2. Criterios originales

| Criterio | Evidencia independiente | Evaluación |
|---|---|---|
| Python y src-layout | pyproject.toml:1–24, src/duda_razonable/__init__.py:1–5. Python >=3.11,<3.12, distribución duda-razonable 0.1.0, módulo duda_razonable, backend uv_build==0.13.13. | Conforme por inspección. |
| Dependencias mínimas y fijación | pyproject.toml:10–13; uv.lock:1–108; README.md:24–32. Sin dependencias de ejecución, pytest y Ruff como herramientas directas; lock coherente en estructura y metadatos. | Conforme por inspección; resolución y descarga no verificadas independientemente. |
| Instalación e importación reproducibles, smoke y lint o bloqueo explícito | README.md:24–32; test_paquete.py:1–7; scripts/check.py:1–10; response.md:43–56. | Conforme documentalmente con evidencia de Codex; reproducción exacta independiente bloqueada (AUD-03). |
| Comando de calidad y propuesta CI | scripts/check.py:6–10; response.md:62. Prueba independiente de propagación mediante dobles, sección 4. | Conforme; CI opcional, no ejecutada. |
| Seguridad y alcance | Diff de siete archivos, árbol completo de rutas, .gitignore, lock. | Conforme al alcance por inspección; no certificación de seguridad integral. |
| Commit, reporte y PR | Tres commits con [DEV-001]; PR #2 abierta; response.md y referencias de actividad. | Conforme; observación de referencia móvil y evidencia (AUD-04). |
| No RF, modelos ni experimentos | Código solo versión, test y script; sin modelos ni lógica de negocio. | Conforme. |

El diff original añade 230 líneas en siete archivos: README.md (+12), response.md (+64), pyproject.toml (+24), scripts/check.py (+10), src/duda_razonable/__init__.py (+5), tests/test_paquete.py (+7), uv.lock (+108). Sin eliminaciones. Los commits son build: inicializar el entorno Python reproducible [DEV-001] (269a8db...), docs: registrar pruebas y decisiones de desarrollo [DEV-001] (8edadad...), docs: vincular la PR al reporte de entrega [DEV-001] (c2a68b9...). README solo añade instalación; todas las rutas son permitidas.

## 3. Revisión técnica y de seguridad

- El nombre normalizado de distribución y el nombre importable son coherentes. importlib.metadata.version("duda-razonable") exige distribución instalada: comportamiento razonable para el smoke de instalación y coherente con el README. El test compara versión pública, metadatos y literal 0.1.0; prueba el propósito mínimo, no funcionalidad del motor. Al cambiar versión habrá que actualizar la expectativa de forma deliberada.
- Ruff usa py311, reglas E4/E7/E9/F/I; pytest usa tests e importlib. No se exige cobertura de negocio ni un conjunto de regresión para un paquete vacío. El script utiliza sys.executable, subprocess.run sin shell, Ruff primero y pytest solo si Ruff retorna cero. Propaga el primer retorno no cero en casos ordinarios; no se comprobó el caso POSIX de terminación por señal ni ejecución fuera de la raíz (no es el contrato documentado).
- Lock: ocho entradas (proyecto editable, pytest 9.2.0, Ruff 0.17.6, colorama 0.4.6, iniconfig 2.3.1, packaging 26.4, pluggy 1.7.0, pygments 2.21.0). Colorama condicionado a win32; wheels Ruff para varias arquitecturas/plataformas. Verificación programática independiente de 30 cadenas hash: todas con prefijo sha256 y 64 caracteres hexadecimales; hosts pypi.org y files.pythonhosted.org únicamente, aparte del editable local. Esto no verifica contenido real, disponibilidad, procedencia autenticada ni ausencia de vulnerabilidades. uv_build está fijado en pyproject pero no incluido en las entradas del lock; el entorno de build necesita su propia provisión verificable para DEV-001A. No se editará uv.lock a mano.
- Árbol recursivo no truncado en SHA fijado: bajo data/ solo data/README.md y data/synthetic/README.md, ambos leídos y sin registros reales. Sin modelos, datasets, binarios o archivos de credenciales evidentes por inventario. Diff inspeccionado sin datos sensibles ni secretos evidentes; no se hizo escaneo exhaustivo de todo historial ni auditoría CVE. .gitignore:1–53 excluye entornos/cachés, secretos comunes, datos locales y modelos; permite fixtures sintéticos y .env.example, por lo que la revisión de contenido previa a publicar sigue siendo imprescindible. No se publican hallazgos sensibles.
- Sin runs de Actions para SHA auditado en eventos pull_request y push según API. No hay workflow en árbol de ese SHA. Ausencia de CI, no fallo; propuesta de Codex cubre el criterio opcional.

## 4. Pruebas y evidencia independiente

Entorno de auditoría aislado, no institucional: Linux x86_64, Python 3.13.5, Git 2.47.3, uv 0.10.0, pytest ambiental 9.0.2; no Ruff importable en Python ambiental ni comando python3.11 disponible. No se instaló software en laboratorio. No se usó CI ni se descargaron modelos.

| Comando o comprobación realmente ejecutada | Resultado |
|---|---|
| uname -sm; python --version; git --version; uv --version | Linux x86_64; Python 3.13.5; git 2.47.3; uv 0.10.0 (uv: salida 0). |
| git clone --branch dev/DEV-001-bootstrap https://github.com/elVladdi/duda_razonble.git, destino temporal nuevo (timeout 15 s) | Salida 128; Could not resolve host: github.com. No se obtuvo clon. |
| python3.11 --version | Salida 127, comando no encontrado. No demuestra ausencia de todo intérprete gestionado por uv. |
| python -m pytest --version | Salida 0, pytest 9.0.2 (no es la versión fijada). |
| python -m ruff --version | Salida 1, No module named ruff. |
| git hash-object de copia temporal exacta de scripts/check.py recuperado por conector GitHub | ddde2bcead9d6e45ce4018b11db76fc01e189359, idéntico al blob del árbol del SHA auditado. |
| Ejecución de esa copia con Python ambiental y módulos dobles ruff.py/pytest.py temporales, sin alterar repositorio | Ruff=0/pytest=0: salida 0, se invocan ambos; Ruff=7/pytest=0: salida 7, pytest no invocado; Ruff=0/pytest=5: salida 5, ambos invocados. Aserciones de retorno y orden pasan. |

Los dobles se limitaron a imprimir su nombre y salir con el entero indicado por variables de entorno; se invocó el script original, con cwd temporal, y se verificó stdout y returncode. Repetición conceptual: crear copias temporales de módulos con `import os,sys; print("stub ruff"); sys.exit(int(os.environ["RUFF_RC"]))` y equivalente para pytest, y ejecutar `python check.py` con RUFF_RC/PYTEST_RC (0,0), (7,0), (0,5). Esto prueba control de flujo del script, no ejecuta Ruff ni pytest reales del proyecto.

No ejecutados en auditoría, por fallo de clon y falta de entorno declarado: checkout del SHA, uv sync --locked --python 3.11.18, importación del paquete instalado, uv run --locked python scripts/check.py con herramientas reales. Sin códigos de salida atribuibles a esos comandos no ejecutados. No se simuló una instalación ni se sustituyeron versiones para declararla conforme.

**Evidencia de desarrollo, no independiente:** response.md:45–56 y cuerpo de PR #2 reportan Windows x86-64, CPython 3.11.18, uv 0.13.13, caché nueva, instalación e importación 0.1.0 (salida 0), Ruff 0.17.6 OK y pytest 9.2.0, 1 passed (0.02 s), salida 0. La comparación demuestra código idéntico entre commit de implementación reportado y SHA auditado. No se dispone de logs originales independientes para corroborar ejecución; tampoco se declara compatibilidad Linux por el ensayo con dobles.

## 5. Hallazgos clasificados

| ID | Severidad | Evidencia y condición | Impacto / recomendación |
|---|---|---|---|
| AUD-01 | Alta — bloqueante para cierre nuevo | __init__.py:1–5, tests/test_paquete.py:1–7, scripts/check.py:1–10: ninguno tiene encabezado oficial; CODING_STANDARDS.md y plantilla posteriores. | Incumple criterio obligatorio de cierre. Codex debe añadir encabezado adaptado, autor fijo, desarrollo real, tarea DEV-001, RF/E No aplica, fecha de creación real (ver historial Git, 2026-12-07 en la entrega), revisión real, versión coherente, entradas/salidas/dependencias/restricciones veraces e historial acumulativo; no inventar fechas ni cambiar versión del paquete solo por documentación. |
| AUD-02 | Media — bloqueante para cierre nuevo junto a AUD-01 | test_paquete.py:6–7 sin docstring ni anotación de retorno; scripts/check.py:1,6–10 docstring breve, sin requisitos completos ni descripción interna de salida y flujo; __init__.py:1–5 docstring español adecuado pero puede explicitar necesidad de instalación; pyproject.toml:1–24 sin encabezado adaptado. | Añadir docstring de módulo y función en test, `-> None`, describir alcance smoke; documentar script en español (raíz, entorno, comandos, primera salida no cero y efecto), sin comentarios triviales. Añadir encabezado con comentarios TOML cuando proceda. Mantener uv.lock autogenerado intacto; documentar generación/versiones en complemento existente (response.md:34,45 ya contiene parte de ello). Revalidar documentación y ejecutar calidad tras corrección. |
| AUD-03 | Media — limitación de auditoría, no defecto demostrado | Sección 4: clon salida 128 DNS, versiones no equivalentes, no CI. | No se certifica reproducción independiente exacta. Repetir en entorno autorizado con red, Git, uv 0.13.13, CPython 3.11.18, caché/venv nuevas y SHA fijo; guardar salidas completas y códigos de retorno. No convertir la falta de acceso en fallo del paquete. |
| AUD-04 | Baja — trazabilidad original, no bloqueante | README.md:24 usa rama móvil; response.md:9 sugiere ls-remote para identificar SHA de entrega; el head ya avanzó a coordinación. | Riesgo de reproducir otra revisión. Incluir checkout --detach del SHA de entrega/corrección y git rev-parse HEAD en instrucciones de reproducción; registrar logs de pruebas y versión de herramientas por SHA. No sobrescribir evidencias históricas. |
| AUD-05 | Baja — preparación futura, no incumplimiento original | pyproject.toml:1–3, uv.lock:1–108, README.md:32; instalación inicial online y backend no fijado mediante hash en lock. | DEV-001A debe construir provisión offline verificable y probarla; no exigirlo a DEV-001. |

Críticos: 0 identificados. Altos: 1. Medios: 2. Bajos: 2. AUD-01 y AUD-02 son criterios posteriores; no se imputan retroactivamente. No se identifica defecto funcional bloqueante del encargo original por inspección, sin perjuicio de la reproducción exacta pendiente. No se ha demostrado que la ausencia de CI sea defecto.

## 6. Condiciones de DEV-001A (solo recomendación)

Tras cierre y autorización: inventariar SO, arquitectura, permisos, CPU/GPU, drivers y almacenamiento de laptop y laboratorio; no asumir plataformas. Aprovisionar intérprete exacto (o instalación autorizada), uv exacto y backend uv_build==0.13.13, wheels transitivos por plataforma y ABI (incluido colorama donde aplique), alternativas de build solo si están aprobadas, y manifiesto con versión, origen y SHA-256 de cada artefacto incluido el proyecto y herramientas. Preparar mecanismo de transferencia autorizada, verificación de integridad, repositorio local de paquetes y procedimiento de instalación sin índice/red externa. En ambiente limpio, caché vacía y conectividad deshabilitada, verificar instalación, importación, Ruff y pytest, y registrar evidencia por plataforma. Probar fallo claro ante artefacto ausente o hash incorrecto. Modelos futuros: archivos locales, tokenizer/config, licencias y hashes, selección experimental posterior; no descargarlos ni asumir GPU. No afirmar compatibilidad ni cumplimiento institucional hasta verificar.

## 7. Gobernanza posterior y veredicto

Comparación c2a68b9...665544c: 11 archivos de gobernanza/coordinación (AGENTS, BACKLOG, CODING_STANDARDS, DECISIONS, PROTOCOL, ROADMAP, STATUS, rol auditor, audit-prompt, coordinator-review y plantilla); sin cambios de implementación. Se constata consistencia de ADR-008/009, STATUS y nueva dependencia DEV-001A con los criterios posteriores. La revisión de estos cambios por dirección y su aprobación siguen pendientes; no son alcance original de desarrollo. No se altera STATUS/BACKLOG/TRACEABILITY desde auditoría.

- **Veredicto original: conforme con observaciones no bloqueantes**, limitado a inspección, evidencia reportada por Codex y ensayo aislado del flujo del script. AUD-03 impide afirmar reproducción independiente completa; debe constar como pendiente. No se ha demostrado fallo funcional del código.
- **Veredicto de cierre con estándar nuevo: requiere correcciones** (AUD-01, AUD-02). No recomendar fusión ni cierre todavía.
- **Bloqueos reales:** corrección documental obligatoria para cierre; imposibilidad de clonación/reproducción exacta en ambiente auditor por DNS y versiones/herramientas disponibles. La segunda es bloqueo de verificación, no defecto probado del producto. No hay bloqueo identificado de negocio ni se inició DEV-001A. Requiere revalidación y aprobación humana por el protocolo.
- Siguiente acción recomendada a coordinación: asignar corrección documental a desarrollo con rutas y criterio de aceptación; pedir reproducción independiente del SHA corregido en entorno autorizado y revisar cambios de gobernanza antes de elevar a dirección. No se abre tarea ni se ejecuta corrección desde auditoría.

Rama de entrega: audit/DEV-001-review-01, derivada del SHA de coordinación citado. Únicas rutas de escritura autorizadas: audits/DEV-001/report.md y agents/tasks/DEV-001/audit-response.md. La PR de auditoría es opcional; se entrega por rama y commit, sin fusionar. No se declara aprobación humana.
