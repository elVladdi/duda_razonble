# VLM-003 — P02-C-API y cierre comparativo preliminar P02

Fecha: 2026-12-14. Coordinación. Dirección confirmó ejecución sin Internet y aportó TXT/JSON. No se verifica independientemente el aislamiento. Cliente 0.1.0, Ollama 0.40.19, modo ambos, stream=false. Se verificó programáticamente igualdad de prompt base, digest modelo, opciones solicitadas, versión cliente y Ollama en tres corridas, y huellas de TXT e imagen correspondientes entre modos. No se publican huellas ni contenido privado.

## Resultados

Igualdad exacta del TXT con response JSON. 20 filas de nueve campos; las 180 celdas coinciden con P02-B4 previamente contrastado con el original; frente a P02-A-API existe una sola diferencia, que resuelve la sustitución visual de un dígito por letra. Sumas de bultos, cantidades e importes calculadas con Decimal coinciden con referencia. Sin embargo, el resumen omite explícitamente dos totales (bultos y cantidad); 3/5 indicadores solicitados correctos y presentes. No confundir sumas reconstruibles con extracción explícita. No se acredita que el modelo haya usado efectivamente ambas representaciones para corregir el carácter.

| Indicador | B4 texto | A-API imagen | C-API ambos |
|---|---:|---:|---:|
| Filas completas |20|20|20|
| Filas íntegramente correctas |20|19|20|
| Campos correctos |180|179|180|
| Exactitud de tabla (%) |100|99.44|100|
| Resumen explícito correcto |5/5|5/5|3/5|
| Tokens entrada |2020|1768|3621|
| Tokens salida |1893|1398|1329|
| Total servidor (s) |104.7554249|91.5115536|91.6456264|
| Carga (s) |8.2513341|10.3026381|12.555783|
| Evaluación prompt (s) |1.373144|12.421387|4.038408|
| Generación (s) |95.110787|68.644013|74.9173|
| Cliente (s) |104.906|91.625|91.828|
| Motivo parada |stop|stop|stop|

Las tres consultas concluyeron con done=true y metadatos completos; no se reprodujo truncamiento CLI. Causa previa no determinada. Una corrida por modo y una factura no permiten inferir superioridad general, estabilidad, rendimiento representativo ni causalidad; longitud de salida y carga difieren. El modo texto obtuvo todos los campos y totales; ambos igualó exactitud de tabla, no de resumen. La estrategia propuesta es preparar automáticamente texto nativo e imagen por página, conservar evidencia y permitir seleccionar modalidad; texto cuando suficiente, imagen para escaneos, ambos para ensayos o necesidad visual. Evaluar con documentos reales heterogéneos antes de fijar política definitiva. No modificar código ni iniciar siguiente tarea sin aprobación de dirección. No introducir OCR externo ni entrenamiento en esta fase.

Registro de interacción: Dirección comunicó ejecución offline de P02-C-API y entregó dos archivos. Coordinación comparó con las anteriores respuestas y metadatos, calculó sumas y elaboró esta evaluación agregada. No se adjuntan documentos, identificadores, valores comerciales, rutas ni contexto tokenizado. No se realizaron nuevas inferencias ni cambios técnicos.
