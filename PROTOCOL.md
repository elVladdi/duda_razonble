# Protocolo de trabajo y comunicación

1. Coordinación define ID, alcance, dependencias, referencias, criterios de aceptación, rutas permitidas y prompt en agents/tasks/<ID>/prompt.md.
2. Dirección asigna la tarea. Desarrollo lee AGENTS.md y el prompt, revisa main y crea rama dev/<ID>-<slug>. No asumir acceso de otros agentes ni ejecutar otras tareas.
3. Implementación incremental con commits pequeños: tipo: descripción [DEV-XXX]. Pruebas reproducibles y verificación de secretos/datos staged. Reporte en agents/tasks/<ID>/response.md con cambios, archivos, comandos, resultados, limitaciones, RF/E, rama/commit/PR. Si se solicita corrección: correction-01-prompt.md y correction-01-response.md, etc.
4. Desarrollo abre PR hacia main (o informa bloqueo si no puede). No fusiona ni altera criterios. Coordinación registra solicitud de auditoría en agents/tasks/<ID>/audit-prompt.md.
5. Auditor independiente revisa SHA/diff concreto, reproduce pruebas cuando pueda y deja audits/<ID>/report.md (o review/artefacto equivalente accesible a coordinación). Indica hallazgos críticos/altos/medios/bajos, evidencia, prueba, recomendación y veredicto. No certifica lo no comprobado. Registrar la respuesta visible en agents/tasks/<ID>/audit-response.md; si informe no está en rama de desarrollo, referenciar su commit o PR.
6. Coordinación revisa y emite correcciones o propone cierre. Dirección aprueba; solo entonces persona autorizada fusiona, actualiza BACKLOG/STATUS/TRACEABILITY y registra decisión. No marcar implementado por solo crear código.
7. En cada nuevo chat, proporcionar rol, repositorio/rama y ruta del prompt; el agente lee el contexto desde allí. En chat responde con rutas, referencia de versión y bloqueos; no depender de memorias de otras sesiones.

## Registro seguro
Guardar prompts y respuestas visibles completas solo si son publicables; ante datos reservados, redactar antes del commit y registrar tipo de omisión y referencia a canal institucional autorizado, sin copiar el contenido. Incluir fecha, rol, ID, versión y relación con cambios. No registrar cadenas privadas de razonamiento, secretos ni datos personales. No subir archivos internos ni siquiera temporalmente.

## Estados
Pendiente → autorizada → en desarrollo → revisión → corrección (si aplica) → aprobada → integrada. Bloqueada puede interrumpir cualquier estado. Cada transición requiere evidencia; las aprobaciones no se presumen.

## Criterio obligatorio de documentación
Cada entrega nueva o corrección debe ajustarse a CODING_STANDARDS.md. Desarrollo registra comprobación de encabezados, docstrings, comentarios, historial y referencias; auditoría comprueba tanto formato como contenido. No fusionar código no conforme. Cuando un criterio se introduce después de una entrega, registrar el cambio de alcance y evaluarlo por separado de los criterios originales; no atribuir retroactivamente un incumplimiento.
