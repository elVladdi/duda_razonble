# DEV-001 — Inicialización del entorno de desarrollo
Rol: agente de desarrollo (Codex). Proyecto: elVladdi/duda_razonble.
Estado: lista para asignación. Alcance habilitante de actividad 1.2; no implementa RF ni selecciona modelos.

## Lectura obligatoria
AGENTS.md, PROTOCOL.md, SECURITY.md, ROADMAP.md, BACKLOG.md, TRACEABILITY.md, STATUS.md, DECISIONS.md y agents/roles/developer.md. Confirmar rama main y revisar estado de Git. Crear rama dev/DEV-001-bootstrap desde main (si existe, inspeccionarla y continuar sin sobrescribir).

## Objetivo y entregables
1. Proponer y justificar versión de Python (3.11 como referencia inicial; documentar compatibilidad o bloqueo).
2. Crear pyproject.toml con src-layout, dependencias mínimas de desarrollo y configuración de pytest/ruff; paquete importable src/duda_razonable/ con __init__.py y versión inicial. No implementar lógica de negocio.
3. Crear prueba smoke de importación y versión en tests/; documentar comandos de instalación y ejecución desde un clon limpio, con entorno virtual. Registrar método de fijación/reproducción de dependencias de desarrollo (lock o archivo de restricciones, sin inventar resolución).
4. Añadir un comando local de verificación de calidad o script sencillo; proponer CI en el reporte o implementarla solo si permisos y configuración lo permiten, sin secretos ni servicios externos. No descargar modelos.
5. Revisar .gitignore y confirmar que no se rastrean datos reales, secretos o artefactos locales.
6. Ejecutar pruebas y lint, y registrar versión de Python, comandos y resultados reales. Si algo no puede ejecutarse, indicar motivo; no marcar aprobado.
7. Escribir agents/tasks/DEV-001/response.md con resumen completo del trabajo, archivos, pruebas, decisiones propuestas, limitaciones y ruta de evidencia. Registrar las iteraciones siguientes con la nomenclatura del protocolo.

## Rutas permitidas
pyproject.toml, src/duda_razonable/, tests/, scripts/, requirements/ o lockfile equivalente, README.md (solo instrucciones de instalación), .gitignore (si hace falta), .github/workflows/ (CI opcional), agents/tasks/DEV-001/. No modificar otros documentos de gobierno ni implementar DEV-002 o posteriores.

## Criterios de aceptación
- Instalación e importación reproducibles documentadas; smoke test y lint pasan o bloqueo explícito.
- Dependencias mínimas, versiones justificadas; no servicios, OCR, LLM, RAG ni reglas de negocio definitivas.
- No datos reales, secretos ni archivos internos. Diff limitado a alcance.
- Commit con ID de tarea y PR hacia main con pruebas y riesgos. No fusionar. Si no puedes abrir PR o hacer push, informar exactamente qué quedó local y qué falta.
- No declarar el motor listo ni RF implementados. Esperar revisión independiente y aprobación humana para cerrar.

## Respuesta en chat
Indica ruta del reporte, rama, SHA, URL del PR (si existe), pruebas ejecutadas y bloqueos. Deja el detalle en el repositorio, no avances a otra tarea.
