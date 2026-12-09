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

## DEV-001A — evidencia de cierre
Actividad 1.2 habilitante, RF/E No aplica. PR #4; código humano c5415468c31d2db25ea3d9a8338e92b250b54113, corrección CI 5631781f8799dcb46c5b15b8ada10fe09d061580; CI 7730ab6235b82fc9b8c6b9364566ed7e32e5f861 run 47875142054/job 146824687887, 54 pruebas y nueve archivos, head posterior 825b9d070736f4b610c9d17cc450594a2f629e59 run 47878137546 success. Auditoría b4df914160c018041ca0c431c4651f54276cac3d cierra AUD1A-01 y AUD-05 (Windows x64 mínimo). Aprobación humana 2026-12-07, agents/tasks/DEV-001A/approval.md; cierre sujeto a integración PR #4. Laboratorio pendiente. DEV-002/003/004 autorizadas como entrega conjunta, sin cobertura funcional todavía.

## DEV-002/003/004 — evidencia de cierre
PR #6; contrato 2.1.0 (DEV-002, RF-01,12–16,21–26,33,47 soporte contractual, no implementación semántica); protocolo de validación incremental (DEV-003, RF-40 parcial, sin conjunto reservado ni evaluación generalizable); ingesta local, inventario/huellas, formatos candidatos, versiones, cola, aislamiento y errores (DEV-004 RF-01–06,42,51 parciales). Código src/duda_razonable/contratos.py, ingesta.py, cola.py, schemas, tests y documentación local. API, antivirus institucional, lectura de contenido, integración y evaluación reservada pendientes. Candidato 35cdc7fdfabb14de6420f16dba6a3938a7418395; 233 pruebas aprobadas en CI 48368022231/job 148532209924, auditoría 06 commit 1a188103968a0c9bbeb3950009d2b96b0956a93e, informes incorporados sin cambios técnicos. Aprobación humana 2026-12-09 en agents/tasks/DEV-002/approval.md; integración al fusionar PR #6. No se certifican causas de errores de casos reales ni cotejo individual. E1 todavía no ejecutado.