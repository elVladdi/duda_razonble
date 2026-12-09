# Backlog técnico inicial

IDs estables; estado detallado en STATUS.md. Las dependencias son de entrega: prototipos aislados pueden adelantarse con fixtures, pero no aprobar integración sin sus dependencias. DEV-001 aprobado; cerrado al fusionar PR #2. DEV-001A aprobada; cierre al integrar PR #4. DEV-002/003/004 aprobadas el 2026-12-09, cierre al integrar PR #6; DEV-005 autorizada el mismo día tras dicha integración; DEV-006 y posteriores no autorizadas. Cada siguiente tarea necesita prompt y aceptación de coordinación.

| ID | Paquete | Entregable | Referencia | Depende de |
|---|---|---|---|---|
| GOV-001 | Gobernanza | Estructura y reglas iniciales | T.1 / 1.1 | — |
| DEV-001 | Fundamentos | Entorno Python, paquete mínimo, calidad y smoke tests | 1.2 / habilitante | GOV-001 |
| DEV-001A | Portabilidad | Instalación y diagnóstico ejecutable en laptop; guía reproducible offline y transferencia verificada para laboratorio según diagnóstico y permisos; configuración externa | 1.2 / habilitante | DEV-001 |
| DEV-002 | Contratos | Esquemas versionados: expediente, DAM mínima provisional, evidencia, campos, hallazgos, pagos | 1.2 / RF-01,12–16,21–26,33,47 | DEV-001A |
| DEV-003 | Preparación y evaluación | Validación funcional progresiva de cuatro expedientes existentes en entorno autorizado; registro/evaluador según necesidad, sin dataset sintético; prueba reservada futura separada | 1.3 / RF-40 | DEV-002 |
| DEV-004 | Ingesta | Adaptador local configurable, inventario, hash, formatos, seguridad, versiones y aislamiento; comando de validación y salidas revisables | RF-01–06,42,51 | DEV-002,003 |
| DEV-005 | E1 | Lectura nativa y OCR/layout comparables, PDF mixto | RF-06,09–11 | DEV-003,004 |
| DEV-006 | E2 | Clasificación y segmentación; comparar orden de lectura | RF-07–08 | DEV-003,005 |
| DEV-007 | E3 | MD y JSON con estados, localizadores y extractores alternativos | RF-12–13,47 | DEV-003,005,006 |
| DEV-008 | E4 | Validación, entidades y corrección versionada | RF-14–16 | DEV-003,007 |
| DEV-009 | E5 | Correlación de pagos, deduplicación, conciliación y ambigüedad | RF-21–25,43–45 | DEV-003,008 |
| DEV-010 | E6 | Recuperación híbrida, vigencia, aislamiento y métricas | RF-28–29,50 | DEV-003,007 |
| DEV-011 | E7 | Cotejo M1 e indicios M4 con evidencia y reglas autorizadas | RF-17–20,30–32 | DEV-008,009,010 |
| DEV-012 | E8 | Consolidación y verificación de citas | RF-33–34,48 | DEV-011 |
| DEV-013 | E9 | Grafo M3, orquestación/API, auditoría, seguridad y regresión | RF-02–05,26–27,35–42,46,49,51; RNF | DEV-004–012 |
| DEV-014 | Validación | Prueba reservada autorizada e informe de selección | 1.10 / RF-40 | DEV-013 y H2 |
| DEV-015 | Piloto | Motor y visor mínimo, calidad, operación paralela y ajustes | 2.1–2.4 | H3 y autorización |
| DEV-016 | Producción | Diseño técnico, integración, pruebas y despliegue | 3.1–3.4 | H5 antes de liberar |

Los paquetes son propuestas técnicas, no compromisos de negocio. Los datos reales y reglas detalladas requieren autorización institucional y canal aprobado. DEV-013 se desglosará en tareas menores antes de implementarse.

Dirección ejecutará cada entrega funcional en su equipo autorizado. Los cuatro expedientes iniciales solo aportan validación funcional, no sustituyen H2 ni el conjunto reservado de evaluación. La API de producción podrá entregar documentación desde almacenamiento local/remoto/nube autorizada, detrás de una interfaz de acceso documental; no desarrollar conectores antes de necesitarlos. Las asignaciones a Codex pueden agrupar tareas compatibles sin perder criterios ni trazabilidad; iniciar DEV-002/003/004 desde main con PR #4 integrada.
