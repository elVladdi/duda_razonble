# VLM-003 — primera herramienta experimental local

Fecha: 2026-12-14. Dirección solicita iniciar código sencillo, documentado y evolutivo para sustituir las pruebas manuales. Desarrollo: CHATGPT, limitado a esta tarea. Coordinación registra el encargo y desarrollo no se autoaprueba.

Base: experimental/vlm-direct. Rama de tarea: dev/VLM-003-pruebas-locales. PR hacia experimental/vlm-direct, no main, por aislamiento explícito de esta alternativa. No fusionar sin aprobación y revisión independiente.

Alcance: script Python que recibe prompt, texto UTF-8 e imagen opcional, invoca Ollama local sin historial, registra respuesta y métricas originales en directorio externo nuevo. Modelo y parámetros configurables; modelo por defecto Qwen3-VL-8B-Instruct Q4_K_M. No OCR, extracción PDF, pipeline, validación de negocio ni nuevas dependencias. Entradas documentales no confiables, sin herramientas ejecutables. Solo modelos instalados localmente y red físicamente desconectada para datos reales.

Rutas permitidas: scripts/vlm_prueba.py, scripts/check_documentation.py (asignación únicamente), docs/vlm-direct/p02.md, agents/tasks/VLM-003/.

Aceptación: tres modos texto/imagen/ambos; mismo prompt versionado o local; salida JSON con respuesta, done_reason, recuentos y duraciones si existen, parámetros e identidad del modelo; huellas de entradas; no sobrescribir salidas ni escribir dentro del repositorio; sin proxy ni redirecciones; errores no exponen contenido documental en consola. Ejecución real y diagnóstico de truncamiento corresponden a dirección en equipo autorizado. No publicar resultados reales.

Registro de solicitud visible: «y no es mejor ya ir escribiendo código para estas pruebas. Código sencillo, pero documentado segun lo establecido en el proyecto. Este código se iría cambiando y ajustando».
