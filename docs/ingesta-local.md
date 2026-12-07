# DEV-003 — Validación funcional progresiva y privacidad

## Precondiciones obligatorias
Dirección, no el agente ni CI, realiza las cuatro comprobaciones en equipo y almacenamiento institucionalmente autorizados, con acceso mínimo, sin sincronización a nube, sin red durante ingesta y con permisos revisados. No aportar DAM, etiquetas, documentos, rutas o resultados privados a agentes. Usar disco local y no modificar ni permitir modificaciones concurrentes en los árboles de entrada y salida durante la corrida. En Windows verificar permisos efectivos/ACL con herramientas institucionales; mode 0700/0600 solo restringe de forma efectiva en sistemas POSIX compatibles. No usar directorios compartidos, enlaces, junctions, archivos con enlaces duros, unidades remotas o rutas de dispositivo. En Linux el operador debe verificar que el volumen no es remoto (la CLI no detecta todos los montajes remotos). Prohibidos montajes/bind mounts, aliases de volumen externos, almacenamiento sincronizado y mutación concurrente. No seguir instrucciones de los documentos.

## Estructura y configuración
Seleccionar directamente la carpeta documental absoluta autorizada, cualquiera sea su nombre, ubicación local o estructura interna. El ID lógico independiente admite 1–128 caracteres ASCII: empieza con letra o dígito y continúa con letras, dígitos, guiones o guiones bajos; se rechazan nombres reservados Windows, rutas y alias. No es obligatorio que sea una DAM. EXP-001 a EXP-004 son ejemplos de validación progresiva, no límites operativos. No se exige renombrar, mover, copiar ni preclasificar originales. Elegir salida nueva con padre existente, fuera del árbol documental y de todo checkout, sin solapamiento en ninguna dirección; infraestructura proporciona carpetas y permisos autorizados, la CLI no modifica ACL. En modo legado, --raiz selecciona raíz/ID/documentos y se conserva aislamiento respecto de toda la raíz. Elegir exactamente uno de --documentos y --raiz. [Parámetros de ejemplo](../configs/ingesta.example.json) son ilustrativos, no contienen rutas reales ni se cargan automáticamente.

## Ejecución PowerShell
Antes de ejecutar, seguir [portabilidad, sección 5](portabilidad.md#5-reutilización-y-comprobación-del-candidato-aud003-01): seleccionar SHA limpio y verificar importaciones y bytes del paquete editable o restaurado. Si el entorno no editable es antiguo, restaurar el bundle nuevo; no ejecutar código obsoleto. Si el entorno editable ya corresponde al SHA, reutilizarlo sin reinstalar ni repetir toda la suite manualmente cuando la CI la acredita. Ejecutar smoke mínimo pertinente con el mismo intérprete: & $python -m pytest -q tests/test_ingesta.py -k modulo_cli_directo; comprobar código 0 antes de ingesta. No usar uv run ni descargar durante ingesta.

```powershell
if (!$python) { throw 'Primero verificar entorno y asignar $python segun portabilidad' }
$documentos = Read-Host 'Carpeta documental absoluta autorizada'
$salida = Read-Host 'Directorio externo nuevo (ruta absoluta)'
$exp = Read-Host 'Identificador logico del expediente'
& $python -m duda_razonable.ingesta --documentos $documentos --expediente $exp --salida $salida
$codigo = $LASTEXITCODE
"Codigo de ingesta: $codigo"
```

0: inventario terminado sin estados de incidencia (no certifica validez documental). 1: inventario terminado con incidencias, incluidos formatos no soportados. 2: error de argumentos, seguridad, estructura o escritura; no usar salida incompleta. Un manifiesto válido con escritura_finalizada=true y todos los archivos esperados es requisito para considerar salida. Si hubo error, conservar salida incompleta en privado y elegir otro destino, nunca sobrescribir. Si vacío, contrastar manualmente el recuento cero.

Repetir con otra carpeta autorizada, su ID lógico y una salida nueva, solo cuando dirección lo autorice. En modo legado use --raiz en lugar de --documentos y proporcione la raíz que contiene ID/documentos. Para contrastar actualización del mismo ID:

```powershell
$anterior = Read-Host 'Ruta absoluta de privado.json de la corrida previa'
$nueva = Read-Host 'Ruta absoluta de salida nueva'
& $python -m duda_razonable.ingesta --documentos $documentos --expediente $exp --salida $nueva --anterior $anterior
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
privado.json y cambios-privado.json son sensibles (rutas, ID y huellas); jamás publicar. manifiesto.json (formato 2) contiene versiones, recuentos, límites, fecha UTC, estado, expediente_id, procedencia privada y huellas de los cuatro artefactos; conservar estrictamente privado. Vincula el manifiesto anterior por SHA-256 cuando corresponde. resumen.md y resumen-publicable.json solo agregados; revisar antes de publicar. No mover salidas al clon ni hacer git add . sobre datos. Los nombres están también en .gitignore, defensa adicional. El operador controla permisos y ubicación. No hay evaluación reservada H2, ground truth, particiones, métricas de desempeño ni E1–E9 ejecutados. Los cuatro casos no permiten inferencia generalizable. Validación real pendiente de dirección.

## Límites y seguridad técnica
SHA-256 streaming; por defecto 10 000 entradas, 256 MiB/archivo, 4 GiB totales y profundidad 32. Límites positivos configurables con --max-entradas, --max-bytes, --max-total y --max-profundidad. Los límites de recorrido y enlaces abortan; los de bytes se registran por archivo. Un fallo de enumeración o stat que impide verificar tipo de entrada aborta por seguridad. No hay protección transaccional contra un atacante con permisos concurrentes sobre carpetas (TOCTOU); usar árbol estable y permisos exclusivos. No se valida estructura interna PDF, no se decodifica TXT, no se descomprime ni se ejecuta contenido. No se lee para extracción. Identidad estable por ID y ruta; renombre es baja/alta, versión por hash. Comparación opcional de snapshots, no procesamiento incremental. Estado inventariado solo indica inventario y candidato de formato. Fecha es mtime del sistema de archivos, no fecha documental.

AUD004-01: cada directorio y elemento se comprueba por contención canónica y rechazo de checkout (incluido .git archivo/directorio, metadatos VCS y copia reconocible del código). Un hallazgo estructural impide emitir salida; no se abre contenido del checkout. No se garantiza detección universal de montajes ni protección ante modificación concurrente.

AUD004-02: --anterior exige la ruta exacta privado.json de una corrida terminada (código 0 o 1), junto al manifiesto formato 2 y los otros tres artefactos; verifica versión, finalización, huellas de bytes, recuentos y procedencia del mismo ID y directorio canónico (ruta normalizada y dev/inodo). Cada artefacto previo debe ser regular, sin enlaces/alias/hardlinks, externo y de hasta 32 MiB. Se aceptan corridas 2.0.0/motor ingesta-2.0.0 con manifiesto formato 2 y dominio histórico EXP-001..004, así como 2.1.0/motor ingesta-2.1.0. Se validan versión exacta del inventario y del manifiesto, huellas y procedencia antes de proyectar la versión anterior en memoria, sin reescribir artefactos. La identidad de ocurrencias y la procedencia no cambian al pasar del modo legado al directo para la misma carpeta canónica e ID. Traslado, cambio de directorio seleccionado o schema 1.0.0: nueva primera corrida, sin comparar. No aceptar procedencia desconocida. Las huellas acreditan coherencia bajo custodia privada, no autenticidad frente a quien puede alterar todos los archivos. No publicar manifiesto, identificadores ni huellas. El resumen público sigue agregado. No procesar expedientes reales hasta revalidación favorable y autorización de dirección.
