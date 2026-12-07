# DEV-001A — Registro de entrega recuperada y validación por dirección
Fecha: 2026-12-07. Registro elaborado por coordinación a partir de los mensajes visibles de Codex, archivos entregados por dirección, capturas de PowerShell y confirmación expresa de desconexión. No es una respuesta emitida por Codex ni una auditoría independiente.
Desarrollo de los nueve archivos: CODEX. Commit local y publicación: dirección, con instrucciones de coordinación. Candidato c5415468c31d2db25ea3d9a8338e92b250b54113, rama dev/DEV-001A-portabilidad, base f65cddf653286e8429269f358735adca599e30eb. Issue #3. Actividad 1.2 habilitante, RF/E No aplica.
## Interrupción y recuperación
Codex informó: «Voy a revisar el encargo DEV-001A y el estado de main para identificar los entregables y sus criterios de verificación.» Luego: «La PR #2 ya está integrada en main. Trabajaré sobre esa base y probaré la instalación en Windows x64 desde directorios vacíos, con dos pruebas negativas: retirar un artefacto y alterar otro. El diagnóstico del laboratorio queda separado de esta prueba local.» La sesión fue interrumpida por límite de uso tras editar nueve archivos. No hubo respuesta final de desarrollo, commit ni PR en esa sesión. Dirección recuperó los nueve archivos locales y los registró en Git siguiendo instrucciones de coordinación, sin regenerar código. No se atribuyen pruebas ni informes adicionales a Codex.
## Entregables
- scripts/diagnostico.py: diagnóstico local y separación de JSON público y privado.
- scripts/distribuciones.json, scripts/entorno.ps1, scripts/preparar_bundle.py: distribuciones fijadas, instalación online/offline y paquete transferible con manifiesto.
- tests/test_portabilidad.py: siete casos añadidos, incluyendo cuatro negativos reales del instalador Windows (ausencia, corrupción, manifiesto alterado y archivo ajeno, antes de extraer).
- scripts/check_documentation.py: asignación DEV-001A/CODEX conservando DEV-001.
- .github/workflows/ci.yml: elimina guardia particular de PR #2, conserva checkout exacto, entorno limpio, versiones fijadas, pruebas e integridad.
- README.md y docs/portabilidad.md: guía de instalación y traslado.
Comparación directa en GitHub contra base: solo estos nueve archivos, 860 inserciones y 22 eliminaciones; no cambia pyproject.toml, uv.lock ni el paquete.
## Evidencia de ejecución por dirección
| Comprobación | Resultado observado |
|---|---|
| Control integrado en entorno preexistente | Ruff conforme; 54 passed in 3.06s; documentación 9 archivos |
| Instalación local en destino nuevo independiente | uv 0.13.13, CPython 3.11.18, ocho paquetes; importación 0.1.0; Ruff conforme; 54 passed in 3.50s; documentación 9 archivos |
| Diagnóstico publicable | Windows, AMD64, Python 3.11.18; detalle privado no publicado |
| Commit local | c541546; estado limpio confirmado posteriormente por captura de push |
| Preparación online del bundle | SHA c5415468c31d2db25ea3d9a8338e92b250b54113; manifiesto y huella del instalador impresos |
| Restauración en nuevo destino | uv 0.13.13, Python 3.11.18; siete dependencias y paquete construidos localmente; ocho compatibles; importación 0.1.0; Ruff conforme; 54 passed in 3.51s; documentación 9 archivos |
| Aislamiento | Dirección confirmó expresamente que desconectó completamente Internet durante restauración |
| Publicación | push de rama completado; ref remoto y diff verificados por coordinación |
Huella SHA-256 manifiesto: 4429fbdb45a7659f8a3809dfd27db8a543468006dd515b17a7d178335e05c759.
Huella SHA-256 instalador: 48ee537d57caec37bee5de2bfef777e4855ceff94bd161dce4ceac316e260387.
No se publican capturas originales, rutas personales, JSON privado ni expedientes. La captura final muestra los controles satisfactorios; no muestra el valor numérico de LASTEXITCODE. La desconexión consta por declaración de dirección, no telemetría externa. Las pruebas negativas son las cuatro incluidas en pytest; no consta una segunda campaña manual con el bundle real. Coordinación no ejecutó la restauración Windows. La prueba acredita el entorno mínimo actual Windows x64, no otros sistemas, hardware del laboratorio, modelos futuros ni datos reales.
## Siguiente acción
Abrir PR hacia main, obtener CI sobre candidato y documentos de entrega, auditoría focalizada de portabilidad/seguridad/identidad del delta y resolución de AUD-05 para entorno mínimo. No repetir la prueba humana offline ni DEV-001. Obtener aprobación expresa antes de fusionar. Laboratorio se validará cuando exista diagnóstico autorizado; no afirmar compatibilidad. DEV-002 no iniciada.
