# Registro de decisiones técnicas

| ID | Decisión de trabajo | Estado |
|---|---|---|
| ADR-001 | Repositorio público: solo material publicable; expedientes reales y referencias fuera; sin dataset sintético | Restricción operativa |
| ADR-002 | Python modular, contratos versionados y API como frontera del motor | Propuesta arquitectónica |
| ADR-003 | Selección comparativa de modelos por componente; no proveedor/modelo definitivo | Propuesta experimental |
| ADR-004 | RAG compartido para M1/M4; conciliación y visualización deterministas | Propuesta arquitectónica |
| ADR-005 | Revisión humana; abstención ante ambigüedad; sin decisión automática | Límite de alcance |
| ADR-006 | Rama/PR, pruebas, auditoría independiente y aprobación humana | Aprobado por dirección 2026-12-07 |
| ADR-007 | DEV-001 propone Python 3.11; uv y uv.lock como mecanismo inicial de reproducción | Aprobado por dirección 2026-12-07; verificación integral CI conforme en SHA 14ebad5 |
| ADR-008 | Encabezado obligatorio definido por dirección, documentación en español e historial acumulativo | Aprobado por dirección 2026-12-07; adecuación revalidada conforme |
| ADR-009 | Ejecución experimental offline; DEV-001A para portabilidad laptop/laboratorio | Aprobado como requisito de diseño 2026-12-07; mecanismo mínimo Windows x64 validado y aprobado el 2026-12-07; laboratorio pendiente |

| ADR-010 | Revisión proporcional al riesgo, CI verificable, prompts acotados, correcciones consolidadas y deuda no bloqueante | Directriz de dirección, 2026-12-07; no reduce calidad ni elimina aprobación |
| ADR-011 | Cuatro expedientes existentes para validación funcional incremental; sin generación de dataset sintético; solicitar insumos cuando sean necesarios | Directriz de dirección, 2026-12-07; uso sujeto a autorización institucional; no reemplaza evaluación reservada |
| ADR-012 | Acceso documental desacoplado: carpetas locales con raíz externa en laptop/laboratorio; en producción servicio API con almacenamiento autorizado local/remoto/nube | Directriz de dirección, 2026-12-07; implementación local primero, conectores diferidos |

| ADR-013 | Entrega conjunta DEV-002/003/004, con contratos, preparación y motor local trazables por separado; primera ejecución humana sobre EXP-001; privacidad previa a ingesta | Aprobado por dirección 2026-12-07; sin autorizar DEV-005 ni acceso a datos por agentes |

| ADR-014 | Sustitución temporal de CODEX por CHATGPT exclusivamente para DEV-002/003/004, con chat de desarrollo separado de coordinación y auditoría; atribución real y pruebas verificables | Aprobado por dirección 2026-12-07; sin cambio de alcance, calidad ni autorización para otras tareas |

| ADR-015 | DEV-005 experimental incremental: todos los archivos, ejecución offline y licencias aptas para uso institucional; mantener MD/JSON, ajustar durante experimentación, no exigir umbrales previos, diferir integración; CODEX solo código/pruebas unitarias | Directriz y autorización de dirección 2026-12-09; no elige motor definitivo ni amplía a DEV-006 |

| ADR-016 | CODEX exclusivamente código y pruebas unitarias focalizadas en entorno preparado; coordinación asume todo lo demás; si falta un recurso, CODEX informa y no lo investiga. Encargos pequeños y fin explícito | Directriz permanente de dirección 2026-12-09, reiterada tras consumo de cuota en DEV-005; prevalece sobre roles históricos, no elimina calidad ni auditoría |

Aprobación de GOV-001 y DEV-001 por dirección: agents/tasks/DEV-001/approval.md. No constituye aprobación institucional de datos, modelos ni infraestructura. Deuda CI específica de PR #2 registrada para DEV-001A.

Cada nueva decisión documenta contexto, opciones, razones, consecuencias, fecha, estado y aprobador. No inventar aprobaciones. No se seleccionó licencia, servicio LLM, infraestructura, modelo definitivo ni tamaño muestral.
