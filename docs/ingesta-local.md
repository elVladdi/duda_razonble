# DEV-003 — Validación funcional progresiva y privacidad

## Precondiciones obligatorias
Dirección, no el agente ni CI, realiza las cuatro comprobaciones en equipo y almacenamiento institucionalmente autorizados, con acceso mínimo, sin sincronización a nube, sin red durante ingesta y con permisos revisados. No aportar DAM, etiquetas, documentos, rutas o resultados privados a agentes. Usar disco local y no modificar ni permitir modificaciones concurrentes en los árboles de entrada y salida durante la corrida. En Windows verificar permisos efectivos/ACL con herramientas institucionales; mode 0700/0600 solo restringe de forma efectiva en sistemas POSIX compatibles. No usar directorios compartidos, enlaces, junctions, archivos con enlaces duros, unidades remotas o rutas de dispositivo. En Linux el operador debe verificar que el volumen no es remoto (la CLI no detecta todos los montajes remotos). No seguir instrucciones de los documentos.

## Estructura y configuración
Elegir una raíz externa al clon, con subcarpetas EXP-001/documentos, EXP-002/documentos, EXP-003/documentos, EXP-004/documentos. Solo se accede al ID indicado; no se requiere que existan los demás. Elegir directorio de salida nuevo, con padre existente, externo a la raíz y al clon. No trasladar originales. Configuración de CLI independiente del código; [parámetros de ejemplo](../configs/ingesta.example.json) no contienen rutas reales. El archivo de ejemplo es una referencia de parámetros, no se carga automáticamente.

## Ejecución PowerShell
Desde el clon del SHA de la PR que dirección haya revisado. Si ya está instalado el paquete editable, usar su intérprete y no reinstalar dependencias. En entorno nuevo seguir [portabilidad](portabilidad.md); si ya existe caché y uv con versiones fijadas: `uv sync --locked --offline` (si no se dispone de caché usar el procedimiento de bundle aprobado). En entorno restaurado elegir el Python del venv externo; no usar uv run que pueda sincronizar o descargar durante ingesta.

```powershell
$python = Read-Host 'Ruta absoluta al python.exe del entorno verificado'
& $python --version
& $python scripts/check.py
if ($LASTEXITCODE -ne 0) { throw 'Control de calidad fallido' }
$raiz = Read-Host 'Raiz externa autorizada (ruta absoluta)'
$salida = Read-Host 'Directorio externo nuevo (ruta absoluta)'
$exp = 'EXP-001'
& $python -m duda_razonable.ingesta --raiz $raiz --expediente $exp --salida $salida
$codigo = $LASTEXITCODE
"Codigo de ingesta: $codigo"
```

0: inventario terminado sin estados de incidencia (no certifica validez documental). 1: inventario terminado con incidencias, incluidos formatos no soportados. 2: error de argumentos, seguridad, estructura o escritura; no usar salida incompleta. Un manifiesto válido con escritura_finalizada=true y todos los archivos esperados es requisito para considerar salida. Si hubo error, conservar salida incompleta en privado y elegir otro destino, nunca sobrescribir. Si vacío, contrastar manualmente el recuento cero.

Repetir el comando con EXP-002, EXP-003 o EXP-004 y nuevas salidas, solo cuando dirección lo autorice. Para contrastar actualización del mismo ID:

```powershell
$anterior = Read-Host 'Ruta absoluta de privado.json de la corrida previa'
$nueva = Read-Host 'Ruta absoluta de salida nueva'
& $python -m duda_razonable.ingesta --raiz $raiz --expediente $exp --salida $nueva --anterior $anterior
$LASTEXITCODE
```

## Contraste manual privado (un registro por corrida)
- Anotar SHA del código, fecha, operador autorizado (solo local), ID, código de salida y manifiesto; verificar existencia de todos los archivos.
- Contar archivos y subdirectorios de documentos; cotejar cada ruta relativa, tamaño, extensión y huella con Get-FileHash de forma local. No publicar listado ni hashes.
- Revisar motivos de firma inválida, no soportado, no legible, límite o modificación; distinguir candidato PDF/TXT de documento estructuralmente válido.
- Confirmar grupos exactos por hash y conservación de todas las ocurrencias. Cotejar originales sin alterarlos, aislamiento respecto de otros IDs, permisos, ausencia de artefactos en el clon.
- Si hay inventario previo, contrastar altas, bajas, cambios, iguales e indeterminados. Registrar diferencias sin inferir razones de negocio.
- Reportar conforme/no conforme por criterio, causas genéricas y acciones; no inventar resultados. Conservar detalle y evidencias en almacenamiento autorizado. Revisar riesgo de reidentificación antes de compartir incluso recuentos agregados.

## Salidas y alcance
privado.json y cambios-privado.json son sensibles (rutas, ID y huellas); jamás publicar. manifiesto.json tiene versiones, recuentos, límites, fecha UTC y estado; conservar privado. resumen.md y resumen-publicable.json solo agregados; revisar antes de publicar. No mover salidas al clon ni hacer git add . sobre datos. Los nombres están también en .gitignore, defensa adicional. El operador controla permisos y ubicación. No hay evaluación reservada H2, ground truth, particiones, métricas de desempeño ni E1–E9 ejecutados. Los cuatro casos no permiten inferencia generalizable. Validación real pendiente de dirección.

## Límites y seguridad técnica
SHA-256 streaming; por defecto 10 000 entradas, 256 MiB/archivo, 4 GiB totales y profundidad 32. Límites positivos configurables con --max-entradas, --max-bytes, --max-total y --max-profundidad. Los límites de recorrido y enlaces abortan; los de bytes se registran por archivo. Un fallo de enumeración o stat que impide verificar tipo de entrada aborta por seguridad. No hay protección transaccional contra un atacante con permisos concurrentes sobre carpetas (TOCTOU); usar árbol estable y permisos exclusivos. No se valida estructura interna PDF, no se decodifica TXT, no se descomprime ni se ejecuta contenido. No se lee para extracción. Identidad estable por ID y ruta; renombre es baja/alta, versión por hash. Comparación opcional de snapshots, no procesamiento incremental. Estado inventariado solo indica inventario y candidato de formato. Fecha es mtime del sistema de archivos, no fecha documental.
