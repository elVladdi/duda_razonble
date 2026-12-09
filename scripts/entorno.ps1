# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : entorno.ps1
# COMPONENTE     : Instalación reproducible en Windows
# OBJETIVO       : Instalar y comprobar el entorno con fuentes oficiales o un bundle verificado.
#
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
#
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-09
# VERSIÓN        : 0.1.1
#
# TAREA          : DEV-005
# REQUERIMIENTOS : No aplica
# EXPERIMENTO    : No aplica
#
# ENTRADAS       : Modo, directorio de trabajo nuevo, clon o bundle y huella de confianza.
# SALIDAS        : Intérprete, venv, caché y resultados del control integrado en la consola.
# DEPENDENCIAS   : Windows x64, PowerShell 5.1 o posterior y tar.exe de Windows.
# RESTRICCIONES  : Ejecutar como proceso de usuario. Cada intento utiliza un destino vacío.
#
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CODEX     Instalación local y restauración offline con verificación previa.
# 2026-12-09  0.1.1     CHATGPT   Instalar extra lectura tanto en local como en restauración offline.
# =============================================================================
<#
.SYNOPSIS
Instala el entorno del clon (Local) o reconstruye el de una entrega (Offline).
.DESCRIPTION
Invocar con powershell -NoProfile -File scripts/entorno.ps1 -Modo Local -Destino DIR.
En Offline se requieren -Bundle DIR y -HashManifiesto SHA256, obtenido por separado.
El directorio nuevo conserva la evidencia de fallos. Devuelve 0 al pasar todos
los controles y 1 ante error. Las variables del proceso hijo no afectan al operador.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Local','Offline')][string]$Modo,
    [Parameter(Mandatory)][string]$Destino,
    [string]$Raiz,
    [string]$Bundle,
    [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$HashManifiesto
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Comprobar-Hash([string]$Ruta, [string]$Esperado) {
    # Un fallo distingue ausencia y corrupción antes de abrir un archivo transferido.
    if (!(Test-Path -LiteralPath $Ruta -PathType Leaf)) { throw "Falta el artefacto: $Ruta" }
    if ((Get-FileHash -LiteralPath $Ruta -Algorithm SHA256).Hash -ne $Esperado) {
        throw "SHA-256 incorrecto: $Ruta"
    }
}

function Ejecutar([string]$Programa, [string[]]$Argumentos) {
    # Windows PowerShell 5.1 no convierte los códigos de procesos nativos en excepciones.
    & $Programa @Argumentos
    if ($LASTEXITCODE -ne 0) { throw "Fallo de $Programa (codigo $LASTEXITCODE)" }
}

if ($env:OS -ne 'Windows_NT' -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw 'Este instalador requiere Windows x64 y PowerShell x64.'
}
$Destino = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destino)
if ((Test-Path -LiteralPath $Destino) -and
    (!(Test-Path -LiteralPath $Destino -PathType Container) -or
    (Get-ChildItem -LiteralPath $Destino -Force | Select-Object -First 1))) {
    throw 'Se requiere un destino nuevo o vacio.'
}
if ($Modo -eq 'Offline') {
    if (!$Bundle -or !$HashManifiesto) { throw 'Indique -Bundle y -HashManifiesto.' }
    $Bundle = (Resolve-Path -LiteralPath $Bundle).Path
    $rutaManifiesto = Join-Path $Bundle 'manifiesto.json'
    Comprobar-Hash $rutaManifiesto $HashManifiesto
    $m = Get-Content -Raw -Encoding UTF8 -LiteralPath $rutaManifiesto | ConvertFrom-Json
    if ($m.formato -ne 1 -or $m.plataforma -ne 'win_amd64' -or $m.abi -ne 'cp311') {
        throw 'Formato o plataforma del bundle incompatible.'
    }
    $nombres = @('manifiesto.json')
    foreach ($item in $m.artefactos) {
        if ($item.archivo -notmatch '^[a-zA-Z0-9][a-zA-Z0-9+_.-]*$' -or $item.archivo -in $nombres) {
            throw 'Nombre ambiguo en el manifiesto.'
        }
        Comprobar-Hash (Join-Path $Bundle $item.archivo) $item.sha256
        $nombres += $item.archivo
    }
    if (Get-ChildItem -LiteralPath $Bundle -Force | Where-Object { $_.Name -notin $nombres -or $_.PSIsContainer }) {
        throw 'Hay archivos ajenos al manifiesto en el bundle.'
    }
    $insumos = $Bundle
    $fuentes = Join-Path $Destino 'codigo'
} else {
    if (!$Raiz) { $Raiz = Split-Path -Parent $PSScriptRoot }
    $fuentes = (Resolve-Path -LiteralPath $Raiz).Path
    $insumos = Join-Path $Destino 'descargas'
}
[IO.Directory]::CreateDirectory($Destino) | Out-Null
if ($Modo -eq 'Offline') {
    [IO.Directory]::CreateDirectory($fuentes) | Out-Null
    Ejecutar tar.exe @('-xf', (Join-Path $Bundle 'codigo.zip'), '-C', $fuentes)
} else {
    [IO.Directory]::CreateDirectory($insumos) | Out-Null
}
$fijados = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $fuentes 'scripts/distribuciones.json') | ConvertFrom-Json
foreach ($dist in @($fijados.uv, $fijados.python)) {
    $archivo = Join-Path $insumos $dist.archivo
    if ($Modo -eq 'Local') {
        Invoke-WebRequest -UseBasicParsing -Uri $dist.origen -OutFile $archivo
    }
    Comprobar-Hash $archivo $dist.sha256
    Ejecutar tar.exe @('-xf', $archivo, '-C', $Destino)
}

# Ignorar configuraciones heredadas de otros proyectos y cualquier caché personal.
Get-ChildItem Env: | Where-Object { $_.Name -match '^(UV_|PIP_|PYTHON|VIRTUAL_ENV$|CONDA_PREFIX$)' } |
    ForEach-Object { Remove-Item -LiteralPath ('Env:' + $_.Name) }
$env:UV_CACHE_DIR = Join-Path $Destino 'cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Destino 'gestionado'
$env:UV_PROJECT_ENVIRONMENT = Join-Path $Destino 'venv'
$env:UV_PYTHON_DOWNLOADS = 'never'
$env:PYTHONUTF8 = '1'
$env:TEMP = Join-Path $Destino 'temp'
$env:TMP = $env:TEMP
[IO.Directory]::CreateDirectory($env:TEMP) | Out-Null
$uv = Join-Path $Destino 'uv.exe'
$python = Join-Path $Destino 'python/python.exe'
$venv = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts/python.exe'
Push-Location -LiteralPath $fuentes
try {
    Ejecutar $uv @('--version')
    Ejecutar $python @('--version')
    if ($Modo -eq 'Local') {
        Ejecutar $uv @('sync','--no-config','--locked','--extra','lectura','--python',$python)
    } else {
        $env:UV_OFFLINE = 'true'
        $env:UV_NO_INDEX = 'true'
        $env:PIP_NO_INDEX = '1'
        $opciones = @('--no-config','--offline','--no-python-downloads')
        $ruedas = @('--no-index','--find-links',$Bundle)
        $requisitos = Join-Path $Destino 'requisitos.txt'
        Ejecutar $uv (@('export','--locked','--extra','lectura','--no-emit-project','--format','requirements-txt','--output-file',$requisitos,'--quiet','--python',$python) + $opciones)
        Ejecutar $uv (@('venv','--python',$python,$env:UV_PROJECT_ENVIRONMENT) + $opciones)
        Ejecutar $uv (@('pip','sync','--python',$venv,'--require-hashes','--only-binary',':all:',$requisitos) + $ruedas + $opciones)
        Ejecutar $uv (@('pip','install','--python',$venv,'--no-deps','.') + $ruedas + $opciones)
        Ejecutar $uv (@('pip','check','--python',$venv) + $opciones)
    }
    Ejecutar $venv @('-c',"from importlib.metadata import version; import duda_razonable as p; print(p.__version__); assert p.__version__ == version('duda-razonable')")
    Ejecutar $venv @('scripts/check.py')
} finally {
    Pop-Location
}
