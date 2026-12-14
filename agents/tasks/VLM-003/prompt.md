# VLM-003 — Cliente experimental local, primera iteración

Fecha: 2026-12-14. Rol: Desarrollador (CHATGPT, chat Desarrollador).
Rama exclusiva: experimental/vlm-direct. Base técnica: 946dda3a374bbbad9d47c654353f05b8a4f4e86d (más este encargo documental).
Dirección autoriza desarrollar código experimental sencillo y evolutivo, respetando la separación de roles. Leer AGENTS.md, PROTOCOL.md, SECURITY.md, CODING_STANDARDS.md, STATUS.md y docs/vlm-direct/README.md. La PR #8 se cerró sin fusionar por separación de responsabilidades; su rama constituye un antecedente no validado, no una implementación aprobada. Puede consultarse y reutilizarse selectivamente previa revisión propia, sin fusionar ni importar automáticamente el historial.

## Objetivo inmediato
Diagnosticar la finalización prematura de las respuestas de Qwen3-VL-8B al extraer tablas desde texto nativo y preparar comparaciones controladas de texto, imagen y ambos. No construir todavía el pipeline de expedientes.

## Evidencia experimental previa (resumen publicable)
Windows, Intel Core i9-14900HX, 31.73 GiB RAM, RTX 5060 Laptop (8151 MiB), Ollama 0.40.19, modelo qwen3-vl:8b-instruct-q4_K_M, ID corto 70e58e37beb1. Capacidad vision declarada y recepción de imagen observada. P01: identificación favorable con errores de fidelidad. P02-A, imagen, contexto nominal 4096: 20/20 filas y 179/180 campos correctos según cotejo previo. P02-B.1, texto, contexto nominal 4096: 10 filas completas; B.2, segunda intervención en misma sesión: 19 filas completas, 178 campos completos correctos; B.3, contexto nominal 8192 y num_predict 4096: una fila completa. Temperatura 0 y semilla 42 solicitadas; configuración efectiva de cada prueba CLI no acreditada independientemente. Causa de parada desconocida. No confundir cobertura con exactitud ni afirmar que el contexto causó truncamiento. P02-C pendiente. Originales y salidas completas permanecen en el ámbito autorizado, no en GitHub. Desconexión física no acreditada.

## Trabajo
1. Implementar un cliente Python mínimo, preferentemente funciones, para /api/generate de Ollama en loopback, sin historial, sin herramientas, sin proxies/redirecciones ni llamadas externas. Verificar que el modelo esté instalado localmente y no sea remoto/cloud; no descargar modelos automáticamente. Usar biblioteca estándar, evitar dependencias nuevas. Una consulta acepta TXT UTF-8, una imagen PNG/JPEG o ambos, y prompt desde archivo. No agregar OCR, parsing de PDF, clasificación ni contrastación todavía.
2. Un único punto de entrada ejecutable desde VS Code con F5, sin preguntas interactivas, y CLI opcional. Configuración local ignorada por Git, ejemplo público sin datos reales. Rutas y parámetros configurables; reutilizar configuración entre ejecuciones. Revisar .gitignore y configuración F5 existentes antes de modificar; no romper otros componentes. No fijar rutas personales ni sobrescribir resultados anteriores. Salidas fuera del checkout, en carpeta nueva por corrida.
3. Valores iniciales: modelo qwen3-vl:8b-instruct-q4_K_M, temperature=0, seed=42, num_ctx=8192, num_predict=4096. Registrar parámetros solicitados, versión de Ollama, digest completo si disponible, versión de script, fecha, huellas de entradas, respuesta íntegra y metadatos del servidor: done, done_reason, prompt_eval_count, eval_count, duraciones; distinguir datos no disponibles. Guardar respuesta.txt y resultado.json privados; errores explícitos sin exponer contenido documental en consola. Código de salida exitoso no certifica completitud ni fidelidad.
4. Fijar el prompt común P02 en archivo versionado (ver texto al final). Mantener la misma instrucción en los tres modos. Primero P02-B4 mediante API sin historial; luego comparar A/B/C con misma configuración e interfaz. Cambiar un solo parámetro por corrida cuando se aísle un límite. No anticipar al modelo errores previos. No ejecutar expedientes reales desde el agente ni CI.
5. Documentar comandos, configuración y F5 en docs/vlm-direct/p02.md. Actualizar registro de asignación del verificador documental para VLM-003 (CHATGPT) si corresponde, conservando demás reglas. Encabezados oficiales, autor Vladmir Molleapasa, DESARROLLO CHATGPT, historial acumulativo, docstrings y comentarios en español. No modificar gobierno global ni versiones del paquete por esta prueba.

## Verificación focalizada
Pruebas automatizadas mínimas con respuestas API simuladas y fixtures ficticios no derivados de expedientes: texto, imagen, ambos, captura de stop/length y métricas, ausencia de campos opcionales, fallo HTTP, modelo ausente/remoto, salida dentro del repositorio y salida existente. Verificar configuración/F5 y documentación. Ejecutar solo pruebas nuevas y controles directamente relacionados, en entorno disponible o CI focalizada sin instalar modelos ni usar datos reales. Registrar comandos y resultados efectivos, SHA probado y limitaciones. No repetir suites históricas. No afirmar que una simulación acredita funcionamiento real de Ollama. Si no se puede ejecutar alguna comprobación, indicar bloqueo.

## Rutas permitidas
scripts/vlm_prueba.py, scripts/check_documentation.py (registro de asignación e historial), tests/test_vlm_prueba.py, .gitignore y .vscode/launch.json (cambios mínimos si necesarios), ejemplo de configuración pública en configs/, docs/vlm-direct/p02.md, agents/tasks/VLM-003/, workflow focalizado propio si necesario. No modificar otros módulos. Mantener main y experimental/mvp intactos.

## Entrega
Publicar código y agents/tasks/VLM-003/response.md exclusivamente en experimental/vlm-direct, siguiendo la excepción experimental ya utilizada en MVP-02. No fusionar PR/main ni declarar aprobación. Registrar prompt y respuesta visible con redacción segura, versión, archivos, SHA, pruebas, instrucciones F5 y bloqueos. RF/E de gobierno no asignados a esta tarea instrumental. Coordinación solicitará auditoría independiente focalizada. Dirección ejecutará P02-B4 en equipo autorizado y desconectado. No iniciar preparación PDF ni etapas posteriores.

## Prompt común P02 (sin datos ni rutas reales)
Extrae íntegramente la información de la tabla de mercancías del documento proporcionado.

Presenta una tabla con las siguientes columnas:

- Número de ítem.
- Marca.
- Código de mercancía.
- Descripción original.
- Número de bultos.
- Cantidad.
- Unidad de medida.
- Precio unitario.
- Importe total.

Indica también los totales consignados en el documento, la moneda y el número de ítems.

Conserva exactamente los códigos, descripciones y valores numéricos visibles.

No traduzcas, resumas, corrijas ni completes información. Si algún carácter o valor no es legible, identifícalo expresamente.

## Registro de coordinación
Dirección solicitó código sencillo, documentado y evolutivo; posteriormente precisó que la generación corresponde al chat Desarrollador y que prompts y respuestas deben quedar en Git. Autorizó regularizar el flujo. PR #8 cerrada sin fusión; se conserva antecedente no aprobado. Este encargo sustituye la asignación anterior en la rama no integrada. Coordinación no implementa código en esta iteración.
