# DEV-001 — Revalidación independiente focalizada 03

Fecha: 2026-12-07. Auditor: ChatGPT/GPT-6.2, agente independiente designado (no Claude). Actividad 1.2 habilitante; RF/E: No aplica. No constituye aprobación de dirección.

## 1. Objeto y alcance

- Repositorio elVladdi/duda_razonble; [PR #2](https://github.com/elVladdi/duda_razonble/pull/2), abierta hacia main y no fusionada al consultar.
- Candidato exacto auditado: `923e14388789c43466935d019d4d5dca01a8aedf`.
- Implementación probada por Codex: `4310a88ca4b8321429c5f3557bab396482684129`.
- Base de corrección 02: `a1947675fd52d9b656ec397c4d7d6c108026571f`.
- Auditoría 02 histórica: `a183f1235cc1f866f0430fdebcfe696b9aa132fb`; candidato anterior `2f583ecf326f7129ef588e1cdedbf1d4d2c5d464`.
- Head de coordinación que contiene el encargo y base de la rama auditora: `d1717f4d02a2f6b945a6faa408003a85bf966d1d`. No sustituye el SHA candidato.
- Lectura efectuada: AGENTS.md, PROTOCOL.md, SECURITY.md, CODING_STANDARDS.md, templates/header_python.txt, README.md, ROADMAP.md, BACKLOG.md, TRACEABILITY.md, STATUS.md, agents/roles/auditor.md, audit-03-prompt.md, correction-02-prompt.md, correction-02-response.md, coordinator-review-04.md, coordinator-review-05.md y audits/DEV-001/revalidation-02.md. Se contrastaron los dos blobs de auditoría 02 contra su commit original. Se revisaron fuentes modificadas completas, comparación de commits e inventario Git. No se repite auditoría exhaustiva de componentes idénticos.

## 2. Integridad y alcance del cambio

| Comparación GitHub | Resultado independiente |
|---|---|
| a1947675...923e143 | Tres commits, únicamente scripts/check_documentation.py (88 adiciones, 25 eliminaciones), tests/test_calidad.py (134 adiciones, 1 eliminación) y agents/tasks/DEV-001/correction-02-response.md (160 adiciones). |
| 4310a88...923e143 | Dos commits documentales; únicamente correction-02-response.md añadido. |
| 923e143...d1717f4 | Un commit, exclusivamente STATUS.md, audit-03-prompt.md, coordinator-review-05.md y verification-ci-prompt.md. No cambia código/configuración. |

El árbol recursivo de base y candidato no está truncado. Las dos únicas fuentes modificadas son las autorizadas. Los identificadores de los blobs de pyproject.toml (`de67e88831ca95c8ac7c26b03e9d66c972482e1a`) y uv.lock (`c3cb1f1443c569ada68f21696471cc443f93f5fe`) coinciden entre base y candidato. También permanecen iguales el paquete, smoke test, scripts/check.py, plantilla y README. TOML recuperado y analizado con tomllib confirma versión de paquete 0.1.0; no hay nueva dependencia ni cambio de backend o lock. La diferencia entre versiones de archivo y paquete es deliberada. Los blobs históricos de revalidación 02 (informe a20801972fe6f699fc6056caf1756244f945449e y respuesta 6a9e336d395a45fbf6ea4c44653d05af3aed5a0a) coinciden con los del commit auditor a183f123. No se alteraron los históricos.

Commits verificados mediante comparación GitHub: 4310a88 (2026-12-07T15:00:28Z, fix: admitir campos multilínea y validar responsables por tarea [DEV-001]); 1d7d1fd (15:05:57Z, docs: registrar las pruebas de la corrección 02 [DEV-001]); 923e143 (15:08:50Z, docs: completar el registro de entrega de la corrección 02 [DEV-001]). La creación de las dos fuentes en 8be6ab3 (2026-12-07T14:36:34Z) está respaldada por la auditoría 02 histórica. Las fechas son del 7 de diciembre de 2026 también en Perú.

Seguridad: árbol bajo data/ sigue limitado a sus dos README, .gitignore no cambia y el delta revisado no incluye documentos reales, secretos evidentes, modelos, servicios ni datos sensibles; los fixtures son sintéticos y temporales. No se realizó escaneo exhaustivo de todo el historial ni auditoría CVE/institucional. La propuesta de CI está en documentación posterior, no constituye implementación ni autorización.

## 3. Revisión manual de los dos módulos

| Archivo | Evidencia |
|---|---|
| scripts/check_documentation.py:1–28 | Encabezado oficial completo, AUTOR Vladmir Molleapasa, DESARROLLO CODEX, fechas ISO reales según Git, tarea DEV-001, RF/E No aplica, entradas/salidas/dependencias/restricciones coherentes; mantiene fila de creación 0.1.0 y añade revisión 0.2.0. |
| scripts/check_documentation.py:29–45, 95–96, 145–250 | Docstring en español describe convención de continuaciones, registro versionado por tarea y revisión manual de identidad. Nuevas funciones con anotaciones y docstrings, comentarios explican validación estructural y marcadores; no prometen autenticación de autoría ni validación semántica total. |
| tests/test_calidad.py:1–28 | Encabezado completo con los mismos autor, desarrollo, tarea, fechas y campos no aplicables; historial de creación preservado y revisión de archivo 0.2.0 añadida. |
| tests/test_calidad.py:29, 152–278 | Docstrings y anotaciones en español, pruebas nuevas claramente delimitadas a continuaciones y asignaciones sintéticas. Conserva pruebas previas de exclusiones, errores, no ejecución/no escritura y flujo de calidad. |

No se detecta regresión documental de AUD-01/02. La revisión manual de exactitud sigue siendo obligatoria; los seis encabezados del candidato no se presentan como certificados solo por una prueba AST.

## 4. Ejecución independiente: entorno, integridad y limitación

Entorno aislado no institucional. Comandos ejecutados:

| Comando | Salida | Código |
|---|---|---|
| uname -sm | Linux x86_64 | 0 |
| python --version | Python 3.13.5 | 0 |
| git --version | git version 2.47.3 | 0 |
| uv --version | uv 0.10.0 | 0 |
| python -m pytest --version | pytest 9.0.2 | 0 |
| python -m ruff --version | No module named ruff | 1 |
| python3.11 --version | command not found | 127 |
| uv python list --only-installed | cpython-3.13.5-linux-x86_64-gnu, con alias python y python3 | 0 |
| timeout 12 git clone https://github.com/elVladdi/duda_razonble.git <destino temporal nuevo>/clone | fatal: unable to access 'https://github.com/elVladdi/duda_razonble.git/': Could not resolve host: github.com | 128 |

La ruta temporal se representa de forma genérica en la transcripción. Un intento de clon fue suficiente para confirmar que persiste la limitación. No se ejecutaron checkout del SHA en un clon, uv sync --locked --python 3.11.18, smoke de distribución instalada, Ruff real fijado, pytest 9.2.0 o comando integrado con las herramientas fijadas. No se instalaron herramientas adicionales ni se simularon metadatos de distribución. No se asignan códigos de salida a comandos no realizados. La consulta Actions para pull_request y push del candidato devolvió lista vacía; no hay workflow en el árbol auditado. AUD-03 no se dispensa.

### 4.1 Recuperación de fuentes y pruebas parciales

Se recuperaron los dos archivos modificados por conector GitHub fijado al SHA candidato, y se reconstruyeron sus copias temporales con los cinco archivos auxiliares de la revalidación anterior, cuya identidad con el candidato se corroboró en el árbol Git. Se comprobó localmente cada uno mediante git hash-object antes de ejecutar pruebas. No se escribió en el repositorio de desarrollo ni se creó un clon simulado.

| Ruta | Hash Git local = blob candidato |
|---|---|
| scripts/check.py | 77009ecda2079bb244fcdc204cf483bc2997ca67 |
| scripts/check_documentation.py | c13c7df765c68b2cf7ec69ff338e164f79bcae11 |
| tests/test_calidad.py | 0393ee7a804a4fa214d4f4479dec62ad00380db4 |
| tests/test_paquete.py | 6a2424355254647c11324c91bd342e4e848ca93c |
| src/duda_razonable/__init__.py | 0ce4c1aff6ad75c4ab0d52b1cb8359f15a5f90fe |
| pyproject.toml | de67e88831ca95c8ac7c26b03e9d66c972482e1a |
| templates/header_python.txt | 742669860cefe0048a3da7764ce2c8f46020b400 |

Los siete hashes coincidieron. El inventario de fuentes del verificador está íntegro. uv.lock se verificó por identidad del blob remoto; no se ejecutó instalación ni se verificó un lock local tras sincronización.

Comandos desde la raíz de la copia temporal:

```text
> python scripts/check_documentation.py
Documentación verificada en 6 archivos.
[salida 0]
> python -m pytest -q tests/test_calidad.py
..............................................                           [100%]
46 passed in 2.05s
[salida 0]
```

46 = 17 casos de calidad previos + 29 nuevos (5 positivos multilínea, 17 negativos, 6 casos de política inyectada y 1 negativo operativo). Las pruebas anteriores incluyen los cuatro escenarios de orden/códigos 7, 5, 9, 0 mediante dobles y control de lectura/no ejecución. No se ejecutó la prueba 47, test_paquete.py, pues requiere instalación. Esta ejecución independiente parcial se hizo con Python 3.13.5 y pytest 9.0.2 ambientales: no se presenta como reproducción integral ni certificación de Linux para el paquete instalado.

## 5. AUD2-01 — Revalidación específica de campos multilínea

Revisión por inspección de scripts/check_documentation.py:95,145–194,196–250. leer_campos acumula solo en OBJETIVO, ENTRADAS, SALIDAS, DEPENDENCIAS y RESTRICCIONES. La continuación requiere dos o más espacios ASCII tras '#', texto no reservado y campo previo descriptivo. Una línea '#' termina la continuidad; error también termina el campo previo. Se quitan espacios exteriores y se une con un espacio. Las líneas con dos puntos se evalúan como campos, no continuaciones; claves duplicadas/desconocidas producen error. El predicado es_texto_de_continuacion rechaza etiquetas estructurales, sangrías ambiguas, bordes y filas de historial. El control de marcadores se aplica al bloque original y a valores unidos, por lo que un marcador entre dos líneas no pasa.

La convención es deliberadamente conservadora: los dos puntos pueden usarse en la primera línea del valor, no en una continuación; etiquetas en mayúsculas reservadas. Esto admite el ejemplo original y reduce ambigüedad sin modificar la plantilla. La convención está documentada en el módulo, líneas 36–41, y en el reporte. No se exige aceptar cualquier formato de prosa; la suficiencia del texto permanece bajo revisión manual.

### 5.1 Casos adicionales propios

Para reproducir los casos de auditoría 02, se cargó el módulo exacto mediante runpy.run_path; se tomó el encabezado de __init__.py y se sustituyó solo el nombre de archivo por muestra.py. Cada ensayo se escribió en un archivo temporal con docstring sintético y raise RuntimeError("NO EJECUTAR") al nivel de módulo. Se llamó revisar_archivo o revisar_encabezado con política sintética cuando procedía; se comprobó igualdad de bytes antes/después. Las muestras no se ejecutaron. Las listas de errores se contrastaron con la expectativa mediante aserciones Python.

| Caso | Resultado real |
|---|---|
| Original: insertar '#                  Continuación indentada del campo anterior.' después de ENTRADAS | [] — aceptado. |
| Para cada uno de los cinco campos, dos fragmentos ('#  Un fragmento adicional.  ' y '#     PDF y texto.') con espacios variables | 5 aceptados; leer_campos devolvió exactamente valor original + ' Un fragmento adicional. PDF y texto.'; sin errores. |
| '#' y continuación sin campo previo | 'continuación huérfana o ambigua'. |
| ENTRADAS duplicada con indentación y dos puntos | 'campo desconocido, repetido o malformado'. |
| NUEVO_CAMPO con dos puntos | 'campo desconocido, repetido o malformado'. |
| SALIDAS sin separador; tabulador tras sangría; una sola sangría | Rechazo con diagnóstico de ambigüedad o malformación, 3 casos. |
| Marcador '<parte del' y 'marcador>.' en líneas sucesivas | 'marcador de plantilla en el encabezado'. |
| Dos puntos dentro de la continuación ('Formato: PDF.') | Rechazado por convención. |
| Borde y fila de historial indentados | 2 rechazados como ambiguos. |
| Continuación tras AUTOR, DESARROLLO, TAREA, VERSIÓN, FECHA CREACIÓN, ÚLTIMA REVISIÓN, REQUERIMIENTOS y EXPERIMENTO | 8 rechazados como huérfanos/ambiguos. |

Total de esta sección: 24 casos (6 positivos, 18 negativos), todos cumplieron sus aserciones. Los 22 casos de continuaciones de la suite también pasaron. No se descubrió nuevo defecto material en el alcance especificado.

**AUD2-01 (baja): CERRADO.** El falso positivo original dejó de reproducirse bajo el formato autorizado y las negativas conservan controles estructurales.

## 6. AUD2-02 — Revalidación de desarrolladores autorizados

scripts/check_documentation.py:96 declara DESARROLLADORES_POR_TAREA = {"DEV-001": frozenset({"CODEX"})}. revisar_encabezado (196–250) recibe una política por tarea, inyectable para ensayos; exige pertenencia del identificador declarado al conjunto de la tarea, sin autorización por defecto para tareas nuevas. AUTOR fijo no depende de política. revisar_historial (107–142) conserva concordancia entre última versión/responsable y encabezado; admite diferencia de mayúsculas/minúsculas de la fila histórica por compatibilidad con 'Codex' previo. La identidad declarada DESARROLLO debe coincidir exactamente con el registro (CODEX en operación actual). No es autenticación de identidad humana o agente: la verificación del encargo y del diff sigue siendo manual.

La CLI llama main() -> revisar_archivo() -> revisar_encabezado() con política operativa por defecto; no lee argumentos ni variables de entorno para cambiarla, y el comando integrado invoca la CLI sin política alternativa. La inyección existe como punto de prueba de la función, no como bandera de ejecución integrada. No se autoriza automáticamente a otro agente. Coordinación debe registrar previamente nuevas asignaciones en el mapa, por cambio versionado/revisado con pruebas y trazabilidad de cambios de archivos existentes. No es necesario abrir una tarea adicional de programación ahora para incorporar una autorización hipotética.

### 6.1 Casos adicionales propios

Misma muestra temporal descrita en 5.1; se sustituyó CODEX por CLAUDE en el encabezado y todas las filas históricas. La política sintética se pasó únicamente a revisar_encabezado; no se modificó el mapa operativo.

| Caso | Resultado real |
|---|---|
| Caso original, CLAUDE en DEV-001 sin autorización | ['DESARROLLO no autorizado para la tarea DEV-001'] |
| Misma muestra, política sintética DEV-001 -> CLAUDE | [] |
| Tarea ENSAYO-003, política sintética ENSAYO-003 -> CLAUDE | [] |
| Misma tarea, registro operativo por defecto | ['DESARROLLO no autorizado para la tarea ENSAYO-003'] |
| ENSAYO-003 con última fila CODEX y encabezado CLAUDE | ['la última versión o el responsable del historial difieren del encabezado'] |
| Cambiar AUTOR a Autor de prueba, responsable sí autorizado | ['AUTOR debe indicar Vladmir Molleapasa'] |
| DESARROLLO vacío con política sintética | campo obligatorio vacío/ausente, no autorizado y discrepancia de historial. |

Adicionalmente se ejecutó la CLI exacta en una raíz temporal con pyproject.toml válido, tres raíces y una muestra DEV-001/CLAUDE. En las cuatro invocaciones se estableció la variable de entorno DESARROLLADORES_POR_TAREA=CLAUDE (no es una interfaz soportada): sin argumentos, con --skip, con --politica CLAUDE y con --help. Las cuatro devolvieron código 1, stdout vacío y stderr 'src/muestra.py: DESARROLLO no autorizado para la tarea DEV-001'. El inventario de nombres y bytes antes/después fue idéntico. Los argumentos no son opciones de ayuda/configuración; no desactivan el control. No se pretende que esto sea una defensa ante modificación arbitraria del propio código.

Total de esta sección: 11 casos (7 de función y 4 de CLI), todos cumplieron aserciones. Las 7 pruebas de autorización de la suite también pasaron. Sumando las secciones 5 y 6: 35 casos adicionales propios, ejecución Python con código 0. No se mezclan con las 46 pruebas pytest ni se cuentan como las 47 fijadas.

**AUD2-02 (media): CERRADO.** Se eliminó la restricción global incondicional sin alterar autorización operativa. Una identidad realmente autorizada puede declararse mediante política por tarea, con autor fijo e historial coherente.

## 7. Evidencia de desarrollo, no independiente

correction-02-response.md y cuerpo de PR #2 reportan clon nuevo en Windows AMD64 con Git 2.54.0.windows.1, CPython 3.11.18, uv 0.13.13 y caché/venv nuevas; uv sync locked, importación 0.1.0, Ruff 0.17.6 conforme, pytest 9.2.0 con 47 passed in 0.50s, seis archivos documentados y control integrado 47 passed in 0.44s, todos salida 0. Reportan git status limpio, identidad de TOML/lock y diff sin errores. Se verificó independientemente que el código del candidato y del commit que Codex afirma haber probado es idéntico (solo reporte posterior). Esto no convierte la ejecución de Codex en ejecución independiente. No se afirma compatibilidad Windows/Linux/GPU ni offline más allá de la evidencia descrita.

## 8. Estado de hallazgos y veredicto

| ID | Severidad histórica | Estado tras revalidación 03 | Evidencia |
|---|---|---|---|
| AUD-01 | Alta | Cerrado (sin regresión) | Encabezados nuevos revisados y seis archivos aceptados. |
| AUD-02 | Media | Cerrado (sin regresión) | Documentación y anotaciones coherentes; suite de calidad y control parcial conformes. |
| AUD-03 | Media | Pendiente | DNS, entorno fijado no disponible; requiere reproducción integral independiente. |
| AUD-04 | Baja | Cerrado (sin regresión) | SHA exacto de candidato y de implementación, diff solo reporte; README y procedimiento de SHA fijo no cambiaron. |
| AUD-05 | Baja | Diferido | Portabilidad offline en DEV-001A, no iniciada. |
| AUD2-01 | Baja | Cerrado | Caso original y 24 casos propios, 22 casos de suite. |
| AUD2-02 | Media | Cerrado | Caso original y 11 casos propios, 7 casos de suite. |

Cinco hallazgos cerrados, uno pendiente, uno diferido. Nuevos defectos materiales identificados: ninguno (0 críticos, 0 altos, 0 medios, 0 bajos nuevos). No ampliar la corrección hacia una gramática universal, autenticación de identidad ni otros lenguajes. La convención de campos y registro previo de nuevas tareas son condiciones operativas documentadas, no defectos actuales.

- **Requisitos originales: conforme con observaciones no bloqueantes**, manteniendo explícita la limitación de reproducción integral conforme al criterio original.
- **Código actual y nuevo estándar, alcance focalizado: conforme**; AUD2-01/02 levantados y sin regresiones demostradas en controles anteriores.
- **Cierre operativo de DEV-001: pendiente. No recomendar fusión todavía.** AUD-03 es una limitación de verificación independiente, no un defecto probado de código. No se concede dispensa ni aprobación humana.

Siguiente decisión recomendada: coordinación/dirección puede proceder a autorizar el encargo separado de CI preparado o disponer reproducción humana en laptop autorizada. Debe comprobarse el candidato definitivo por SHA con entorno limpio, versiones fijadas, caché/venv nuevas, importación, Ruff, pytest (47 pruebas para este candidato), verificador (6 archivos), integrado, lock/TOML y estado Git; conservar evidencia íntegra y revisar cualquier cambio posterior del candidato y workflow. Revisar/aprobar gobierno y código por dirección antes de fusionar. No se implementa CI desde esta auditoría ni se inicia DEV-001A.

Como dato operativo adicional, GitHub informó mergeable=false en la consulta inicial de PR #2; no se ha diagnosticado su causa ni se intenta resolverla. Independientemente de ese metadato, la fusión permanece fuera de alcance y condicionada a dirección.

## 9. Entrega

Rama audit/DEV-001-review-03 desde d1717f4d02a2f6b945a6faa408003a85bf966d1d. Se escriben exclusivamente audits/DEV-001/revalidation-03.md y agents/tasks/DEV-001/audit-03-response.md. PR de auditoría opcional: no se crea. Se mantiene rama de desarrollo y registros históricos intactos. No modificar código, no fusionar PR #2 ni iniciar DEV-001A.
