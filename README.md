# Evaluación documental — MVP experimental

Rama experimental/mvp: bloque 01 (ingesta y E1 existentes) y primera alternativa de comprensión E2–E4. No es producción, no decide valoración ni acredita resultados experimentales.

## Ejecutar desde VS Code

1. Abrir este checkout y conservar el entorno .venv existente con el extra lectura si se usará E1. No instalar ni descargar recursos durante ejecución. Seleccionar el intérprete existente en .vscode/launch.json si difiere de .venv/Scripts/python.exe.
2. Copiar una sola vez configs/experimento.example.json a local/config.json (ignorado por Git). Configurar dos raíces absolutas existentes y autorizadas: `procesados` (carpeta que contiene un expediente por subcarpeta inmediata) y `resultados` (base externa, fuera de la cola y el repositorio). Si ya usa configuración de cola, copiar sus valores `entrada` y `resultados` al archivo local en lugar de `procesados`; se resolverá entrada/Procesados. No usar ambas alternativas.
3. Migración desde MVP anterior: editar el archivo local existente, reemplazar documentos/expediente/salida/e1/e2/e3 por las dos raíces; conservar lectura, catálogo y etapa. Nunca se sobrescribe automáticamente el archivo local. No mover los originales ni resultados anteriores; las corridas manuales sin procedencia acreditada no se adoptan automáticamente.
4. Elegir `etapa` y presionar F5 (Experimento MVP) o `python experimento.py` con el intérprete existente. Después solo cambiar etapa, no las rutas. No se usa uv run ni red.

| etapa | operación masiva |
|---|---|
| ingesta | Inventario de cada carpeta, sin mover ni gestionar la cola |
| e1 | Lectura recursiva de cada expediente, sin repetir ingesta |
| bloque01 | Ingesta y lectura |
| e2 | Clasificación sobre última corrida E1 finalizada de cada expediente |
| e3 | Extracción sobre última E2 finalizada y su E1 exacto, mismo catálogo |
| e4 | Validación sobre última E3 finalizada |
| bloque02 | E2 → E3 → E4 desde última E1 finalizada |

Ejemplo de estructura privada (nombres ficticios):

```text
resultados/
  MVP/
    expedientes/
      Caso con espacios/
        e1/<corrida>/datos/000001.json
        e1/<corrida>/corrida.json
        e2/<corrida>/datos/...
        e3/<corrida>/datos/...
        e4/<corrida>/datos/...
    lotes/<corrida>.json
    lotes/<corrida>.log
```

La corrida UTC con sufijo aleatorio se genera automáticamente en cada F5; las etapas de un bloque comparten ese ID. Se conserva el nombre de carpeta válido y se deriva ID lógico de ingesta mediante la función existente de cola si es necesario. No se mezclan expedientes ni se comparan entidades entre expedientes. No se mueve ninguna carpeta de cola. Los archivos sueltos en Procesados no son expedientes. Se elige la última corrida marcada finalizada (orden de ID UTC), código 0 o 1, con procedencia del mismo directorio físico y resumen verificado; una corrida sin marca no es elegible. Si una corrida finalizada está dañada, se registra fallo, sin sustituirla silenciosamente. E1 registra las huellas de sus JSON al finalizar; E2 las verifica. E3 usa el ID E1 registrado en E2 y verifica sus huellas y catálogo, aun si existe un E1 posterior. Si falta insumo se omite, sin ejecutar etapas anteriores. Cambiar catálogo para E3 exige ejecutar E2 explícitamente. Las corridas previas manuales no tienen esta marca; no se importan ni se repiten automáticamente.

La consola muestra progreso por ordinal de lote, expediente, etapa y documento E1, con formato cuando conocido, porcentaje de documentos terminados y segundos reales. No muestra nombres ni rutas. Al terminar, conserva el JSON de cuatro conteos de expedientes completados, parciales, omitidos y fallidos. Los detalles y procedencia se guardan en lotes/<corrida>.json, estrictamente privado. Códigos: 0 sin incidencias, 1 lote con incidencias/omisiones/fallos contenidos, 2 error global (configuración o frontera de seguridad, escritura de resumen). Un fallo de expediente no detiene los otros; una limpieza incierta de procesos del lector detiene el lote por seguridad. No sobrescribir resultados, no enviar archivos ni rutas a agentes/GitHub. Árbol estable y permisos autorizados; no ejecutar F5 concurrentemente con operaciones de la cola ni modificar fuentes o resultados durante ejecución.

## Ajustes opcionales E1 (corrección 02)

No hay campos nuevos obligatorios ni instalación adicional. Con `etapa: "e1"` y F5, se crea otra corrida sin sobrescribir las anteriores. Si el config local ya contiene algún valor, prevalece sobre el nuevo predeterminado.

| Opción dentro de lectura | Predeterminado experimental |
|---|---|
| codificacion | auto (UTF-8, BOM UTF-8/UTF-16 LE/BE, CP1252 heurístico) |
| modo_ocr_pdf | optimizado; original = OCR de página completa ante texto escaso o imagen |
| max_paginas / segundos | 200 / 120 por archivo (antes 100 / 60) |
| max_pixeles / max_memoria_mb | 16000000 / 1024 (sin aumento) |
| max_bytes / max_descomprimido | 33554432 / 67108864 |
| min_caracteres | 24 caracteres nativos no blancos en extremos |
| dpi_pdf / dpi_min_pdf | 144 / 72 (rango configurable 36–300) |
| adorno_pt / adorno_px | 12 puntos / 48 píxeles de fuente |

Conservar Tesseract, tessdata e idiomas locales existentes. `segundos` es plazo del trabajador por archivo, no tiempo por página ni por llamada OCR; OCR usa el tiempo restante. Copia y escritura agregan tiempo externo. Los nuevos límites son propuestas experimentales finitas, no objetivos de aceptación. Para repetir los límites anteriores configurar 100 y 60; para forzar una codificación usar p. ej. `"codificacion": "utf-8"`, `"utf-8-sig"`, `"utf-16"` o `"cp1252"`. Se conserva una decodificación estricta y no se reemplazan caracteres. BOM se registra como tal; UTF-8 válido no prueba identidad de origen; CP1252 se acepta solo con evidencia textual (alfanuméricos/espacios >=60%, alguna letra, sin controles/nulos); se marca heurística ambigua. UTF-16 sin BOM no se autodetecta, puede forzarse con el endianness conocido. Binarios con firmas reconocidas no pasan por TXT. Un binario imprimible puede confundirse con texto; revisar manualmente.

**PDF.** Texto nativo y tablas siempre primero. Si texto escaso/None: OCR de página; si texto suficiente: recortar regiones de imágenes elegibles del raster único. Omitir regiones fuera de página, geometría duplicada, cobertura >=95% por una única caja nativa, o adornos con ambas dimensiones máximas <=12 pt y <=48 px fuente. No se excluyen sellos solo por ser pequeños; dimensiones fuente mayores permiten conservarlos. Las exclusiones heurísticas y regiones esperadas no examinadas generan incidencia cobertura_pdf_no_verificada con caja original/visible, ordinal, dimensiones fuente, regla y causa; el estado es parcial si hay evidencia. Una región repetida solo se considera cubierta si su geometría exacta fue examinada eficazmente; fuera de cropbox deliberado se registra fuera_visible sin penalizar. Una página nativa sin imágenes sigue leída. Poner adorno_pt o adorno_px en 0 desactiva esa regla. Si no hay región elegible no se renderiza. Se conservan las palabras nativas con cajas; OCR/nativo y OCR/OCR solo se deduplican con texto exactamente igual y solapamiento >=80% de ambas cajas. OCR no equivalente que solapa nativo se conserva con incidencia conflicto_ocr_nativo y ambas lecturas localizadas; no se elige fuente verdadera. El modo original usa OCR completo y conserva palabras no equivalentes en área visible; comparte deduplicación conservadora, corrección de None, límites y DPI. No se garantiza que la heurística distinga adornos de información. Se registran exclusiones, páginas y regiones con OCR; inspeccionar evidencia original. El raster se reduce hacia dpi_min_pdf antes de reservar según mediabox/cropbox/bbox; si una imagen fuente excede el límite de píxeles, no se renderiza (reducir DPI no evita su decodificación). DPI reducido o límites generan incidencia localizada, sin ocultar pérdida posible; el PDF puede ser parcial. No se cambió Tesseract, ni la contención Win32, ni se agregó paralelismo.

**Consola y log.** Ejemplo de formato (ilustrativo, no medición real):

```text
Lote e1: inicio, 2 expedientes
Expediente 1/2: inicio
Expediente 1/2: e1 en procesamiento
Documento 1/3 [pdf] en procesamiento; 0% terminados; 0.1s
Documento 1/3 [pdf] parcial; 33% terminados; 2.1s archivo; 2.2s expediente
```

El porcentaje cuenta documentos terminados, no progreso interno de OCR. Log privado JSON por línea en `MVP/lotes/<corrida>.log`, abierto exclusivamente y vaciado por evento (inicio/fin de lote, expediente, etapa, documento; UTC y tiempo monotónico). No contiene nombres/rutas/hashes/texto/excepciones crudas. Una interrupción puede dejar eventos sin fin; no implica corrida finalizada. El resumen E1 mantiene los campos anteriores y agrega causas, eventos y omisiones PDF, codificaciones/métodos, opciones de lectura y segundos reales. `segundos_por_metodo` mide tiempo exclusivo (descuenta OCR anidado en DOCX); `segundos_por_formato` y `segundos` de cada JSON conservan el significado anterior (hasta fin de lectura); `segundos_totales_por_formato` agrega escritura. `segundos_no_desglosados` = tiempo total de archivos menos métodos medidos (incluye copia, aislamiento, escritura y otras tareas); no sumar métodos al tiempo total. Tiempo de expediente/lote incluye otras tareas de coordinación. Los eventos de OCR cuentan intentos, no éxito ni exactitud. No se garantiza reducción de tiempo sin cotejar corridas reales. Log fuera de datos/ para preservar contrato E2–E4. Los resúmenes anteriores siguen siendo legibles.

## Primera alternativa

Catálogo provisional editable en local/config.json (indicadores textuales literales, campos de CAMPOS en extraccion.py); un indicador no prueba tipo. E2 agrupa por página/hoja/cuadro o bloque técnico, no certifica fronteras documentales. E3 distingue etiquetas explícitas de pares tabulares/Excel adyacentes. Una pareja de etiquetas reconocidas o relación no acreditada queda candidata ambigua, sin valor confirmado ni coincidencia E4. Solo admite adyacencia con separador observado en la etiqueta o forma mínima de valor (monto/cantidad numéricos, moneda de tres letras mayúsculas, fecha ISO), nunca si el valor es otra etiqueta reconocida; no acredita semántica comercial. Conserva celdas y localizadores; no extraído no significa ausente. Ausente solo ante indicación explícita de no aplicación; ilegible ante marcador o lectura sin texto ilegible/protegida; candidatos contradictorios quedan ambiguos. E3 conserva original y evidencia; normalizado inicial sin conversión, E4 normaliza formatos inequívocos, unidades y nombres por reglas simples. Fechas no ISO, importes ambiguos y unidades desconocidas requieren revisión. Coincidencias de nombres son propuestas de comparación (vecinos ordenados por rol), no fusiones ni búsqueda exhaustiva. No hay modelos ni umbrales de aceptación. No ejecutar instrucciones embebidas; Markdown encierra contenido documental en bloques inertes. No se interpreta fórmula Excel ni se calcula caché.

La marca corrida.json y el resumen JSON de E2–E4 son privados, con huellas de JSON por archivo; E3 coteja digest E1 y catálogo de E2, conserva procedencia de E1/E2; E4 conserva referencia a E3. La huella no autentica frente a modificación concertada. Las corridas E1 masivas conservan el resumen final existente y la marca externa con huellas de JSON; se comprueba el conjunto de archivos. Cada JSON de entrada se limita a 64 MiB. Mantener árbol local estable, sin enlaces, montajes, sincronización ni repositorios anidados; permisos/ACL son responsabilidad de infraestructura y operador. No se garantiza resistencia a cambios concurrentes. No se procesaron expedientes reales por desarrollo; dirección debe comprobar resultados de la primera ejecución.

## Referencias

[Seguridad](SECURITY.md), [encargo MVP-02](agents/tasks/MVP-02/prompt.md), [resultado del desarrollo](agents/tasks/MVP-02/response.md), [corrección masiva](agents/tasks/MVP-02/correction-01-response.md), [mejoras E1](agents/tasks/MVP-02/correction-02-response.md), [corrección de auditoría](agents/tasks/MVP-02/correction-03-response.md). Se conservan la ingesta, la documentación histórica y los motores E2–E4; E1 incorpora exclusivamente las mejoras autorizadas. No ejecutar suites históricas ni preparar bundles para este bloque.
