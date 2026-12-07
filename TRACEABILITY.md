# Trazabilidad inicial RIN → tarea → experimento

Registro de planificación, no reproducción del RIN institucional. Cada fila empieza sin implementar; añadir PR, commit, ruta de código/pruebas y evidencia cuando se implementen. RF adicionales y RNF siguen siendo propuestas.

| RF | Tarea(s) | Línea | Evidencia prevista |
|---|---|---|---|
| 01–05 | DEV-004,013 | E9 | API, estados, hash, aislamiento |
| 06,09–11 | DEV-004,005 | E1 | Validación local por formato, localizadores, OCR; pruebas unitarias mínimas |
| 07–08 | DEV-006 | E2 | F1 tipos y límites |
| 12–13,47 | DEV-007 | E3 | Esquemas, exactitud, estados |
| 14–16 | DEV-008 | E4 | Reglas, entidades, correcciones |
| 17–20 | DEV-011 | E7 | Cotejo y hallazgos M1 |
| 21–25,43–45 | DEV-009 | E5 | Operaciones únicas y asignaciones |
| 26–27 | DEV-013 | E9 | Fidelidad grafo M3 |
| 28–29,50 | DEV-010 | E6 | Recall@k/MRR, vigencia, aislamiento |
| 30–32 | DEV-011 | E7 | Indicios M4 y citas |
| 33–34,48 | DEV-012 | E8 | Informe y respaldo semántico |
| 35–39,41,49 | DEV-013 | E9 | Correcciones, auditoría, configuración, seguridad |
| 40 | DEV-003,014 | E9 | Validación progresiva local y evaluación reproducible reservada |
| 42,51 | DEV-004,013 | E9 | Actualización y procesamiento parcial |
| 46 | DEV-013 y controles desde DEV-004 | E9 | Pruebas de inyección y no fuga |
| RNF-01–06 | DEV-013–016 | E9/piloto | Rendimiento, recuperación, seguridad, API, mantenibilidad, calidad |

## Evidencia por tarea
Al cerrar una tarea, registrar: ID, RF exactos cubiertos y no cubiertos, E, actividad cronograma, archivos, test ID, resultado real, SHA/PR, auditoría y aprobación. No dar cobertura total a un RF por una prueba parcial. DEV-001 es habilitante y no implementa RF funcionales.

## DEV-001 — evidencia de cierre
Actividad 1.2 habilitante, RF/E No aplica, sin cobertura funcional. PR #2; código auditado 923e14388789c43466935d019d4d5dca01a8aedf, CI 14ebad5adc76ccee9f0e78e1e55f68daed92a606 run 47859850227/job 146770687814, 47 pruebas conformes, auditoría final 9faf3b909dfd235a807f2802cd4ca1643eb7de3a y aprobación de dirección 2026-12-07 en agents/tasks/DEV-001/approval.md. Integración acreditada mediante merge de PR #2. AUD-05 diferido y limitación de CI documental registrada; DEV-001A autorizada, sin cobertura RF/E.
