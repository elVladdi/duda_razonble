# Estado del proyecto
Actualización de coordinación: 2026-12-07.

- Fase: gobernanza / preparación de experimentación.
- GOV-001: gobernanza aprobada expresamente por dirección el 2026-12-07.
- DEV-001: **aprobado por dirección el 2026-12-07; integrado y cerrado al fusionar esta constancia mediante PR #2**. Código auditado 923e14388789c43466935d019d4d5dca01a8aedf; CI integral satisfactoria 14ebad5adc76ccee9f0e78e1e55f68daed92a606, run 47859850227/job 146770687814, 47 pruebas, Ruff y seis archivos, importación 0.1.0. Auditoría final 9faf3b909dfd235a807f2802cd4ca1643eb7de3a: seis cerrados, AUD-05 diferido. Aprobación en agents/tasks/DEV-001/approval.md. CI posterior en rojo por guardia específica de identidad que rechaza cambios Markdown aprobados (run 47861825404); código y workflow idénticos, deuda operativa a resolver en DEV-001A; no se certifica nuevo head documental como CI verde.
- Estándar de documentación indicado por dirección después de lanzar DEV-001: incorporado en esta rama como cambio de gobernanza; adecuación de los seis archivos revalidada; mejoras de extensibilidad revalidadas conformes; gobierno aprobado por dirección. No modifica los criterios originales retrospectivamente.
- DEV-001A: **aprobada por dirección, integrada y cerrada el 2026-12-07 mediante PR #4; merge 61f45eb825716129782bf944f9e9d70da5e5abf8, issue #3 cerrada**. Candidato humano c5415468c31d2db25ea3d9a8338e92b250b54113; corrección CI 5631781f8799dcb46c5b15b8ada10fe09d061580; auditoría final b4df914160c018041ca0c431c4651f54276cac3d; AUD1A-01/AUD-05 cerrados en alcance mínimo Windows x64. CI satisfactoria de head 825b9d070736f4b610c9d17cc450594a2f629e59 run 47878137546; 54 pruebas y nueve archivos acreditados en CI anterior run 47875142054/job 146824687887. Aprobación agents/tasks/DEV-001A/approval.md. Laboratorio pendiente, limitaciones de verificación de binarios y causa raíz exacta de autocarga registradas.
- DEV-002, DEV-003 y DEV-004: autorizadas como encargo conjunto tras fusión de PR #4; desarrollo CHATGPT temporal en chat separado, por autorización expresa del 2026-12-07. Rama dev/DEV-002-004-ingesta, issue #5. Encargo agents/tasks/DEV-002/prompt.md. Entregables y criterios separados. No acceso a expedientes por agentes ni CI; primera prueba funcional por dirección en entorno autorizado. DEV-005–DEV-016 pendientes y no autorizadas.
- RF-01–RF-51 y RNF-01–RNF-06: sin implementar; RF-42–RF-51 y RNF son propuestas sujetas a validación.
- E1–E9: no ejecutados; no existen métricas de desempeño ni modelos seleccionados.
- H1–H7: pendientes. Fecha de inicio, equipo, metas, reglas, autorización de datos e infraestructura sin confirmar.
- Fuentes completas fuera del repositorio público.

Próxima acción: desarrollar con agente CHATGPT asignado DEV-002/003/004 en una rama y PR conjunta; validar ingesta local por dirección y auditar antes de aprobación. Resolver privacidad antes de ingesta. No iniciar DEV-005.
