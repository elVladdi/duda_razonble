# Estado del proyecto
Actualización de coordinación: 2026-12-07.

- Fase: gobernanza / preparación de experimentación.
- GOV-001: gobernanza aprobada expresamente por dirección el 2026-12-07.
- DEV-001: **aprobado por dirección el 2026-12-07; integrado y cerrado al fusionar esta constancia mediante PR #2**. Código auditado 923e14388789c43466935d019d4d5dca01a8aedf; CI integral satisfactoria 14ebad5adc76ccee9f0e78e1e55f68daed92a606, run 47859850227/job 146770687814, 47 pruebas, Ruff y seis archivos, importación 0.1.0. Auditoría final 9faf3b909dfd235a807f2802cd4ca1643eb7de3a: seis cerrados, AUD-05 diferido. Aprobación en agents/tasks/DEV-001/approval.md. CI posterior en rojo por guardia específica de identidad que rechaza cambios Markdown aprobados (run 47861825404); código y workflow idénticos, deuda operativa a resolver en DEV-001A; no se certifica nuevo head documental como CI verde.
- Estándar de documentación indicado por dirección después de lanzar DEV-001: incorporado en esta rama como cambio de gobernanza; adecuación de los seis archivos revalidada; mejoras de extensibilidad revalidadas conformes; gobierno aprobado por dirección. No modifica los criterios originales retrospectivamente.
- DEV-001A: **técnicamente conforme; pendiente exclusivamente de aprobación humana y fusión de PR #4**. Código validado por dirección c5415468c31d2db25ea3d9a8338e92b250b54113; corrección CI 5631781f8799dcb46c5b15b8ada10fe09d061580; CI satisfactoria runs 47874530675 y 47875142054 (head 7730ab6235b82fc9b8c6b9364566ed7e32e5f861), 54 pruebas, nueve archivos, Ruff, integrado e integridad final. Revalidación independiente b4df914160c018041ca0c431c4651f54276cac3d: AUD1A-01 y AUD-05 cerrados en alcance mínimo Windows x64, cero bloqueos técnicos. Sin cambios al instalador/bundle, no repetir restauración humana. Laboratorio pendiente de diagnóstico y validación; causa raíz exacta de autocarga no demostrada, limitaciones de verificación independiente de binarios/PyPI registradas. Mejora preventiva de privacidad antes de ingesta real. Sin aprobación humana ni fusión.
- DEV-002–DEV-016: pendientes, no autorizadas para ejecución automática.
- RF-01–RF-51 y RNF-01–RNF-06: sin implementar; RF-42–RF-51 y RNF son propuestas sujetas a validación.
- E1–E9: no ejecutados; no existen métricas de desempeño ni modelos seleccionados.
- H1–H7: pendientes. Fecha de inicio, equipo, metas, reglas, autorización de datos e infraestructura sin confirmar.
- Fuentes completas fuera del repositorio público.

Próxima acción: obtener aprobación humana de DEV-001A y autorización de fusión PR #4, cerrar Issue #3 e iniciar siguiente encargo autorizado. Proponer agrupación de DEV-002/003/004 para primera ingesta funcional ejecutable, conservando criterios y trazabilidad por tarea, sin dataset sintético y reforzando privacidad antes de acceso a expedientes. DEV-002 y posteriores aún no autorizadas.
