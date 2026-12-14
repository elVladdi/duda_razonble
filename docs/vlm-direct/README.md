# Alternativa A — VLM directo

Fecha: 2026-12-14. Rama experimental independiente de experimental/mvp.
Objetivo: evaluar un único VLM preentrenado, offline, sin OCR externo ni entrenamiento inicial. Software convencional para inventario, renderización, hashes, cobertura y aritmética; VLM para clasificación, segmentación, extracción y contrastación. DAM → factura → otros documentos comerciales. Decisión final humana.

## Documentación del cliente VLM-003

- [Arquitectura técnica y contratos (VLM-003A)](arquitectura-tecnica.md): pipeline real, llamadas, datos, depuración y evolución propuesta.
- [Guía operativa P02](p02.md): configuración F5/CLI, protocolo experimental y resultados privados.
- [P03 — preparación automática de PDF (VLM-004)](p03.md): extracción y render por página, manifiesto, perfil F5 adicional, inferencia opcional y validación local.

## Referencia funcional (ChatGPT)
Los tres informes corresponden al mismo expediente real, aquí identificado solamente como REF-01. No constituyen ground truth ni ejecuciones independientes; la exactitud contra originales no fue auditada. Se omiten datos identificables, nombres de archivos reales y valores de la operación porque el repositorio es público. Los informes íntegros permanecen en el entorno autorizado del usuario.

| Prueba | Instrucción (resumen) | Resultado reportado | Limitación |
|---|---|---|---|
| REF-01-E1 | Inventariar expediente, identificar comerciales, contrastar factura con DAM y demás comerciales con factura; citar evidencia | 34 archivos, tres documentos comerciales únicos; comparación general DAM y comparación logística | Inspección incompleta; series DAM pendientes |
| REF-01-E2 | Completar pendientes, contrastar series, separar vinculación y consistencia, controlar cobertura | 20/20 series contrastadas; 13/81 páginas con inspección visual acreditada en esa revisión | Cobertura acumulada desconocida; alcance se extendió a documentación no comercial |
| REF-01-E3 | Solo clasificación y segmentación; identificar DAM, factura, duplicados y cobertura; no contrastar | 34/34 archivos, 81/81 páginas PDF, 2/2 imágenes y 6/6 TXT clasificados; 3 comerciales únicos; 2 grupos de duplicados exactos y 2 grupos documentales adicionales | Inspección visual agrupada, TXT por muestras, fidelidad de caracteres no certificada |

E3 reporta 66 páginas con texto extraíble y 15 sin texto suficiente. La cobertura del 100% es una declaración del informe, no precisión ni evidencia independiente. Los documentos de transporte fueron incluidos como comerciales por decisión provisional del modelo; requiere validación del especialista. No descartar documentos con texto igual si difieren en sellos, firmas o anotaciones.

## Prompt de referencia E3
Vamos a realizar una prueba independiente de clasificación documental.

Utiliza el expediente original y revisa individualmente los 34 archivos y sus páginas.

En esta etapa, tu única responsabilidad es:

1. Identificar los documentos contenidos en cada archivo.
2. Determinar su naturaleza documental.
3. Identificar cuáles son documentos comerciales.
4. Identificar la DAM y las facturas comerciales.
5. Identificar documentos duplicados.
6. Registrar expresamente las páginas revisadas y las pendientes.

No realices todavía ninguna contrastación documental ni análisis financiero, contable o aduanero.

No clasifiques documentos únicamente por el nombre del archivo.

Presenta exclusivamente el inventario documental consolidado y el control de cobertura.

El objetivo es conseguir una clasificación documental completa y verificable antes de iniciar el análisis.

## VLM-001 / VLM-002 — selección e instalación
Candidato inicial: Qwen3-VL-4B-Instruct Q4_K_M, Ollama, 3.3 GB de descarga reportada. Alternativa posterior: 8B-Instruct Q4_K_M (6.2 GB). Selección provisional sin hardware del equipo confirmado; tamaños de descarga no equivalen a RAM/VRAM requerida. Fuente: https://ollama.com/library/qwen3-vl/tags (consultada 2026-12-14). Ollama 0.12.7 o superior según ficha del modelo. Windows x64. Instalar desde https://ollama.com/download/windows en equipo autorizado con Internet; descargar pesos una sola vez.

PowerShell:
```powershell
Get-CimInstance Win32_Processor | Select-Object Name
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
Get-CimInstance Win32_VideoController | Select-Object Name
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { nvidia-smi }
ollama --version
ollama pull qwen3-vl:4b-instruct-q4_K_M
ollama list
ollama show qwen3-vl:4b-instruct-q4_K_M
```
Desactivar funciones cloud (OLLAMA_NO_CLOUD=1 en versiones compatibles y reiniciar servidor); desconectar físicamente la red antes de usar documentos reales. Usar únicamente modelo local, API localhost:11434 y rutas locales. No publicar originales, salidas con datos sensibles ni rutas de expedientes. No usar etiquetas cloud. Registrar versión, identificador/digest del modelo, hardware, parámetros, tiempos y errores. Tras desconexión ejecutar ollama run qwen3-vl:4b-instruct-q4_K_M y probar imagen autorizada local. Los PDF se preparan como imágenes por página, con texto nativo opcional; no asumir soporte directo de ZIP/PDF.

## VLM-003 — protocolo
Primero probar páginas individuales representativas (factura, DAM escaneada, PDF multipágina). Después clasificar el expediente completo por lotes controlados, con el prompt E3 como referencia y adaptación explícita a cada lote. Registrar entradas, páginas y respuestas, sin incluir contenido real en GitHub. Comparar clasificación por documento, límites de páginas, comerciales identificados, duplicados, abstenciones, cobertura, tiempo y memoria. Validación manual de referencia por especialista; no comparar como verdad absoluta con ChatGPT. Repetir en sesión limpia; registrar diferencias. No avanzar a contrastación hasta verificar cobertura y clasificación. No datos sintéticos.

Estado: el cliente VLM-003 fue implementado y auditado técnicamente; las tres modalidades API tienen registros de ejecución previa en agents/tasks/VLM-003/. Consultar [arquitectura técnica](arquitectura-tecnica.md) para distinguir el instrumento probado de las etapas propuestas. VLM-004 incorpora preparación PDF individual en módulo separado; clasificación de expedientes y contraste siguen sin implementarse. No se han modificado componentes de experimental/mvp.
