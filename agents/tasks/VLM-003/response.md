# VLM-003 — Respuesta del desarrollador

Fecha: 2026-12-14. Rol: Desarrollador CHATGPT. Rama exclusiva experimental/vlm-direct. Versión instrumental 0.1.0; RF/E de gobierno: no aplica. Encargo [prompt.md](prompt.md). Base técnica 946dda3a374bbbad9d47c654353f05b8a4f4e86d; head inicial f47968ed17f7443eaedb98b7c24ec0d93cc39726 (solo añadió prompt). Candidato probado [28cf6d1dc17e1f1dc0d41df1d56a98c233898b73](https://github.com/elVladdi/duda_razonble/commit/28cf6d1dc17e1f1dc0d41df1d56a98c233898b73). Leídos AGENTS.md, PROTOCOL.md, SECURITY.md, CODING_STANDARDS.md, STATUS.md, docs/vlm-direct/README.md, encargo, configuración y verificador existentes. PR #8 cerrada sin fusión; se consultó su antecedente 46187be6b2cdbe35dd82fdd29287eb2b3c8df032 como referencia no aprobada. Se reutilizó selectivamente el patrón de funciones, biblioteca estándar, API loopback, huellas y registro; no se fusionó ni se importó automáticamente su historial. Sin cambio de experimental/mvp o main.

## Implementación

Cliente Python local, una sola consulta nueva a /api/generate, sin contexto, mensajes previos, herramientas, proxies ni redirecciones. HTTPConnection fijo a 127.0.0.1:11434, stream=false. Antes de enviar datos, consulta /api/version, /api/tags y /api/show: exige coincidencia única de etiqueta local explícita, tamaño positivo, model_info no vacío y ausencia de remote_model/remote_host; rechaza etiquetas cloud. No descarga modelos. Comprobación basada en información suministrada por Ollama, no certifica identidad del servidor o desconexión física.

Modos texto, imagen y ambos; un TXT UTF-8 y/o PNG/JPEG según firma, prompt común [p02-prompt.txt](p02-prompt.txt) exactamente según encargo. Texto se agrega tras dos saltos de línea. Imagen base64; no OCR, PDF, clasificación, contrastación, sesión conversacional ni procesamiento de expedientes. Defaults qwen3-vl:8b-instruct-q4_K_M, temperature=0, seed=42, num_ctx=8192, num_predict=4096; se registra lo solicitado, no se afirma configuración efectiva. Límite de entrada 32 MiB por archivo y respuesta 64 MiB; timeout de socket configurable 900 s inicial, no plazo total estricto.

F5 y CLI comparten scripts/vlm_prueba.py y configuración reutilizable local/vlm.json ignorada por Git. Ejemplo público configs/vlm.example.json con P02-B4 en modo texto. Rutas absolutas para entradas/resultados; prompt relativo a checkout permitido. Resultados en raíz existente fuera del checkout y de otros repositorios detectados por .git; corrida nueva etiqueta-UTC-uuid, escritura exclusiva. No se sobrescribe configuración ni resultados existentes. .gitignore conserva demás exclusiones y permite únicamente .vscode/launch.json dentro de .vscode; en la base no existía launch.json versionado.

respuesta.txt conserva campo response completo en UTF-8, resultado.json conserva respuesta API íntegra, fecha UTC, versión script, Ollama, digest disponible, modo, opciones solicitadas, SHA-256 de bytes de entradas y del prompt enviado, done, done_reason, prompt_eval_count, eval_count, total_duration, load_duration, prompt_eval_duration, eval_duration y segundos del cliente. Metadatos ausentes: null y lista explícita; duración Ollama en ns. Errores HTTP se registran por código/etapa sin cuerpo de error; si se creó destino se intenta guardar JSON diagnóstico. Código 0: respuesta registrada, no certifica completitud/fidelidad; 1: ejecución/escritura fallida; 2: configuración, entrada o destino inválido. Consola sin contenido, rutas ni huellas.

## Archivos de la entrega técnica

- scripts/vlm_prueba.py: cliente, versión 0.1.0.
- scripts/check_documentation.py: solo registro de asignación VLM-003 (CHATGPT), encabezado/historial 0.2.4, sin alterar otras reglas.
- tests/test_vlm_prueba.py: seis pruebas focalizadas con subcasos.
- configs/vlm.example.json: configuración pública.
- .vscode/launch.json y .gitignore: perfil F5 específico y excepción de versionado mínima.
- agents/tasks/VLM-003/p02-prompt.txt: prompt común literal.
- docs/vlm-direct/p02.md: instrucciones, diagnóstico, protocolo comparativo y límites.
- .github/workflows/vlm-003.yml: CI propia de experimental/vlm-direct.

Nueve rutas modificadas/añadidas, sin eliminaciones ni cambios de dependencias, lock, paquete, ingesta, cola, contratos o gobierno global. Se revisaron las nueve rutas del delta staged; no se detectaron NUL ni patrones de credenciales examinados (no equivale a escaneo integral). Los fixtures mínimos son ficticios y no derivan de expedientes. No se publicaron originales, nombres, datos, resultados, rutas ni huellas privadas reales.

## Pruebas efectivamente ejecutadas

[CI run 49399372521 / job 152044659533](https://github.com/elVladdi/duda_razonble/actions/runs/49399372521/job/152044659533), SHA exacto 28cf6d1dc17e1f1dc0d41df1d56a98c233898b73, completed/success; cinco pasos exitosos, logs consultados. Windows, Python 3.11.9 preinstalado, sin instalar dependencias ni modelos.

`py -3.11 -m unittest discover -s tests -p test_vlm_prueba.py -v`: 6/6, 0.346 s, OK.

- test_configuracion_f5_y_prompt: perfil F5, configuración sin argumentos, parámetros y prompt literal.
- test_http_loopback_y_fallo: transporte loopback simulado, rechazo HTTP 302 y fallo 503 registrado.
- test_modelo_ausente_y_remoto: modelo ausente, remoto en tags/show, falta de evidencia local y etiqueta cloud; no generación.
- test_opcionales_ausentes: digest y métricas ausentes sin inventar valores.
- test_rutas_y_entradas_invalidas: salida dentro de checkout, destino existente intacto, firmas/UTF-8/parámetros inválidos sin envío.
- test_tres_modos_y_metricas: TXT, JPEG y ambos; payload sin historial, stop/length, hashes, respuesta íntegra, métricas y nuevas corridas.

Control documental focalizado mediante revisar_archivo del verificador existente: 4 archivos conformes (cliente, pruebas, verificador y workflow), incluyendo AST/docstrings Python y encabezados. `git check-ignore local/vlm.json .vscode/settings.json`: ambas rutas reportadas como ignoradas. No se repitieron suites históricas. Las llamadas API fueron simuladas; no se ejecutó Ollama, F5 real ni expedientes reales. No se afirma funcionamiento efectivo del modelo, fidelidad, rendimiento o diagnóstico causal.

## Ejecución por dirección tras auditoría y autorización

Actualizar únicamente experimental/vlm-direct, abrir checkout en VS Code, seleccionar Python 3.11 existente y perfil **VLM-003 — prueba local**. Conservar copia de cualquier launch.json local no versionado antes de actualizar. Crear local/ si falta y copiar configs/vlm.example.json a local/vlm.json solo si no existe. Editar rutas absolutas del TXT preparado y raíz existente externa de resultados. Mantener modo=texto, etiqueta=P02-B4, opciones iniciales; prompt por defecto apunta a p02-prompt.txt. Desactivar funciones cloud del servidor, reiniciarlo según corresponda, verificar modelo local y desconectar físicamente la red antes de datos reales. F5 sin preguntas; alternativa `python scripts/vlm_prueba.py`. Instrucciones completas en [docs/vlm-direct/p02.md](../../../docs/vlm-direct/p02.md).

Primero P02-B4 mediante API sin historial, con los parámetros nominales de B.3. El cambio CLI→API es otra variable; no afirmar causa de truncamiento. Consultar done_reason, eval_count y demás metadatos junto al cotejo manual de filas y campos. stop no garantiza cobertura; length indica parada por límite reportada. Después, cuando se autorice, A/B/C con mismas opciones, mismo prompt y fuente, cambiar solo representación; para aislar límites variar un parámetro por corrida. No iniciar preparación PDF o etapas posteriores.

## Decisiones y limitaciones

Se fijó loopback y puerto, se usa etiqueta explícita local, no nombres de registro remoto, y se comprueba tags/show con evidencia positiva de pesos locales. Esto no autentica el servidor, no certifica el entorno ni impide actividad de otro proceso; desconexión física y permisos locales son responsabilidad de dirección. El cliente no verifica decodificación completa de imagen, solo firma; Ollama valida contenido. Los límites de entrada/respuesta son provisionales y el timeout de socket no equivale a un límite total estricto. No se ha verificado el Ollama real del usuario, la extensión debugpy de su equipo, ni se ha resuelto causa de la parada prematura: se ha preparado el instrumento para obtener evidencia. No se instala nada ni se inicia P02-B4 real desde el agente. La ejecución local queda pendiente de auditoría y autorización de dirección. No se abre PR ni se fusiona ninguna rama, según excepción experimental del encargo.

## Registro de respuesta visible

VLM-003 implementado en experimental/vlm-direct, versión 0.1.0. Cliente local para TXT, imagen o ambos, ejecución F5, configuración persistente, prompt común y resultados privados por corrida. Modelo Qwen3-VL-8B-Instruct Q4_K_M; temperatura 0, semilla 42, contexto 8192, predicción 4096, sin historial y streaming desactivado. P02-B4 es la primera ejecución prevista. Pruebas focalizadas 6/6 y control documental 4 archivos conformes, CI satisfactoria. SHA técnico 28cf6d1dc17e1f1dc0d41df1d56a98c233898b73. Informe y guía de ejecución versionados. Pendiente auditoría independiente y validación de Ollama real; no se acredita causa de finalización prematura ni calidad de extracción. Se mantiene independencia del MVP.

Encargo visible de dirección: ejecutar agents/tasks/VLM-003/prompt.md en experimental/vlm-direct; priorizar simplicidad, documentación, reutilización y F5; mantener línea independiente de experimental/mvp; registrar implementación, pruebas y respuesta en repositorio.
