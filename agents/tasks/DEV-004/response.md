# DEV-004 — Respuesta de desarrollo: ingesta documental local

Fecha: 2026-12-07. Rol: desarrollo CHATGPT (sustitución temporal autorizada).
Rama: `dev/DEV-002-004-ingesta`. PR [#6](https://github.com/elVladdi/duda_razonble/pull/6), issue #5. Candidato de código: [8a312ed756c993114058f5222a7da111226f7150](https://github.com/elVladdi/duda_razonble/commit/8a312ed756c993114058f5222a7da111226f7150). Base de asignación d972d15c7bfd8c6b70d4e035e25845c8d6bfe395, main integrado 61f45eb825716129782bf944f9e9d70da5e5abf8. No fusionar ni cerrar tarea sin auditoría y aprobación humana.

## Pruebas ejecutadas
GitHub Actions, Windows AMD64, CPython 3.11.18, uv 0.13.13, Ruff 0.17.6, pytest 9.2.0, paquete 0.1.0. [CI run 47890079606](https://github.com/elVladdi/duda_razonble/actions/runs/47890079606), job 146877638005, head exacto 8a312ed756c993114058f5222a7da111226f7150; conclusión success. Logs comprobados: instalación desde lock y versiones, Ruff All checks passed, pytest 76 passed in 4.42s, verificador 13 archivos, control integrado Ruff y 76 passed in 3.02s más 13 archivos, Git limpio y hashes pyproject.toml/uv.lock sin cambios. Sin omisiones informadas. CI anterior [47889832421](https://github.com/elVladdi/duda_razonble/actions/runs/47889832421), job 146876758651, head dfd014fac54e7de01e79492536a822073a61a42e, 73 pruebas; el candidato posterior añade tres. 54 pruebas previas conservadas; 22 nuevas. Comandos reales en CI: uv sync --locked --python 3.11.18; uv run --locked python -m ruff check .; uv run --locked python -m pytest -q; uv run --locked python scripts/check_documentation.py; uv run --locked python scripts/check.py. No se ejecutó clon local por falta de resolución DNS de github.com desde el entorno aislado; Python local 3.13.5 no es la versión fijada. No atribuir ejecución local ni validación real. No se cambió CI, pyproject ni lock.

## Privacidad y límites comunes
Revisión de los cambios destinados al árbol Git mediante conector (sin staging local disponible): 12 rutas permitidas desde asignación, código y documentación de autoría de desarrollo, sin binarios, expedientes ni credenciales en fuentes nuevas; pruebas con archivos mínimos temporales. Sin acceso a documentos reales ni datos sensibles. No se ejecutó E1–E9 ni H2, no se declaró cobertura completa de RF ni se modificó gobierno. Los resultados reales dependen de dirección. No se solicita información adicional. Las tres tareas se entregan juntas, no se aprueban ni se fusionan.

## Entregables
- src/duda_razonable/ingesta.py: interfaz AccesoDocumental, adaptador AccesoLocal, CLI por módulo; recorrido estable del expediente indicado, SHA-256 streaming, tamaño, fecha mtime cuando disponible, estados y motivo, tipo candidato por firma/extension, relación duplicados conservando ocurrencias, comparación explícita de snapshots y salida local versionada. Sin copia o alteración de originales, OCR, extracción, descompresión, red ni API.
- .gitignore: privado.json, *-privado.json, manifiesto.json, resumen-publicable.json, resumen.md y directorios de artefactos locales. Defensa adicional; no se ignoran esquemas.
- tests/test_ingesta.py: 14 pruebas de inventario/orden/duplicados/originales y consola, cambios y cruce, cuatro IDs manipulados, salida insegura, symlink, junction Windows, lectura fallida, límites, hardlink, clon restaurado y CLI de módulo. CI de 76 sin omisiones.
- docs/ingesta-local.md: comandos y controles de privacidad, estado parcial, límites e instrucciones para dirección. Configuración CLI externa con raíz, ID y salida nueva.

## Criterios y cobertura RF
RF-01 parcial: acceso documental local y CLI, sin API remota; RF-02–05 parcial: metadatos, estados, SHA-256, identidad, aislamiento y trazabilidad del inventario, sin orquestación/servicios futuros. RF-06 parcial: inventario de candidatos PDF/TXT, no lectura de contenido, validación estructural ni OCR. RF-42/51 parcial: comparación de snapshots por ID/ruta/hash, no actualización incremental de pipeline; renombre se trata como baja/alta. RF-46: controles preventivos desde ingesta (no ejecución de contenido ni fuga en consola), no cobertura de pruebas de inyección futura. E1/E9 no ejecutados.
No soportados y firma inválida se registran con huella; lectura fallida, tamaño excedido o cambio durante lectura con motivo y sin huella. Fallo estructural de seguridad, enumeración o stat no verificable aborta, no se publica un inventario aparentemente completo. CLI 0 completo sin incidencias, 1 parcial, 2 error. Manifiesto final acredita escrituras completadas. Las rutas y huellas se guardan solo en salidas privadas externas. Resumen y consola agregados, revisar riesgo de reidentificación antes de compartir.

## Limitaciones y decisiones
No se valida PDF más allá de firma inicial ni TXT más allá de candidato de extensión; no se afirma que sean documentos válidos. Fecha mtime no equivale a fecha documental. Límites configurables: 10 000 entradas, 256 MiB/archivo, 4 GiB total y profundidad 32 por defecto. No se pretende protección transaccional ante mutación concurrente hostil (TOCTOU); directorios estables, almacenamiento local y permisos exclusivos son precondiciones. ACL Windows no se garantizan por mode=0700/0600; verificar institucionalmente. CLI rechaza unidades remotas Windows; en Linux operador verifica montajes locales. No garantiza atomicidad de múltiples archivos; si error de escritura, no usar salida incompleta ni sobrescribir, elegir nuevo destino. No se certifican formatos, autorizaciones ni expedientes reales. Prueba independiente y primer EXP-001 por dirección pendientes. Sin DEV-005.

## Comando de validación (solo dirección, entorno autorizado)
Ver docs/ingesta-local.md; en PowerShell elegir rutas absolutas externas y Python ya instalado:
```powershell
$python = Read-Host 'Ruta absoluta al python.exe verificado'
$raiz = Read-Host 'Raiz externa autorizada'
$salida = Read-Host 'Salida externa nueva'
& $python -m duda_razonable.ingesta --raiz $raiz --expediente EXP-001 --salida $salida
$LASTEXITCODE
```
