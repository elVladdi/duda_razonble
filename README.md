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

### Instalación y verificación local

Desde la raíz de un clon de esta revisión, con Git y `uv` 0.13.13 en el PATH, ejecuta los siguientes comandos en PowerShell o en una terminal POSIX. Durante la revisión de DEV-001 puedes obtener el clon con `git clone --branch dev/DEV-001-bootstrap https://github.com/elVladdi/duda_razonble.git` y entrar con `cd duda_razonble`.

```sh
uv sync --locked --python 3.11.18
uv run --locked python -c "import duda_razonable; print(duda_razonable.__version__)"
uv run --locked python scripts/check.py
```

`uv sync` obtiene CPython 3.11.18 si hace falta, crea `.venv/` e instala el paquete editable y las dependencias de desarrollo fijadas en `uv.lock`. La primera instalación requiere acceso a las distribuciones de herramientas. La importación debe imprimir `0.1.0`. El último comando ejecuta Ruff y luego pytest, y devuelve el código de la primera comprobación que falle. No hace falta activar el entorno.
