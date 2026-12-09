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
Repositorio público: solo código y artefactos expresamente aptos para publicación; no se generará un dataset sintético de expedientes. Cuatro expedientes existentes se utilizarán para validación funcional incremental fuera de GitHub/CI, en almacenamiento autorizado. No almacenar expedientes reales, documentos internos, secretos, datos personales o financieros, ni trazas que los contengan. Las referencias funcionales aquí son resúmenes técnicos de trabajo, no documentos oficiales ni reglas de negocio aprobadas. Véase [política de seguridad](SECURITY.md).

## Desarrollo
Python como lenguaje de referencia. La primera tarea define el entorno y pruebas iniciales. Cada cambio requiere rama, PR, pruebas, registro de interacción, revisión independiente y aprobación humana. Sin licencia de distribución elegida: no añadir una sin aprobación del propietario.

### Instalación y verificación local

Para instalar el candidato de DEV-001A en la laptop y reproducirlo sin conexión, siga la [guía de instalación, diagnóstico y bundle verificado](docs/portabilidad.md). Incluye los comandos PowerShell desde un clon limpio y la comprobación del entorno restaurado.

#### Reproducción histórica de DEV-001

La plataforma probada por desarrollo es Windows x86-64 con Git, uv 0.13.13 y CPython 3.11.18. La primera sincronización necesita acceso a las distribuciones públicas de herramientas. La entrega **histórica original** auditada tiene SHA `c2a68b9f5adf9260c0855aca7c7db0dad0e35423`. Para reproducir **el candidato de DEV-001**, copia los 40 caracteres del SHA correspondiente publicado por desarrollo en la [PR #2](https://github.com/elVladdi/duda_razonble/pull/2). Para repetir exactamente la ejecución documentada, usa el SHA de implementación identificado en el reporte de corrección. Conserva el valor elegido con tus resultados.

En PowerShell, parte de una carpeta sin un clon previo. Comprueba que el checkout corresponde al SHA elegido antes de instalar:

```powershell
$shaCandidato = Read-Host "SHA completo del entregable que se va a reproducir"
if ($shaCandidato -cnotmatch '^[0-9a-f]{40}$') { throw "Se requiere un SHA completo" }
git clone https://github.com/elVladdi/duda_razonble.git
if ($LASTEXITCODE -ne 0) { throw "Falló la clonación" }
Set-Location duda_razonble
git checkout --detach $shaCandidato
if ($LASTEXITCODE -ne 0) { throw "No se pudo fijar el commit" }
$shaInstalado = git rev-parse HEAD
if ($shaInstalado -cne $shaCandidato) { throw "El SHA del clon difiere del entregable" }
$shaInstalado
git status --short
```

Usa una caché nueva para repetir la instalación. En el clon limpio, uv crea `.venv/` e instala el paquete editable y las herramientas fijadas en `uv.lock`. Comprueba las versiones antes de continuar:

```powershell
git --version
uv --version
$env:UV_CACHE_DIR = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
uv sync --locked --python 3.11.18
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación" }
uv run --locked python --version
uv run --locked python -c "import duda_razonable; print(duda_razonable.__version__)"
uv run --locked python scripts/check.py
if ($LASTEXITCODE -ne 0) { throw "Falló una comprobación de calidad" }
git status --short
```

La importación debe imprimir `0.1.0` y `git status --short` debe quedar vacío. El comando integrado ejecuta Ruff, pytest y el verificador documental en ese orden. Devuelve el primer código distinto de cero y detiene la secuencia. Para consultar solo los diagnósticos de documentación, ejecuta `uv run --locked python scripts/check_documentation.py` desde la raíz. El verificador comprueba campos, fechas, historial y presencia de docstrings. La exactitud de sus contenidos se revisa manualmente.

### Ingesta local (candidato DEV-002/003/004)
[Protocolo de validación y comandos PowerShell](docs/ingesta-local.md). [Contratos versionados](schemas/README.md). No hay aprobación ni validación de expedientes reales todavía; no enviar datos a GitHub o a agentes.

Para el candidato corregido, use [verificación de identidad y reutilización editable/restaurada](docs/portabilidad.md#5-reutilización-y-comprobación-del-candidato-aud003-01) antes de cualquier ingesta. El bundle nuevo incluye archivos técnicos de la suite actual; un paquete 0.1.0 antiguo no acredita el SHA candidato. Ingesta real sujeta a revisión y autorización.

**Entrada directa (FUNC004-01):** `python -m duda_razonable.ingesta --documentos RUTA_ABSOLUTA --expediente CASO-005 --salida RUTA_NUEVA` (ejemplo ficticio; usar el intérprete verificado). Se mantiene `--raiz` como modo legado; los cuatro EXP son ejemplos, no límites del motor. Reutilizar el entorno editable si corresponde al SHA candidato. No reorganizar originales. Solo carpetas locales autorizadas por infraestructura y salidas externas; véase [guía de ingesta](docs/ingesta-local.md).

**Cola local (FUNC004-02).** Configure `DUDA_RAZONABLE_CONFIG` una vez y ejecute `python -m duda_razonable.ingesta` con el intérprete verificado. La [guía de operación por lotes](docs/ingesta-local.md#cola-de-copias-de-trabajo-func004-02) explica cómo depositar copias completas, consultar resultados privados y recuperar una corrida interrumpida.
