# Evaluación documental en Duda Razonable — IA

Proyecto experimental de asistencia a la evaluación documental. El objetivo es extraer y contrastar evidencia comercial y financiera, generar hallazgos auditables y facilitar la revisión humana. El especialista conserva la decisión final.

**Estado:** inicialización de gobernanza; sin motor implementado ni modelos seleccionados.

## Empezar
- [Instrucciones obligatorias](AGENTS.md)
- [Hoja de ruta](ROADMAP.md) · [Backlog](BACKLOG.md) · [Estado](STATUS.md)
- [Protocolo de trabajo](PROTOCOL.md) · [Trazabilidad](TRACEABILITY.md) · [Decisiones](DECISIONS.md)
- [Primera tarea de Codex](agents/tasks/DEV-001/prompt.md)

## Alcance técnico
Ingesta → lectura por formato → clasificación/segmentación → extracción estructurada → validación → M1 sustento documental, M2 conciliación de pagos, M3 visualización, M4 indicios de ajustes → consolidación → revisión humana. RAG compartido para M1 y M4; M2 y M3 no requieren generación de texto. No automatizar la decisión aduanera ni priorizar casos por riesgo. La integración institucional se aborda después del experimento y el piloto.

## Seguridad
Repositorio público: solo código y artefactos expresamente aptos para publicación; datos exclusivamente sintéticos. No almacenar expedientes reales, documentos internos, secretos, datos personales o financieros, ni trazas que los contengan. Las referencias funcionales aquí son resúmenes técnicos de trabajo, no documentos oficiales ni reglas de negocio aprobadas. Véase [política de seguridad](SECURITY.md).

## Desarrollo
Python como lenguaje de referencia. La primera tarea define el entorno y pruebas iniciales. Cada cambio requiere rama, PR, pruebas, registro de interacción, revisión independiente y aprobación humana. Sin licencia de distribución elegida: no añadir una sin aprobación del propietario.
