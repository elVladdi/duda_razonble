# Instalar y trasladar el entorno mínimo

Esta entrega instala el paquete `duda-razonable` 0.1.0 y sus herramientas de desarrollo. En Windows x64 se necesita PowerShell de 64 bits, `tar.exe` y permiso de escritura en una carpeta del operador. Para obtener el clon y preparar el bundle se necesita Git. El destino offline solo necesita PowerShell y tar. Cada intento usa un destino vacío. Use rutas cortas, obligatoriamente fuera del clon para bundle, entorno restaurado y diagnósticos. Elija una ubicación privada con permisos de usuario para diagnósticos y cachés.

## 1. Obtener el candidato en la laptop

Desde una carpeta de trabajo elegida por dirección, en PowerShell, copie el SHA completo de la PR o del reporte. Tras la integración también podrá usar el SHA aprobado de `main`.

```powershell
$ErrorActionPreference = 'Stop'
$trabajo = (Get-Location).Path
$raiz = Join-Path $trabajo 'duda_razonble'
$local = Join-Path $trabajo 'entorno-local'
$bundle = Join-Path $trabajo 'bundle-win64'
$offline = Join-Path $trabajo 'entorno-offline'
$sha = Read-Host 'SHA del candidato (40 caracteres)'
if ($sha -cnotmatch '^[0-9a-f]{40}$') { throw 'SHA incompleto' }
git clone https://github.com/elVladdi/duda_razonble.git $raiz
if ($LASTEXITCODE) { throw 'Fallo al clonar' }
git -C $raiz checkout --detach $sha
if ($LASTEXITCODE -or (git -C $raiz rev-parse HEAD) -cne $sha) { throw 'Checkout incorrecto' }
Set-Location -LiteralPath $raiz
```

## 2. Diagnosticar e instalar

Si ya dispone de Python 3.11 puede ejecutar el diagnóstico antes de instalar. La raíz designa el volumen que se quiere consultar. El script consulta el sistema y versiones de herramientas, sin abrir archivos de la raíz ni probar conexiones. En Windows consulta CIM y, cuando está disponible, `nvidia-smi`. RAM y disco se expresan en bytes y la VRAM en MiB. Un campo desconocido requiere comprobación local. Los indicadores de acceso representan observaciones del proceso, y la autorización institucional se declara por separado.

```powershell
powershell.exe -NoProfile -File .\scripts\entorno.ps1 -Modo Local -Raiz $raiz -Destino $local
if ($LASTEXITCODE) { throw 'Instalacion local incompleta' }
$python = Join-Path $local 'venv/Scripts/python.exe'
& $python scripts/diagnostico.py --raiz $trabajo --salida (Join-Path $trabajo 'diagnostico-laptop')
if ($LASTEXITCODE) { throw 'Diagnostico incompleto' }
& $python scripts/check.py
if ($LASTEXITCODE) { throw 'Control incompleto' }
```

El instalador descarga el ZIP oficial de uv 0.13.13 y el CPython 3.11.18 distribuido por Astral, verifica SHA-256 antes de extraerlos y ejecuta `uv sync --locked` con ese intérprete, una caché nueva y un venv local. Las versiones, orígenes, licencias y huellas fijadas se documentan en [distribuciones.json](../scripts/distribuciones.json). Se contrastan con el [checksum de uv](https://github.com/astral-sh/uv/releases/download/0.13.13/uv-x86_64-pc-windows-msvc.zip.sha256), las [sumas de CPython](https://github.com/astral-sh/python-build-standalone/releases/download/20261201/SHA256SUMS) y la [publicación de uv_build](https://pypi.org/pypi/uv_build/0.13.13/json).

La consola debe mostrar `0.1.0`, `All checks passed!`, el resumen de pytest y el total del control documental, con salida 0. El diagnóstico genera `publicable.json` (sistema, arquitectura y versión de Python) y `privado.json` (hardware, herramientas, disco, ruta y restricciones). Conserve el detalle en el equipo. Las opciones `--red permitida|restringida|desconocido` y `--permisos autorizados|restringidos|desconocido` recogen lo que declare el operador. Por defecto ambas quedan desconocidas.

## 3. Preparar con Internet y transferir

```powershell
& $python scripts/preparar_bundle.py --raiz $raiz --bundle $bundle
if ($LASTEXITCODE) { throw 'Preparacion incompleta' }
```

El directorio se publica al terminar. Contiene uv, la distribución de Python, el wheel de `uv_build`, wheels compatibles seleccionados de `uv.lock`, código y controles archivados por SHA, el instalador, esta guía y `manifiesto.json`. Cada artefacto tiene versión, origen, licencia y SHA-256. El manifiesto identifica Windows x86-64 y ABI cp311. Conserve el commit y las dos huellas impresas para contrastarlos en el destino mediante un canal de confianza independiente del medio de transferencia. Copie el directorio completo por el medio autorizado.

## 4. Restaurar en Windows x64 sin Internet

En el destino abra PowerShell de 64 bits. Elija dos rutas independientes y un destino nuevo. Para acreditar aislamiento físico, el operador puede hacer esta prueba en un equipo autorizado desconectado o una máquina virtual sin adaptador. Las banderas del instalador por sí solas acreditan el modo del gestor.

```powershell
$bundle = Read-Host 'Ruta del bundle recibido'
$offline = Read-Host 'Ruta de instalacion nueva'
$hashManifiesto = Read-Host 'SHA-256 de manifiesto.json por el canal de confianza'
$hashInstalador = Read-Host 'SHA-256 de entorno.ps1 por el canal de confianza'
$instalador = Join-Path $bundle 'entorno.ps1'
if ((Get-FileHash -LiteralPath $instalador -Algorithm SHA256).Hash -ne $hashInstalador) { throw 'Instalador incorrecto' }
powershell.exe -NoProfile -File $instalador -Modo Offline -Bundle $bundle -Destino $offline -HashManifiesto $hashManifiesto
if ($LASTEXITCODE) { throw 'Restauracion incompleta' }
Set-Location -LiteralPath (Join-Path $offline 'codigo')
& (Join-Path $offline 'venv/Scripts/python.exe') scripts/check.py
if ($LASTEXITCODE) { throw 'Control incompleto' }
```

Primero se comprueba el manifiesto y cada archivo. Un artefacto ausente o distinto detiene el proceso antes de crear el destino. Se exportan los requisitos con hashes desde el lock, se sincronizan los wheels locales con `--require-hashes --no-index`, se construye el proyecto con el backend local y se comprueba el venv. Todos los comandos uv offline prohíben descargas de Python y usan una caché inicialmente vacía. El control integrado y la importación deben dar el mismo resultado que en la laptop. Ante un fallo, conserve el mensaje, reponga los archivos desde el origen verificado y reintente en otro destino vacío.

## Laboratorio y ampliaciones

En un equipo autorizado, registre sistema, arquitectura, Python/ABI, capacidad de disco, RAM, GPU/VRAM/controlador, restricciones de ejecución, acceso al medio y permisos institucionales. En Linux con Python 3.11, el diagnóstico previsto es `python3 -B scripts/diagnostico.py --raiz . --salida ../diagnostico-lab`; su ejecución en Linux queda pendiente de prueba. El bundle de esta entrega corresponde exclusivamente a Windows x64. Para otra plataforma habrá que fijar distribuciones y wheels compatibles, cotejar origen, licencia y hashes y repetir la restauración en esa plataforma. Las dependencias o modelos futuros se incorporarán en su tarea de selección con versión, licencia, huella y prueba de transferencia. La validación de dirección en la laptop precede al cierre.


## 5. Reutilización y comprobación del candidato (AUD003-01)

Antes de ingesta, seleccionar SHA aprobado por dirección. La versión de distribución 0.1.0 no identifica el código. El archive incorpora por lista positiva archivos exactos del commit (incluye esquemas, configs y guía de ingesta); no exporta datos, resultados, archivos privados ni .git. La preparación es online; la restauración usa flags offline/no-index/no-python-downloads y caché nueva. CI no acredita desconexión física. Mantener el equipo de ingesta desconectado según autorización.

**A. Entorno editable existente.** Desde el checkout limpio del SHA elegido (obtenerlo antes de desconectar). Usar intérprete absoluto del venv editable que apunta a ese checkout:

```powershell
$sha = Read-Host 'SHA aprobado'
$python = Read-Host 'Python absoluto del venv editable'
$raiz = (Get-Location).Path
if ((git rev-parse HEAD) -cne $sha -or (git status --porcelain)) { throw 'Checkout incorrecto' }
& $python scripts/preparar_bundle.py --raiz $raiz --verificar-instalado --sha $sha
if ($LASTEXITCODE) { throw 'Importaciones no corresponden al candidato' }
& $python scripts/check.py
if ($LASTEXITCODE) { throw 'Control integrado fallido' }
& $python -m pytest -q tests/test_ingesta.py -k modulo_cli
if ($LASTEXITCODE) { throw 'Smoke fallido' }
```

No reinstalar si coincide. Si el editable apunta a otro clon, usar el intérprete correcto o preparar un bundle nuevo conforme a B; no usar un módulo antiguo. No resolver dependencias durante ingesta.

**B. Entorno no editable/restaurado.** Un bundle DEV-001A no contiene los módulos actuales. Preferir restaurar el bundle del candidato según 3–4 en destino nuevo si el entorno no corresponde. Para reutilizar uno ya restaurado que corresponde al SHA, verificar el hash de manifiesto obtenido por canal de confianza, el archive y los bytes de fuentes y módulos instalados en site-packages:

```powershell
$sha = Read-Host 'SHA aprobado'
$bundle = Read-Host 'Bundle verificado del candidato'
$hashManifiesto = Read-Host 'SHA-256 confiable de manifiesto.json'
$offline = Read-Host 'Entorno restaurado del candidato'
$codigo = Join-Path $offline 'codigo'
$python = Join-Path $offline 'venv/Scripts/python.exe'
Set-Location -LiteralPath $codigo
& $python scripts/preparar_bundle.py --raiz $codigo --verificar-instalado --sha $sha --bundle $bundle --hash-manifiesto $hashManifiesto
if ($LASTEXITCODE) { throw 'Restaurar bundle nuevo del SHA; no usar el paquete antiguo' }
& $python scripts/check.py
if ($LASTEXITCODE) { throw 'Control integrado fallido' }
& $python -m pytest -q tests/test_ingesta.py -k modulo_cli
if ($LASTEXITCODE) { throw 'Smoke fallido' }
```

Si el bundle es antiguo o no se acredita correspondencia, no actualizar desde un checkout arbitrario: restaurar el bundle nuevo con el procedimiento 4, que instala el paquete exacto desde archive y wheels locales fijados. No se exige reinstalar un entorno ya verificado. Verificar hash del instalador antes de ejecutarlo. Las pruebas del smoke son entradas mínimas temporales, no casos de evaluación. Tras verificar identidad usar ese mismo intérprete y directorio, sin uv run para ingesta.
