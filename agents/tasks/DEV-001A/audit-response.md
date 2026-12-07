# DEV-001A — Respuesta de auditoría focalizada 01

Fecha: 2026-12-07. Auditor independiente: ChatGPT/GPT-6.2 (no Claude). Actividad 1.2 habilitante; RF/E No aplica.

## Asignación recibida

> Asume el rol de auditor independiente del proyecto Evaluación Documental en Duda Razonable.
>
> Repositorio: https://github.com/elVladdi/duda_razonble.git
>
> Rama: dev/DEV-001A-portabilidad
>
> Ejecuta las instrucciones contenidas en:
>
> agents/tasks/DEV-001A/audit-prompt.md
>
> Realiza una auditoría focalizada. No repitas las pruebas previamente acreditadas ni las auditorías de DEV-001.
>
> No fusiones la PR #4 ni inicies DEV-002.

## Resultado

**Requiere corrección.** Candidato c5415468c31d2db25ea3d9a8338e92b250b54113; head de coordinación/CI 8bdbe8b91d913232de79980cde77958ec85ccbed. Se verificó el delta de nueve archivos autorizados, identidad de código entre candidato y head, lock/TOML y paquete intactos. Se revisaron diagnóstico, privacidad, preparación y restauración del bundle, hashes, orígenes, licencias, documentación y CI. Las huellas oficiales de uv y Python coinciden con las fijadas. No se recalcularon hashes de binarios del bundle real ni se pudo cotejar de manera independiente el registro JSON de PyPI del backend.

La evidencia de dirección acredita instalación local y restauración offline en Windows x64, 54 pruebas y nueve archivos documentados, con desconexión total declarada; no es ejecución del auditor. El [run 47869807684 / job 146805906508](https://github.com/elVladdi/duda_razonble/actions/runs/47869807684/job/146805906508) concluyó failure. Instalación locked, versiones, importación 0.1.0 y Ruff conformes. Pytest: **50 aprobadas, 4 fallidas**; las cuatro negativas del instalador terminan por Get-FileHash no disponible en el proceso hijo powershell.exe, sin alcanzar el rechazo específico esperado. Verificador documental no acreditado en CI; integrado y control final de hashes/Git omitidos por fallo.

**AUD1A-01 (alta, bloqueante):** resolver disponibilidad del cálculo de SHA-256 en el instalador/proceso de CI, conservar las cuatro pruebas negativas y obtener CI conforme (54 pruebas, nueve archivos, integrado e integridad final). No se ha confirmado la causa subyacente de indisponibilidad del cmdlet. Revalidar únicamente el delta; si el código offline cambia, acreditar esa modificación; si solo se corrige entorno CI con código idéntico, no repetir restauración humana. Mejora no bloqueante: reforzar exclusiones y ruta privada fuera del clon. No se detectó exposición real.

**AUD-05:** mecanismo y entorno mínimo Windows x64 validados por dirección; cierre formal pendiente de resolver AUD1A-01. Laboratorio pendiente de diagnóstico y prueba, no certificación universal. Sin pruebas adicionales ejecutadas por auditor, sin reauditoría DEV-001.

## Entrega

- [Informe audits/DEV-001A/report.md](../../../audits/DEV-001A/report.md)
- [Rama audit/DEV-001A-review-01](https://github.com/elVladdi/duda_razonble/tree/audit/DEV-001A-review-01)
- [Commit del informe 871c7ba7a5fd6bfeea590ce13fc0663a44c99af7](https://github.com/elVladdi/duda_razonble/commit/871c7ba7a5fd6bfeea590ce13fc0663a44c99af7)

Recomendación: corrección consolidada y revalidación focalizada antes de solicitar aprobación humana. No modificar código, workflow, rama dev ni main, no fusionar PR #4 ni iniciar DEV-002. Solo informe y respuesta añadidos a rama auditora; SHA final comunicado tras verificación.
