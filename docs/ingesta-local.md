# DEV-003 — Validación funcional progresiva y privacidad

## Precondiciones obligatorias
Dirección, no el agente ni CI, realiza las cuatro comprobaciones en equipo y almacenamiento institucionalmente autorizados, con acceso mínimo, sin sincronización a nube, sin red durante ingesta y con permisos revisados. No aportar DAM, etiquetas, documentos, rutas o resultados privados a agentes. Usar disco local y no modificar ni permitir modificaciones concurrentes en los árboles de entrada y salida durante la corrida. En Windows verificar permisos efectivos/ACL con herramientas institucionales; mode 0700/0600 solo restringe de forma efectiva en sistemas POSIX compatibles. No usar directorios compartidos, enlaces, junctions, archivos con enlaces duros, unidades remotas o rutas de dispositivo. En Linux el operador debe verificar que el volumen no es remoto (la CLI no detecta todos los montajes remotos). Prohibidos montajes/bind mounts, aliases de volumen externos, almacenamiento sincronizado y mutación concurrente. No seguir instrucciones de los documentos.

## Cola de copias de trabajo (FUNC004-02)

Una vez autorizada la validación, prepare una raíz de cola privada y una base privada de resultados en almacenamiento local. Use ubicaciones disjuntas, externas al checkout y a las fuentes maestras. La persona responsable verifica permisos, ausencia de sincronización, montajes externos y escritores concurrentes. Solo el trabajador debe modificar los casos publicados y sus destinos. El modo manual descrito más abajo sigue disponible para consultar carpetas en su ubicación original.

**Una sola vez por equipo**, partiendo de dos directorios vacíos autorizados ya creados, ejecute en PowerShell:

```powershell
$cola = Read-Host 'Raíz absoluta de la cola de copias'
$resultados = Read-Host 'Base absoluta de resultados privados'
foreach ($estado in 'Pendientes','Procesados','Errores') {
    New-Item -ItemType Directory -Path (Join-Path $cola $estado) -ErrorAction Stop
}
$config = Join-Path $resultados 'config.json'
if (Test-Path -LiteralPath $config) { throw 'La configuración ya existe' }
@{entrada=$cola; resultados=$resultados} | ConvertTo-Json | Out-File -LiteralPath $config -Encoding utf8 -NoClobber
[Environment]::SetEnvironmentVariable('DUDA_RAZONABLE_CONFIG',$config,'User')
$env:DUDA_RAZONABLE_CONFIG = $config
```

El [ejemplo de configuración](../configs/cola.example.json) muestra las dos claves obligatorias. El JSON privado admite UTF-8 con o sin BOM, hasta 64 KiB y los cuatro límites enteros positivos del modo manual (`max_entradas`, `max_bytes`, `max_total`, `max_profundidad`). Guárdelo fuera del árbol de cola y de todo checkout.

**En cada lote**, con el intérprete del candidato ya verificado:

```powershell
& $python -m duda_razonable.ingesta
$LASTEXITCODE
```

`--lote` hace explícita la misma operación. `--config RUTA_ABSOLUTA` tiene prioridad sobre la variable del equipo. Para seleccionar solo un hijo use `--expediente "Nombre de carpeta"` (nombre literal, con comillas si contiene espacios). La entrada manual explícita ignora la variable permanente. Para depositar un caso, prepare una **copia completa** fuera de Pendientes en el mismo volumen y publíquela mediante renombre exclusivo a `Pendientes/NOMBRE`. Se admiten nombres seguros de carpeta, incluidos espacios interiores, tildes, puntos interiores y nombres largos. El motor conserva un ID lógico válido si el nombre cumple el contrato, salvo el espacio reservado `CARPETA-` seguido de 64 dígitos hexadecimales; en otros casos deriva ese prefijo con SHA-256 de los bytes UTF-8 del nombre exacto, sin normalización. La huella no anonimiza ni autentica; los recibos privados vinculan ID y ruta original, y las corridas permanecen independientes. No renombrar manualmente. Se mantienen los rechazos de rutas, alias, dispositivos, caracteres inválidos, enlaces y repositorios. Los subdirectorios internos pueden tener cualquier estructura autorizada. El lote captura los nombres al inicio y los procesa en orden; las siguientes entregas esperan a la próxima invocación. Solo se enumera Pendientes para descubrir trabajo.

| Código de lote | Resultado |
|---|---|
| 0 | Todos completos sin incidencias o captura vacía. |
| 1 | Al menos una corrida parcial, un error aislado o una entrada que requiere intervención. |
| 2 | Fallo global de acceso, seguridad, infraestructura o recuperación. Revisar el registro privado. |

Cada carpeta UTC con sufijo único de la base de resultados corresponde a un lote. Contiene `resumen.json` con capturados, procesados 0/1, errores e intervenciones, un recibo privado por entrada completada y una subcarpeta por corrida con los cinco artefactos del motor cuando finaliza. En un lote detenido la diferencia entre capturados y contabilizados queda sin confirmar. Solo el resumen de conteos se imprime en consola. Una corrida íntegra con al menos un archivo, incluso parcial, permite trasladar la copia a Procesados. Un expediente sin archivos regulares en todo su árbol (incluidas subcarpetas vacías) va a Errores, con código individual 2, inventario vacío íntegro conservado y motivo privado `expediente_sin_documentos` en el recibo. El manifiesto certifica la finalización del inventario, no el éxito funcional del expediente. Si el contrato o la salida son inválidos y el árbol sigue siendo seguro, la copia también va a Errores, sin huella de manifiesto válida en el recibo. Una estructura insegura tiene prioridad sobre la regla de vacío. Esta regla solo aplica a cola; la CLI manual mantiene su semántica.  Una estructura insegura queda en Pendientes. Los recibos identifican privadamente el ID lógico y el destino efectivo; el traslado conserva el nombre de carpeta original y, si el destino está ocupado, utiliza el ID interno más el sufijo único de corrida sin reemplazar. Los diarios anteriores sin nombre se siguen leyendo con su ID original.

**Interrupciones.** El archivo fijo `.trabajador.lock` usa un bloqueo del sistema que se libera al cerrar el proceso. Déjelo en su sitio. El diario privado `.transaccion.json` se reemplaza atómicamente antes de inventariar y antes de renombrar. Al reiniciar se consulta solo la transacción activa. Se cotejan la procedencia original, las cuatro huellas y la identidad del árbol; tras el renombre se comprueba el destino exacto con el sello guardado. Una corrida íntegra se retoma sin repetir el inventario, incluido el rechazo de una copia vacía. Si un diario anterior ya planificó un expediente vacío como Procesados, el cambio de clasificación bloquea su recuperación para intervención; no se altera ese plan silenciosamente. Si hay dos copias, falta la salida final o cambió la identidad, la ejecución devuelve 2. Detenga los productores y el trabajador; dirección debe cotejar y preservar aparte el diario, la salida y las copias afectadas antes de retirar manualmente un diario bloqueado y autorizar un nuevo intento. Conserve los recibos y corridas previas. Para reprocesar desde Errores, entregue explícitamente una nueva copia completa a Pendientes con el nombre libre. Los expedientes vacíos que ya fueron trasladados a Procesados por versiones anteriores no se revisan automáticamente: solo dirección puede devolver esas copias a Pendientes, conservando los resultados históricos. Cada entrada inicia una primera corrida sin `--anterior`, porque la procedencia incluye la ruta física.

El traslado usa renombre sin reemplazo dentro de un volumen (Windows y Linux con `renameat2`). El sello compara nombres, identidades y metadatos observables del árbol y el manifiesto verifica los bytes de los cuatro artefactos. La exclusión de escritores externos y la entrega estable son precondiciones operativas. El diario cubre interrupciones de proceso; una pérdida física del volumen o una manipulación coordinada requieren intervención. El diagnóstico de rendimiento con 56 mil históricos no se ha ejecutado.

**Contrato para el futuro adaptador API.** El productor institucional será responsable de adquisición, completitud, deduplicación y publicación atómica de una copia estable por nombre de carpeta/ID de entrega desde preparación externa. El trabajador conserva el acceso documental local y los recibos permiten a un consumidor autorizado recoger corridas finalizadas. La ingesta opera desconectada.

## Estructura y configuración manual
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
